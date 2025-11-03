# services/projector/main.py
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
from datetime import datetime
from typing import Any, Optional, List, Dict

import dateparser
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from pydantic import BaseModel, Field
from sqlalchemy import text as sql
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from core.config import cfg
from core.constants import DEFAULT_TIMEZONE

# ────────────────────────── setup ────────────────────────── #

logging.basicConfig(level=logging.INFO, format="%(asctime)s [projector] %(levelname)s: %(message)s")
log = logging.getLogger("projector")

CONF = cfg()
ENGINE = create_async_engine(CONF.db.async_url, pool_pre_ping=True)
Session = async_sessionmaker(ENGINE, expire_on_commit=False)

# ────────────────────────── models ───────────────────────── #

class TaskIn(BaseModel):
    title: str
    assignee: Optional[str] = None
    due: Optional[str] = None
    type: Optional[str] = None
    meta: dict[str, Any] = Field(default_factory=dict)

class Classified(BaseModel):
    project_keys: list[str] = Field(default_factory=list)
    intents: dict[str, Any] = Field(default_factory=dict)
    tasks: list[TaskIn] = Field(default_factory=list)
    procurement: Optional[dict] = None
    approvals: list[dict] = Field(default_factory=list)
    logistics: list[dict] = Field(default_factory=list)
    access_windows: list[dict] = Field(default_factory=list)
    incident: Optional[dict] = None
    summary: Optional[str] = None
    next_steps: list[str] = Field(default_factory=list)
    advice: Optional[str] = None
    assignee_suggestions: list[str] = Field(default_factory=list)
    mentions: list[str] = Field(default_factory=list)
    facts: list[str] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)

# ────────────────────────── helpers ───────────────────────── #

def _parse_dt(val) -> Optional[datetime]:
    """Нормализация дат из строк/чисел/naive → aware в DEFAULT_TIMEZONE."""
    if not val:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=DEFAULT_TIMEZONE)
    if isinstance(val, (int, float)):
        return datetime.fromtimestamp(val, tz=DEFAULT_TIMEZONE)
    if isinstance(val, str):
        # ВАЖНО: в dateparser v1.2.0 список языков задаётся параметром languages, не в settings
        dt = dateparser.parse(
            val,
            languages=["ru", "en"],
            settings={
                "RETURN_AS_TIMEZONE_AWARE": True,
                "TIMEZONE": DEFAULT_TIMEZONE.zone,
                "PREFER_DATES_FROM": "future",
            },
        )
        if dt and not dt.tzinfo:
            dt = dt.replace(tzinfo=DEFAULT_TIMEZONE)
        return dt
    return None

# ────────────────────────── db ops ───────────────────────── #

async def upsert_project(session: AsyncSession, key: str):
    await session.execute(sql(
        "INSERT INTO projects(project_key) VALUES (:k) ON CONFLICT (project_key) DO NOTHING"
    ), {"k": key})

async def resolve_user_id(session: AsyncSession, handle_or_name: str) -> Optional[int]:
    """Сначала пытаемся по @username, затем по ФИО (ILIKE)."""
    if not handle_or_name:
        return None
    h = handle_or_name.lstrip("@")
    uid = (await session.execute(sql(
        "SELECT id FROM users WHERE lower(username)=lower(:u)"
    ), {"u": h})).scalar()
    if uid:
        return uid
    # Фоллбек: пробуем по имени/фамилии
    uid = (await session.execute(sql("""
        SELECT id FROM users
         WHERE unaccent(lower(coalesce(first_name,''))) || ' ' || unaccent(lower(coalesce(last_name,'')))
               ILIKE '%'||unaccent(lower(:q))||'%'
         LIMIT 1
    """), {"q": handle_or_name})).scalar()
    return uid

async def create_task(session: AsyncSession, key: str, t: TaskIn, meta: dict) -> int:
    assignee_id = await resolve_user_id(session, t.assignee) if t.assignee else None
    due = _parse_dt(t.due)
    res = await session.execute(sql("""
        INSERT INTO tasks(project_key, title, description, thread_id, due_date, status, assignee_id, type, meta)
        VALUES (:k, :title, '', :tid, :due, 'todo', :assignee, :typ, :meta)
        RETURNING id
    """), {
        "k": key,
        "title": t.title[:300],
        "tid": meta.get("thread_id"),
        "due": due,
        "assignee": assignee_id,
        "typ": (t.type or "generic"),
        "meta": json.dumps(t.meta or {}),
    })
    return int(res.scalar())

async def add_incident_as_task(session: AsyncSession, key: str, incident: dict, meta: dict) -> Optional[int]:
    title = incident.get("note") or incident.get("address") or "Инцидент"
    inc_meta = {k: v for k, v in (incident or {}).items()}
    res = await session.execute(sql("""
        INSERT INTO tasks(project_key, title, description, thread_id, due_date, status, assignee_id, type, meta)
        VALUES (:k, :title, '', :tid, NULL, 'todo', NULL, 'incident', :meta)
        RETURNING id
    """), {
        "k": key,
        "title": str(title)[:300],
        "tid": meta.get("thread_id"),
        "meta": json.dumps(inc_meta),
    })
    task_id = res.scalar()
    return int(task_id) if task_id else None

async def add_decision(session: AsyncSession, key: str, text: str, meta: dict):
    await session.execute(sql("""
        INSERT INTO decisions(project_key, text, source_msg_id, thread_id)
        VALUES (:k, :t, NULL, :tid)
    """), {"k": key, "t": text[:2000], "tid": meta.get("thread_id")})

async def add_risk(session: AsyncSession, key: str, text: str, meta: dict):
    await session.execute(sql("""
        INSERT INTO risks(project_key, text, severity, source_msg_id, thread_id)
        VALUES (:k, :t, 'medium', NULL, :tid)
    """), {"k": key, "t": text[:2000], "tid": meta.get("thread_id")})

async def add_facts(session: AsyncSession, key: str, facts: list[str], meta: dict):
    for f in (facts or [])[:10]:
        await session.execute(sql("""
            INSERT INTO project_facts(project_key, kind, text, source_msg_id, thread_id)
            VALUES (:k, 'note', :t, NULL, :tid)
        """), {"k": key, "t": f[:2000], "tid": meta.get("thread_id")})

async def add_procurement(session: AsyncSession, key: str, p: dict) -> Optional[int]:
    if not p:
        return None
    res = await session.execute(sql("""
        INSERT INTO procurements(project_key, supplier, status, due)
        VALUES (:k,:s,:st,:due)
        RETURNING id
    """), {"k": key, "s": p.get("supplier"), "st": p.get("status") or "draft", "due": _parse_dt(p.get("due"))})
    pid = res.scalar()
    for pos in (p.get("positions") or [])[:50]:
        await session.execute(sql("""
            INSERT INTO proc_positions(procurement_id, name, url, qty, unit, price, meta)
            VALUES (:pid,:nm,:url,:q,:u,:pr,:meta)
        """), {"pid": pid,
               "nm": (pos.get("name") or "")[:300],
               "url": pos.get("url"),
               "q": pos.get("qty"),
               "u": pos.get("unit"),
               "pr": pos.get("price"),
               "meta": json.dumps({k: v for k, v in pos.items() if k not in {"name", "url", "qty", "unit", "price"}})})
    return int(pid) if pid else None

async def add_approvals(session: AsyncSession, key: str, arr: list[dict]):
    for a in arr[:20]:
        await session.execute(sql("""
            INSERT INTO approvals(project_key, kind, status, due, ext_ref, files, comments)
            VALUES (:k,:kind,:st,:due,:ref,'[]','')
        """), {"k": key,
               "kind": a.get("kind") or "-",
               "st": a.get("status") or "draft",
               "due": _parse_dt(a.get("due")),
               "ref": a.get("ext_ref")})

async def add_logistics(session: AsyncSession, key: str, arr: list[dict]):
    for l in arr[:30]:
        await session.execute(sql("""
            INSERT INTO logistics(project_key, type, date_from, date_to, contact, note, status)
            VALUES (:k,:typ,:df,:dt,:c,:n,:st)
        """), {"k": key,
               "typ": l.get("type") or "доставка",
               "df": _parse_dt(l.get("date_from")),
               "dt": _parse_dt(l.get("date_to")),
               "c": l.get("contact"),
               "n": l.get("note"),
               "st": l.get("status") or "planned"})

async def add_access_windows(session: AsyncSession, key: str, arr: list[dict]):
    for a in arr[:20]:
        await session.execute(sql("""
            INSERT INTO access_windows(project_key, location, window_from, window_to, authority, requires_itr, status)
            VALUES (:k,:loc,:wf,:wt,:auth,:itr,:st)
        """), {"k": key,
               "loc": a.get("location"),
               "wf": _parse_dt(a.get("window_from")),
               "wt": _parse_dt(a.get("window_to")),
               "auth": a.get("authority"),
               "itr": bool(a.get("requires_itr") or False),
               "st": a.get("status") or "requested"})

# ── инкрементальный снапшот проекта (снижаем нагрузку на анализ) ──
async def write_project_snapshot(session: AsyncSession, key: str):
    # компактная выжимка по проекту: ближайшие задачи, риски/решения, ожидаемые согласования
    tasks = (await session.execute(sql("""
        SELECT title, status, due_date
          FROM tasks WHERE project_key=:k
          ORDER BY COALESCE(due_date, created_at) ASC
          LIMIT 10
    """), {"k": key})).fetchall()
    decisions = (await session.execute(sql("""
        SELECT text, decided_at
          FROM decisions WHERE project_key=:k
          ORDER BY decided_at DESC
          LIMIT 5
    """), {"k": key})).fetchall()
    appr = (await session.execute(sql("""
        SELECT kind, status, due
          FROM approvals WHERE project_key=:k
          ORDER BY COALESCE(due, created_at) ASC
          LIMIT 10
    """), {"k": key})).fetchall()

    summary_lines: List[str] = []
    if tasks:
        summary_lines.append("Задачи: " + "; ".join(f"[{st}] {ti} до {dd:%d.%m %H:%M}" if dd else f"[{st}] {ti}"
                                                    for (ti, st, dd) in tasks))
    if decisions:
        summary_lines.append("Решения: " + "; ".join((txt or "")[:60] for (txt, _d) in decisions))
    if appr:
        summary_lines.append("Согласования: " + "; ".join(f"{k} {st}" + (f" до {d:%d.%m}" if d else "")
                                                          for (k, st, d) in appr))
    summary = "\n".join(summary_lines) or "нет данных"

    await session.execute(sql("""
        INSERT INTO project_snapshots(project_key, snapshot_at, summary, risks, next_steps)
        VALUES (:k, now(), :s, '[]', '[]')
    """), {"k": key, "s": summary})

def should_post_advice(cls: Classified) -> bool:
    if not cls.advice:
        return False
    if not (cls.meta or {}).get("coach_mode", True):
        return False
    intents = cls.intents or {}
    if any(True for t in cls.tasks if not (t.due or t.assignee)):
        return True
    if intents.get("risk") or intents.get("decision"):
        return True
    if cls.procurement or cls.approvals or cls.access_windows:
        return True
    return False

# ───────────────────── Kafka helpers ───────────────────── #

async def _wait_topic_ready(topic: str, timeout_s: int = 30) -> None:
    prod = AIOKafkaProducer(bootstrap_servers=CONF.kafka.brokers, linger_ms=0)
    await prod.start()
    try:
        for _ in range(timeout_s):
            parts = await prod.partitions_for(topic)
            if parts:
                return
            await asyncio.sleep(1)
        raise TimeoutError(f"Kafka topic '{topic}' was not ready in {timeout_s}s")
    finally:
        with contextlib.suppress(Exception):
            await prod.stop()

async def _ensure_kafka_topics() -> None:
    topics_need = {
        CONF.kafka.topics.nlp_classified: 1,          # вход
        CONF.kafka.topics.notifications: 1,           # выход
        CONF.kafka.topics.tasks_events: 1,            # события задач → task_manager
    }
    admin = AIOKafkaAdminClient(bootstrap_servers=CONF.kafka.brokers,
                                client_id=f"{CONF.kafka.client_id}-projector-admin")
    await admin.start()
    try:
        existing = set(await admin.list_topics())
        to_create = [NewTopic(name=t, num_partitions=n, replication_factor=1)
                     for t, n in topics_need.items() if t not in existing]
        if to_create:
            with contextlib.suppress(Exception):
                await admin.create_topics(new_topics=to_create, validate_only=False, request_timeout_ms=15000)
    finally:
        with contextlib.suppress(Exception):
            await admin.close()
    for t in topics_need.keys():
        with contextlib.suppress(Exception):
            await _wait_topic_ready(t, timeout_s=30)

def _build_notification_lines(cls: Classified, created_tasks: list[dict]) -> list[str]:
    lines: list[str] = []
    if created_tasks:
        lines.append("🆕 Созданы задачи:")
        for t in created_tasks[:6]:
            lines.append(f"— <b>{t['title']}</b> (#{t['id']})")
    if (cls.intents or {}).get("decision"):
        lines.append(f"✅ Решение: {cls.intents['decision']}")
    if (cls.intents or {}).get("risk"):
        lines.append(f"⚠️ Риск: {cls.intents['risk']}")
    if cls.procurement and (cls.procurement.get("positions") or cls.procurement.get("status")):
        status = cls.procurement.get("status") or "draft"
        pos_n = len(cls.procurement.get("positions") or [])
        lines.append(f"📦 Закупка: {status}, позиций: {pos_n}")
    if cls.approvals:
        kinds = ", ".join({(a.get("kind") or "-") for a in cls.approvals})
        lines.append(f"🗂 Согласования: {kinds}")
    if cls.access_windows:
        lines.append(f"🚧 Окна доступа: {len(cls.access_windows)} шт.")
    if cls.logistics:
        lines.append(f"🚚 Логистика: {len(cls.logistics)} операций")
    if should_post_advice(cls):
        lines.append(f"🧭 Совет: {cls.advice}")
        if cls.assignee_suggestions:
            sug = ", ".join(cls.assignee_suggestions[:3])
            lines.append(f"👤 Возможные исполнители: {sug}")
    return lines

# ───────────────────── core processor ───────────────────── #

async def process_one(producer: AIOKafkaProducer, payload: dict):
    cls = Classified.model_validate(payload)
    if not cls.project_keys:
        return

    created_tasks: list[dict] = []
    async with Session() as s:
        for key in cls.project_keys:
            await upsert_project(s, key)

        if cls.intents.get("decision"):
            for key in cls.project_keys:
                await add_decision(s, key, cls.intents["decision"], cls.meta)
        if cls.intents.get("risk"):
            for key in cls.project_keys:
                await add_risk(s, key, cls.intents["risk"], cls.meta)

        for t in cls.tasks:
            for key in cls.project_keys:
                task_id = await create_task(s, key, t, cls.meta)
                created_tasks.append({"id": task_id, "project_key": key, "title": t.title, "thread_id": cls.meta.get("thread_id")})

        if cls.incident:
            for key in cls.project_keys:
                inc_id = await add_incident_as_task(s, key, cls.incident, cls.meta)
                if inc_id:
                    created_tasks.append({"id": inc_id, "project_key": key, "title": (cls.incident.get("note") or "Инцидент"), "thread_id": cls.meta.get("thread_id")})

        if cls.procurement:
            for key in cls.project_keys:
                await add_procurement(s, key, cls.procurement)

        for key in cls.project_keys:
            if cls.approvals:
                await add_approvals(s, key, cls.approvals)
            if cls.logistics:
                await add_logistics(s, key, cls.logistics)
            if cls.access_windows:
                await add_access_windows(s, key, cls.access_windows)
            if cls.facts:
                await add_facts(s, key, cls.facts, cls.meta)
            # инкрементальный снимок
            await write_project_snapshot(s, key)

        await s.commit()

    for t in created_tasks:
        evt = {"type": "created", "task": t, "meta": {"source": "projector", **(cls.meta or {})}}
        await producer.send_and_wait(CONF.kafka.topics.tasks_events, value=json.dumps(evt, ensure_ascii=False).encode("utf-8"))

    lines = _build_notification_lines(cls, created_tasks)
    if lines:
        msg = {
            "chat_id": cls.meta.get("chat_id") or CONF.telegram.hub_chat_id,
            "thread_id": cls.meta.get("thread_id"),
            "text": "\n".join(lines),
            "parse_mode": "HTML",
            "typing_simulate": True,
        }
        await producer.send_and_wait(CONF.kafka.topics.notifications, value=json.dumps(msg, ensure_ascii=False).encode("utf-8"))

# ───────────────────── runner ───────────────────── #

async def run():
    await _ensure_kafka_topics()

    cons = AIOKafkaConsumer(
        CONF.kafka.topics.nlp_classified,
        bootstrap_servers=CONF.kafka.brokers,
        group_id=f"projector-{CONF.kafka.group_suffix}",
        enable_auto_commit=False,
        auto_offset_reset="earliest",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")) if isinstance(m, (bytes, bytearray)) else m,
    )
    prod = AIOKafkaProducer(
        bootstrap_servers=CONF.kafka.brokers,
        client_id=f"{CONF.kafka.client_id}-projector",
        acks="all",
        linger_ms=20,
        compression_type="gzip",
    )

    delay = 0.5
    for _ in range(8):
        try:
            await cons.start()
            break
        except Exception as e:
            log.warning("consumer start retry (%s)", e)
            await asyncio.sleep(delay)
            delay = min(delay * 1.7, 6.0)

    await prod.start()
    try:
        while True:
            batches = await cons.getmany(timeout_ms=1000, max_records=100)
            if not batches:
                continue
            commit_ok = True
            for _tp, recs in batches.items():
                for rec in recs:
                    try:
                        await process_one(prod, rec.value)
                    except asyncio.CancelledError:
                        raise
                    except Exception as e:
                        commit_ok = False
                        log.exception("process error: %s", e)
            if commit_ok:
                with contextlib.suppress(Exception):
                    await cons.commit()
    finally:
        with contextlib.suppress(Exception):
            await cons.stop()
        with contextlib.suppress(Exception):
            await prod.stop()
        with contextlib.suppress(Exception):
            await ENGINE.dispose()

if __name__ == "__main__":
    asyncio.run(run())
