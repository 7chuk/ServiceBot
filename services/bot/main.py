# services/bot/main.py
from __future__ import annotations

import asyncio
import contextlib
import html
import json
import os
import re
import time
from datetime import datetime, timezone, timedelta
from typing import Optional, Any

from aiogram import Bot, Dispatcher, Router, F, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode, ChatAction, ChatType
from aiogram.filters import Command
from aiogram.types import Message, PhotoSize, Document
from aiogram.utils.formatting import as_list, as_marked_section, Bold, Text

from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
from httpx import AsyncClient, Timeout
from sqlalchemy import text as sql
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

import openai
from core.config import cfg
from core.constants import build_help_text, DEFAULT_TIMEZONE
from middlewares.db import DbSessionMiddleware
from middlewares.access import AccessMiddleware

# ────────────────────────── Конфиг/инициализация ──────────────────────────

CONF = cfg()
HTTPX = AsyncClient(timeout=Timeout(8.0))
APP_VERSION = os.getenv("APP_VERSION", CONF.version)

BOT = Bot(
    token=CONF.telegram.token,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
DP = Dispatcher()

ENGINE = create_async_engine(CONF.db.async_url, pool_pre_ping=True)
Session = async_sessionmaker(ENGINE, expire_on_commit=False)

KAFKA_PROD: Optional[AIOKafkaProducer] = None
KAFKA_NOTIF_CONS: Optional[AIOKafkaConsumer] = None
NOTIFY_TASK: Optional[asyncio.Task] = None

TOPIC_RAW            = CONF.kafka.topics.raw
TOPIC_NLP_OUT        = CONF.kafka.topics.nlp_classified
TOPIC_NOTIFICATIONS  = CONF.kafka.topics.notifications

OPENAI = openai.AsyncOpenAI(api_key=CONF.openai.key, http_client=AsyncClient(timeout=25.0))

MY_ID: Optional[int] = None
MY_USERNAME: Optional[str] = None

# ────────────────────────── Утилиты ──────────────────────────

def _now_utc() -> datetime:
    return datetime.now(timezone.utc)

def _short_host() -> str:
    try:
        return (open("/etc/hostname").read().strip())[:12]
    except Exception:
        return "unknown"

def normalize_key(key: str) -> str:
    table = str.maketrans("АВЕКМНОРСТХУ", "ABEKMHOPCTXY")
    return key.translate(table).upper()

def extract_projects(text: str) -> list[str]:
    if not text:
        return []
    keys: set[str] = set()
    for pat in (CONF.patterns.letter3, CONF.patterns.numeric):
        for m in re.finditer(pat, text.upper()):
            keys.add(normalize_key(m.group(1)))
    return sorted(keys)

def _str_or_int_get(d: dict, k: Any, default=None):
    """Достаём по ключу-числу или строке-числе (для YAML совместимости)."""
    if d is None:
        return default
    return d.get(k, d.get(str(k), default))

def _topic_cfg_lookup(chat_id: int, thread_id: int) -> dict[str, Any]:
    """
    Ищем метаданные темы в конфиге.
    Поддерживает:
      telegram.topics[chat_id][thread_id] => {name, description, category_key, legacy_chat_id}
      telegram.topic_descriptions[chat_id][thread_id] => "description"
      (а также плоские варианты по thread_id)
    """
    tel = getattr(CONF, "telegram", None)
    res: dict[str, Any] = {}

    topics_map = getattr(tel, "topics", None) or {}
    chat_map = _str_or_int_get(topics_map, chat_id, {})
    full_entry = _str_or_int_get(chat_map, thread_id, None)
    if isinstance(full_entry, dict):
        res.update({
            "name": full_entry.get("name") or "",
            "description": full_entry.get("description") or "",
            "category_key": full_entry.get("category_key"),
            "legacy_chat_id": full_entry.get("legacy_chat_id"),
        })
    elif isinstance(full_entry, str):
        res["description"] = full_entry

    desc_map = getattr(tel, "topic_descriptions", None) or {}
    chat_desc_map = _str_or_int_get(desc_map, chat_id, {})
    only_desc = _str_or_int_get(chat_desc_map, thread_id, None)
    if isinstance(only_desc, str) and not res.get("description"):
        res["description"] = only_desc

    flat_full = _str_or_int_get(topics_map, thread_id, None)
    if isinstance(flat_full, dict):
        res.setdefault("name", flat_full.get("name") or "")
        res.setdefault("description", flat_full.get("description") or "")
        res.setdefault("category_key", flat_full.get("category_key"))
        res.setdefault("legacy_chat_id", flat_full.get("legacy_chat_id"))

    flat_desc = _str_or_int_get(desc_map, thread_id, None)
    if isinstance(flat_desc, str):
        res.setdefault("description", flat_desc)

    return res

async def send_typing(chat_id: int, thread_id: Optional[int] = None, delay: float = 0.6):
    """Имитация набора (печатает…)."""
    if not getattr(CONF.features, "typing_simulate", False):
        return
    with contextlib.suppress(Exception):
        await BOT.send_chat_action(chat_id, action=ChatAction.TYPING, message_thread_id=thread_id)
    await asyncio.sleep(delay)

# ────────────────────────── Топики (DB) ──────────────────────────

async def ensure_topic(
    session: AsyncSession,
    thread_id: int,
    name: str = "",
    legacy_chat_id: Optional[int] = None,
    category_key: Optional[str] = None,
    description: str = "",
):
    await session.execute(sql("""
        INSERT INTO tg_topics(target_chat_id, thread_id, name, legacy_chat_id, category_key, description)
        VALUES (:c,:t,:n,:lc,:ck,:d)
        ON CONFLICT (target_chat_id, thread_id)
        DO UPDATE SET
          name = COALESCE(NULLIF(EXCLUDED.name,''), tg_topics.name),
          description = COALESCE(NULLIF(EXCLUDED.description,''), tg_topics.description)
    """), {
        "c": CONF.telegram.hub_chat_id,
        "t": thread_id,
        "n": name or "",
        "lc": legacy_chat_id,
        "ck": category_key,
        "d": description or "",
    })
    await session.commit()

async def hydrate_preconfigured_topics():
    """Синхронизируем описания/названия топиков из config/app.yaml → tg_topics."""
    tel = getattr(CONF, "telegram", None)
    all_specs: list[tuple[int,int,dict]] = []

    topics_map = getattr(tel, "topics", None) or {}
    for chat_k, threads_map in (topics_map or {}).items():
        try:
            chat_id = int(chat_k)
        except Exception:
            continue
        if not isinstance(threads_map, dict):
            continue
        for th_k, meta in threads_map.items():
            try:
                thread_id = int(th_k)
            except Exception:
                continue
            if isinstance(meta, dict):
                all_specs.append((chat_id, thread_id, {
                    "name": meta.get("name") or "",
                    "description": meta.get("description") or "",
                    "category_key": meta.get("category_key"),
                    "legacy_chat_id": meta.get("legacy_chat_id"),
                }))
            elif isinstance(meta, str):
                all_specs.append((chat_id, thread_id, {
                    "name": "",
                    "description": meta,
                    "category_key": None,
                    "legacy_chat_id": None,
                }))

    desc_map = getattr(tel, "topic_descriptions", None) or {}
    for chat_k, threads_map in (desc_map or {}).items():
        try:
            chat_id = int(chat_k)
        except Exception:
            continue
        if not isinstance(threads_map, dict):
            continue
        for th_k, desc in threads_map.items():
            try:
                thread_id = int(th_k)
            except Exception:
                continue
            if isinstance(desc, str):
                all_specs.append((chat_id, thread_id, {
                    "name": "",
                    "description": desc,
                    "category_key": None,
                    "legacy_chat_id": None,
                }))

    hub = CONF.telegram.hub_chat_id
    async with Session() as s:
        for chat_id, thread_id, meta in all_specs:
            if chat_id != hub:
                continue
            await ensure_topic(
                s, thread_id,
                name=meta.get("name") or "",
                legacy_chat_id=meta.get("legacy_chat_id"),
                category_key=meta.get("category_key"),
                description=meta.get("description") or "",
            )

# ────────────────────────── Пользователи/сообщения ──────────────────────────

async def save_user(u: types.User):
    if not u:
        return
    async with Session() as s:
        await s.execute(sql(
            "INSERT INTO users (id,username,first_name,last_name) "
            "VALUES (:i,:u,:f,:l) "
            "ON CONFLICT(id) DO UPDATE SET username=EXCLUDED.username, first_name=EXCLUDED.first_name, last_name=EXCLUDED.last_name"
        ), {"i": u.id, "u": u.username, "f": u.first_name, "l": u.last_name})
        await s.commit()

async def _insert_message_row(s: AsyncSession, m: Message, project_keys: list[str]) -> int:
    text = m.text or m.caption or ""
    thread_id = getattr(m, "message_thread_id", None)
    reply_to = m.reply_to_message.message_id if m.reply_to_message else None
    res = await s.execute(sql("""
        INSERT INTO tg_messages(target_chat_id, thread_id, tg_message_id, from_user_id, from_username, sent_at, text, reply_to_message_id, project_keys, kind, entities)
        VALUES (:cid,:tid,:mid,:uid,:uname, now(), :text, :reply, :pkeys, 'message', '{}'::jsonb)
        ON CONFLICT (target_chat_id, tg_message_id) DO NOTHING
        RETURNING id
    """), {
        "cid": m.chat.id,
        "tid": thread_id,
        "mid": m.message_id,
        "uid": m.from_user.id if m.from_user else None,
        "uname": m.from_user.username if m.from_user else None,
        "text": text,
        "reply": reply_to,
        "pkeys": project_keys,
    })
    row_id = res.scalar()
    if not row_id:
        row_id = (await s.execute(sql("""
            SELECT id FROM tg_messages WHERE target_chat_id=:cid AND tg_message_id=:mid
        """), {"cid": m.chat.id, "mid": m.message_id})).scalar()
    return int(row_id)

async def _save_attachments(s: AsyncSession, msg_pk: int, m: Message) -> list[dict[str, Any]]:
    files_meta: list[dict[str, Any]] = []
    if m.photo:
        ph: PhotoSize = m.photo[-1]
        files_meta.append({
            "type": "photo",
            "file_id": ph.file_id,
            "file_unique": ph.file_unique_id,
            "file_name": None,
            "mime": "image/jpeg",
            "size": ph.file_size or None,
            "meta": {"w": ph.width, "h": ph.height}
        })
    if m.document:
        d: Document = m.document
        files_meta.append({
            "type": "document",
            "file_id": d.file_id,
            "file_unique": d.file_unique_id,
            "file_name": d.file_name,
            "mime": d.mime_type,
            "size": d.file_size or None,
            "meta": {}
        })
    for f in files_meta:
        await s.execute(sql("""
            INSERT INTO tg_files(tg_message_pk, file_id, file_unique, type, file_name, mime, size, meta)
            VALUES (:mpk,:fid,:fun,:typ,:fn,:mime,:sz,:meta)
        """), {"mpk": msg_pk, "fid": f["file_id"], "fun": f.get("file_unique"),
               "typ": f["type"], "fn": f.get("file_name"), "mime": f.get("mime"),
               "sz": f.get("size"), "meta": json.dumps(f.get("meta") or {})})
    return files_meta

async def save_message_and_files(m: Message, project_keys: list[str]) -> tuple[int, list[dict[str, Any]]]:
    async with Session() as s:
        thread_id = getattr(m, "message_thread_id", None)
        if thread_id and m.chat.id == CONF.telegram.hub_chat_id:
            cfg_meta = _topic_cfg_lookup(m.chat.id, thread_id)
            await ensure_topic(
                s, thread_id,
                name=cfg_meta.get("name") or "",
                legacy_chat_id=cfg_meta.get("legacy_chat_id"),
                category_key=cfg_meta.get("category_key"),
                description=cfg_meta.get("description") or "",
            )
        msg_pk = await _insert_message_row(s, m, project_keys)
        files_meta = await _save_attachments(s, msg_pk, m)
        await s.commit()
        return msg_pk, files_meta

# ——— запись «искусственного» исходящего ответа в dm_messages ———
async def save_assistant_dialog(session_id: int, text: str, tg_message_id: Optional[int] = None):
    async with Session() as s:
        await s.execute(sql("""
            INSERT INTO dm_messages(session_id, role, text, tg_message_id)
            VALUES (:sid,'assistant',:t,:tgid)
        """), {"sid": session_id, "t": text, "tgid": tg_message_id})
        await s.commit()

# ────────────────────────── Kafka ──────────────────────────

async def kafka_start():
    global KAFKA_PROD, KAFKA_NOTIF_CONS
    KAFKA_PROD = AIOKafkaProducer(
        bootstrap_servers=CONF.kafka.brokers,
        client_id=f"{CONF.kafka.client_id}-bot",
        acks="all", linger_ms=20, compression_type="gzip",
    )
    await KAFKA_PROD.start()

    KAFKA_NOTIF_CONS = AIOKafkaConsumer(
        TOPIC_NOTIFICATIONS,
        bootstrap_servers=CONF.kafka.brokers,
        group_id=f"bot-notifier-{CONF.kafka.group_suffix}",
        enable_auto_commit=False,
        auto_offset_reset="earliest",
        value_deserializer=lambda b: json.loads(b.decode("utf-8")) if isinstance(b, (bytes, bytearray)) else b
    )
    await KAFKA_NOTIF_CONS.start()

async def kafka_stop():
    if KAFKA_NOTIF_CONS:
        with contextlib.suppress(Exception):
            await KAFKA_NOTIF_CONS.stop()
    if KAFKA_PROD:
        with contextlib.suppress(Exception):
            await KAFKA_PROD.stop()

async def kafka_send_raw(payload: dict[str, Any]):
    if not KAFKA_PROD:
        return
    await KAFKA_PROD.send_and_wait(
        topic=TOPIC_RAW,
        value=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )

async def notifications_loop():
    """Доставщик уведомлений из Kafka → Telegram, с имитацией набора."""
    assert KAFKA_NOTIF_CONS is not None
    try:
        while True:
            batch = await KAFKA_NOTIF_CONS.getmany(timeout_ms=1000, max_records=100)
            if not batch:
                continue
            commit_ok = True
            for _tp, records in batch.items():
                for rec in records:
                    try:
                        msg = rec.value
                        chat_id = msg.get("chat_id") or CONF.telegram.hub_chat_id
                        thread_id = msg.get("thread_id")
                        text = msg["text"]
                        if msg.get("typing_simulate") and getattr(CONF.features, "typing_simulate", False):
                            await send_typing(chat_id, thread_id, delay=0.5)
                        await BOT.send_message(
                            chat_id=chat_id,
                            text=text,
                            message_thread_id=thread_id,
                            parse_mode=ParseMode.HTML if msg.get("parse_mode") == "HTML" else None,
                            reply_to_message_id=msg.get("reply_to"),
                            disable_web_page_preview=True,
                        )
                    except Exception:
                        commit_ok = False
            if commit_ok:
                with contextlib.suppress(Exception):
                    await KAFKA_NOTIF_CONS.commit()
    except asyncio.CancelledError:
        pass

def _okmark(ok: bool) -> str: return "✅" if ok else "❌"
def _ms_floor(ms: int) -> int: return max(ms, 1)

async def _check_db_ms() -> tuple[bool, int]:
    t0 = time.perf_counter(); ok = True
    try:
        async with Session() as s:
            await s.execute(sql("SELECT 1"))
    except Exception:
        ok = False
    return ok, _ms_floor(int((time.perf_counter() - t0)*1000))

async def _topic_exists(topic: str) -> bool:
    try:
        prod = KAFKA_PROD
        cleanup = False
        if prod is None:
            prod = AIOKafkaProducer(bootstrap_servers=CONF.kafka.brokers, linger_ms=0)
            await prod.start(); cleanup = True
        parts = await prod.partitions_for(topic)
        if cleanup:
            await prod.stop()
        return bool(parts)
    except Exception:
        return False

async def _check_kafka_ms() -> tuple[bool, int]:
    t0 = time.perf_counter(); ok = True
    try:
        ok = await _topic_exists(TOPIC_RAW)
    except Exception:
        ok = False
    return ok, _ms_floor(int((time.perf_counter() - t0)*1000))

async def _check_ai_ms(nlp_topic_ok_hint: Optional[bool] = None) -> tuple[bool, int]:
    t0 = time.perf_counter(); ok = True
    try:
        resp = await HTTPX.get("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {CONF.openai.key}"})
        ok = 200 <= resp.status_code < 500
    except Exception:
        ok = bool(nlp_topic_ok_hint)
    return ok, _ms_floor(int((time.perf_counter() - t0)*1000))

# ───────────────────── Команды ─────────────────────

core = Router(name="core")

@core.message(Command("health"))
async def cmd_health(m: Message):
    nlp_ok = await _topic_exists(TOPIC_NLP_OUT)
    notif_ok = await _topic_exists(TOPIC_NOTIFICATIONS)
    db_ok, db_ms = await _check_db_ms()
    k_ok, k_ms = await _check_kafka_ms()
    ai_ok, ai_ms = await _check_ai_ms(nlp_topic_ok_hint=nlp_ok)

    host = _short_host()
    now_local = datetime.now().strftime("%H:%M:%S")
    lines = [
        "MOSCOS-бот: Healthcheck",
        f"{_okmark(db_ok)} DB {db_ms}мс | {_okmark(k_ok)} Kafka {k_ms}мс | {_okmark(ai_ok)} AI {ai_ms}мс",
        f"svc: {_okmark(nlp_ok)} nlp | {_okmark(notif_ok)} projector/sender",
        f"{APP_VERSION} | {host} | {now_local}",
    ]
    await m.answer("\n".join(lines), disable_web_page_preview=True)

@core.message(Command("ping"))
async def cmd_ping(m: Message):
    await m.answer("pong", parse_mode=None)

@core.message(Command("help"))
async def cmd_help(m: Message):
    await m.answer(build_help_text(), disable_web_page_preview=True)

@core.message(Command("about"))
async def cmd_about(m: Message):
    txt = as_list(
        Bold("🤖 MOSCOS Assistant"),
        f"Версия: {APP_VERSION}",
        f"Хост: {_short_host()}",
        as_marked_section(
            Bold("Сервисы:"),
            "bot — Telegram I/O + диалоги",
            "nlp — RAW → NLP (OCR/интенты/позиции закупок/окна доступа)",
            "projector — NLP → DB/уведомления",
            "scheduler — due/окна/логистика/согласования",
            marker="• "
        ),
        sep="\n"
    )
    await m.answer(**txt.as_kwargs(), disable_web_page_preview=True)

@core.message(Command("mytasks"))
async def cmd_mytasks(m: Message):
    uid = m.from_user.id if m.from_user else None
    if not uid:
        return await m.answer("Пользователь не определён.", parse_mode=None)
    async with Session() as s:
        rows = (await s.execute(sql("""
            SELECT id, type, description, remind_at, status
              FROM events
             WHERE status IN ('active','notified')
               AND (assignee_id=:u OR created_by=:u)
             ORDER BY COALESCE(remind_at, created_at) ASC
             LIMIT 50
        """), {"u": uid})).fetchall()
    if not rows:
        return await m.answer("✅ У вас нет активных задач/напоминаний.", parse_mode=None)
    body = [Bold("🗂 Ваши задачи/напоминания:")]
    for (eid, et, desc, r_at, st) in rows:
        safe_desc = (desc or "").replace("\n", " ")[:80]
        line = f"#{eid} [{et}] {safe_desc}"
        if r_at:
            line += f" — до {r_at:%d.%m %H:%M}"
        line += f" [{st}]"
        body.append(Text(line))
    await m.answer(**as_list(*body, sep="\n").as_kwargs(), disable_web_page_preview=True)

@core.message(Command("topic_sync"))
async def cmd_topic_sync(m: Message):
    await hydrate_preconfigured_topics()
    await m.reply("🔁 Топики синхронизированы из конфига.", disable_web_page_preview=True)

@core.message(Command("whereami"))
async def cmd_whereami(m: Message):
    txt = await _answer_where(m.chat.id, getattr(m, "message_thread_id", None))
    await m.reply(txt, disable_web_page_preview=True)

# ───────────────────── Диалоговый режим ─────────────────────

# Простейшие паттерны (без LLM)
REMEMBER_RE = re.compile(r"(?is)^(?:запомни|запиши)\s+(.+?)\s*$")
RECALL_RE   = re.compile(r"(?is)^(?:что\s+(?:я\s+)?(?:просил|попросил)\s+(?:запомнить|записать)\??|что\s+ты\s+запомнил\??)\s*$")
TIME_RE     = re.compile(r"(?is)(?:который\s+час|сколько\s+времени|сколько\s+сейчас\s+времени)\??")
WHERE_RE    = re.compile(r"(?is)(?:где\s+ты|в\s+каком\s+(?:чате|топике|треде|форуме|разделе)|в\s+какой\s+(?:теме|ветке))\??")
IMAGE_Q_RE  = re.compile(r"(?is)\b(картинк|фото|изображен|pdf|скан)\b.*(понять|прочитать|распознать|анализир)")

# Явные «обращения» (НЕ включаем слово «друг», чтобы не мешать общению людей)
ADDRESS_RE  = re.compile(r"(?i)\b(бот|секретар[ья]|moscos|москос)\b")

def _has_explicit_address(m: Message, text: str) -> bool:
    if m.reply_to_message and MY_ID and getattr(m.reply_to_message, "from_user", None) and m.reply_to_message.from_user.id == MY_ID:
        return True
    uname = (MY_USERNAME or "").lower()
    if m.entities:
        for e in m.entities:
            if e.type == "mention":
                at = text[e.offset:e.offset + e.length]
                if at.lower() == f"@{uname}":
                    return True
    return bool(ADDRESS_RE.search(text))

async def _is_addressed(m: Message, text: str) -> bool:
    # В личке — всегда; в группах — только явное обращение
    return True if m.chat.type == ChatType.PRIVATE else _has_explicit_address(m, text)

# Сессии/контекст диалога

SESSION_IDLE = timedelta(hours=2)

async def _get_or_start_session(user_id: int, chat_id: int, thread_id: Optional[int]) -> int:
    async with Session() as s:
        row = (await s.execute(sql("""
            SELECT id, updated_at
              FROM dm_sessions
             WHERE user_id=:u AND chat_id=:c
               AND COALESCE(thread_id,0)=COALESCE(:t,0)
               AND is_active=TRUE
             ORDER BY updated_at DESC
             LIMIT 1
        """), {"u": user_id, "c": chat_id, "t": thread_id or 0})).first()

        sid = None
        if row:
            sid = int(row[0])
            updated_at = row[1]
            if updated_at and (_now_utc() - updated_at.replace(tzinfo=timezone.utc)) > SESSION_IDLE:
                await s.execute(sql("UPDATE dm_sessions SET is_active=FALSE WHERE id=:sid"), {"sid": sid})
                sid = None

        if not sid:
            res = await s.execute(sql("""
                INSERT INTO dm_sessions(chat_id, thread_id, user_id, is_active)
                VALUES (:c, :t, :u, TRUE)
                RETURNING id
            """), {"c": chat_id, "t": thread_id, "u": user_id})
            sid = int(res.scalar())
        await s.commit()
        return sid

async def _append_user_turn(session_id: int, m: Message):
    async with Session() as s:
        await s.execute(sql("""
            INSERT INTO dm_messages(session_id, role, text, tg_message_id)
            VALUES (:sid, 'user', :t, :tg)
        """), {"sid": session_id, "t": (m.text or m.caption or ""), "tg": m.message_id})
        await s.commit()

async def _load_session_context(session_id: int, limit: int) -> list[dict[str, str]]:
    async with Session() as s:
        rows = (await s.execute(sql("""
            SELECT role, text
              FROM dm_messages
             WHERE session_id=:sid
             ORDER BY id DESC
             LIMIT :lim
        """), {"sid": session_id, "lim": limit})).fetchall()
    return [{"role": r, "content": t} for (r, t) in rows][::-1]

# Память (простые заметки)
async def dm_remember(user_id: int, chat_id: int, thread_id: Optional[int], note: str):
    async with Session() as s:
        await s.execute(sql("""
            INSERT INTO dm_memory(user_id, chat_id, thread_id, note) VALUES (:u,:c,:t,:n)
        """), {"u": user_id, "c": chat_id, "t": thread_id, "n": note.strip()[:1000]})
        await s.commit()

async def dm_last_memory(user_id: int, chat_id: int, thread_id: Optional[int]) -> Optional[str]:
    async with Session() as s:
        row = (await s.execute(sql("""
            SELECT note FROM dm_memory
             WHERE user_id=:u AND chat_id=:c AND COALESCE(thread_id,0)=COALESCE(:t,0)
             ORDER BY id DESC LIMIT 1
        """), {"u": user_id, "c": chat_id, "t": thread_id or 0})).first()
    return row[0] if row else None

async def _answer_time() -> str:
    now_local = datetime.now(DEFAULT_TIMEZONE)
    return f"Сейчас {now_local:%H:%M}, {now_local:%d.%m.%Y} ({DEFAULT_TIMEZONE.zone})."

async def _answer_where(chat_id: int, thread_id: Optional[int]) -> str:
    desc = ""
    async with Session() as s:
        row = (await s.execute(sql("""
            SELECT name, COALESCE(description,'') FROM tg_topics
             WHERE target_chat_id=:c AND thread_id=:t
        """), {"c": CONF.telegram.hub_chat_id, "t": thread_id or 0})).first()
    if row:
        name, d = row
        if name:
            desc = f"Тема: <b>{html.escape(name)}</b>"
        if d:
            desc = (desc + f"\nОписание: {html.escape(d)}").strip()
    return ("Я отвечаю здесь:\n"
            f"• chat_id: <code>{chat_id}</code>\n"
            f"• thread_id: <code>{thread_id or 0}</code>\n" + (desc or "")).strip()

# LLM диалог

DIALOG_SYSTEM = (
    "Ты — MOSCOS ассистент. Веди диалог коротко и по делу, дружелюбно. "
    "Сохраняй контекст сессии и не смешивай темы других сотрудников/тредов. "
    "Если видишь полезный совет по рабочей теме (срок, исполнитель, окно доступа, риск), предложи кратко. "
    "Если попросили подтвердить своё присутствие — ответь, что на связи и что ты слушаешь тред."
)

async def _llm_dialog_answer(context_msgs: list[dict[str, str]], user_text: str) -> str:
    messages = [{"role": "system", "content": DIALOG_SYSTEM}] + context_msgs + [{"role": "user", "content": user_text}]
    resp = await OPENAI.chat.completions.create(
        model=CONF.openai.model,
        temperature=0.2,
        messages=messages,
    )
    return (resp.choices[0].message.content or "").strip()

def _typing_delay_for(text: str) -> float:
    if not getattr(CONF.features, "typing_simulate", False):
        return 0.0
    n = len(text or "")
    return min(0.3 + n * 0.01, 2.2)

# ───────────────────── Бизнес-команды /project|/summary|/who ─────────────────────

@core.message(Command("project"))
async def cmd_project(m: Message):
    parts = (m.text or "").split(maxsplit=1)
    if len(parts) < 2:
        return await m.reply("Пример: /project A306", parse_mode=None)
    key = parts[1].strip().upper()
    async with Session() as s:
        t_rows = (await s.execute(sql("SELECT status, COUNT(*) FROM tasks WHERE project_key=:k GROUP BY status"), {"k": key})).fetchall()
        d_cnt = (await s.execute(sql("SELECT COUNT(*) FROM decisions WHERE project_key=:k"), {"k": key})).scalar() or 0
        r_cnt = (await s.execute(sql("SELECT COUNT(*) FROM risks WHERE project_key=:k"), {"k": key})).scalar() or 0
        appr = (await s.execute(sql("""
            SELECT kind, status, due FROM approvals WHERE project_key=:k ORDER BY COALESCE(due, created_at) ASC LIMIT 8
        """), {"k": key})).fetchall()
        logist = (await s.execute(sql("""
            SELECT type, date_from, date_to, status FROM logistics WHERE project_key=:k ORDER BY COALESCE(date_from, created_at) ASC LIMIT 8
        """), {"k": key})).fetchall()
        access = (await s.execute(sql("""
            SELECT authority, location, window_from, window_to, status FROM access_windows WHERE project_key=:k ORDER BY COALESCE(window_from, created_at) ASC LIMIT 8
        """), {"k": key})).fetchall()
        msgs = (await s.execute(sql("""
            SELECT sent_at, text, thread_id FROM tg_messages
             WHERE :k = ANY(project_keys) ORDER BY sent_at DESC LIMIT 5
        """), {"k": key})).fetchall()
    if not (t_rows or d_cnt or r_cnt or appr or logist or access or msgs):
        return await m.reply("По этому проекту пока нет данных.", parse_mode=None)
    lines = [f"📌 <b>Проект {html.escape(key)}</b>"]
    if t_rows:
        agg = ", ".join(f"{st}:{cnt}" for st, cnt in t_rows)
        lines.append("Задачи: " + agg)
    lines.append(f"Решения: {d_cnt} | Риски: {r_cnt}")
    if appr:
        lines.append("\nСогласования:")
        for (kind, st, due) in appr:
            dd = f" до {due:%d.%m %H:%M}" if due else ""
            lines.append(f"— {kind}: {st}{dd}")
    if logist:
        lines.append("\nЛогистика:")
        for (lt, df, dt, st) in logist:
            span = f"{df:%d.%m %H:%M}–{dt:%d.%m %H:%M}" if df and dt else (f"{df:%d.%m %H:%M}" if df else "-")
            lines.append(f"— {lt}: {span} [{st}]")
    if access:
        lines.append("\nОкна доступа:")
        for (auth, loc, wf, wt, st) in access:
            span = f"{wf:%d.%m}–{wt:%d.%m}" if wf and wt else "-"
            lines.append(f"— {auth} @ {loc or '-'}: {span} [{st}]")
    if msgs:
        lines.append("\nПоследние сообщения:")
        for (ts, txt, tid) in msgs:
            short = (txt or "")[:120].replace("\n", " ")
            lines.append(f"— {ts:%d.%m %H:%M} (topic {tid}): {html.escape(short)}")
    await m.reply("\n".join(lines), disable_web_page_preview=True)

@core.message(Command("summary"))
async def cmd_summary(m: Message):
    parts = (m.text or "").split(maxsplit=1)
    if len(parts) < 2:
        return await m.reply("Пример: /summary 1952", parse_mode=None)
    key = parts[1].strip().upper()
    async with Session() as s:
        tasks = (await s.execute(sql("""
            SELECT title, status, COALESCE(due_date, now()) AS dd
              FROM tasks WHERE project_key=:k
              ORDER BY dd
              LIMIT 10
        """), {"k": key})).fetchall()
        decisions = (await s.execute(sql("""
            SELECT text, decided_at
              FROM decisions WHERE project_key=:k
              ORDER BY decided_at DESC
              LIMIT 5
        """), {"k": key})).fetchall()
    body = [f"🧾 <b>Сводка по {html.escape(key)}</b>"]
    if tasks:
        body.append("Задачи:")
        for (title, st, dd) in tasks:
            body.append(f"— [{st}] {html.escape((title or '')[:80])} до {dd:%d.%m %H:%M}")
    if decisions:
        body.append("\nРешения:")
        for (txt, dt_) in decisions:
            body.append(f"— {dt_:%d.%m}: {html.escape((txt or '')[:100])}")
    if not tasks and not decisions:
        body.append("Пока пусто. Напиши в теме проекта — начну собирать историю.")
    await m.reply("\n".join(body), disable_web_page_preview=True)

@core.message(Command("who"))
async def cmd_who(m: Message):
    parts = (m.text or "").split(maxsplit=1)
    if len(parts) < 2:
        return await m.reply("Пример: /who A306", parse_mode=None)
    key = parts[1].strip().upper()
    async with Session() as s:
        rows = (await s.execute(sql("""
            SELECT from_username, COUNT(*) c
              FROM tg_messages
             WHERE :k = ANY(project_keys)
             GROUP BY from_username
             ORDER BY c DESC
             LIMIT 15
        """), {"k": key})).fetchall()
    if not rows:
        return await m.reply("Не вижу участия пользователей по этому проекту.", parse_mode=None)
    def fmt_user(u: Optional[str]) -> str:
        if not u: return "[id]"
        return u if u.startswith("@") else f"@{u}"
    lines = [f"👥 Участники {html.escape(key)}:"]
    for (uname, cnt) in rows:
        lines.append(f"— {html.escape(fmt_user(uname))}: {cnt}")
    await m.reply("\n".join(lines), disable_web_page_preview=True)

# ───────────────────── Приём любых сообщений ─────────────────────

@core.message(F.chat.type.in_({ChatType.SUPERGROUP, ChatType.GROUP, ChatType.PRIVATE}))
async def on_any_message(m: Message):
    # 1) фильтр по подключенным чатам (кроме приватных диалогов)
    if m.chat.type != ChatType.PRIVATE:
        allowed = set(CONF.telegram.inbound_chats + [CONF.telegram.hub_chat_id])
        if m.chat.id not in allowed:
            return

    text = m.text or m.caption or ""
    if not (text or m.photo or m.document):
        return

    await save_user(m.from_user)

    # 2) сохраняем сообщение + вложения и отправляем в RAW (для проектного пайплайна)
    pkeys = extract_projects(text)
    msg_pk, files_meta = await save_message_and_files(m, pkeys)
    await kafka_send_raw({
        "chat_id": m.chat.id,
        "thread_id": getattr(m, "message_thread_id", None),
        "tg_message_id": m.message_id,
        "from_id": m.from_user.id if m.from_user else None,
        "username": m.from_user.username if m.from_user else None,
        "text": text,
        "reply_to": m.reply_to_message.message_id if m.reply_to_message else None,
        "project_keys": pkeys,
        "attachments": files_meta,
        "ts": _now_utc().isoformat(),
    })

    # 3) В группах бот реагирует ТОЛЬКО при явном обращении; в личке — всегда
    addressed = await _is_addressed(m, text)
    if not addressed and m.chat.type != ChatType.PRIVATE:
        return

    thread_id = getattr(m, "message_thread_id", None)
    mtext = text.strip()

    # OCR/изображения — объяснение возможности
    if IMAGE_Q_RE.search(mtext):
        sid = await _get_or_start_session(m.from_user.id, m.chat.id, thread_id)
        await _append_user_turn(sid, m)
        ans = ("Да. Пришлите фото или PDF в этот тред — я извлеку текст (OCR) и ключевые теги, "
               "привяжу к проекту и учту в задачах/согласованиях.")
        await send_typing(m.chat.id, thread_id, delay=0.4)
        sent = await BOT.send_message(m.chat.id, ans, message_thread_id=thread_id, disable_web_page_preview=True)
        await save_assistant_dialog(sid, ans, tg_message_id=sent.message_id)
        return

    # Быстрые офлайн-ответы
    if REMEMBER_RE.match(mtext):
        note = REMEMBER_RE.match(mtext).group(1)
        sid = await _get_or_start_session(m.from_user.id, m.chat.id, thread_id)
        await _append_user_turn(sid, m)
        await dm_remember(m.from_user.id, m.chat.id, thread_id, note)
        ans = f"Запомнил: “{html.escape(note[:200])}”."
        await send_typing(m.chat.id, thread_id, delay=0.4)
        sent = await BOT.send_message(m.chat.id, ans, message_thread_id=thread_id, disable_web_page_preview=True)
        await save_assistant_dialog(sid, ans, tg_message_id=sent.message_id)
        return

    if RECALL_RE.match(mtext):
        sid = await _get_or_start_session(m.from_user.id, m.chat.id, thread_id)
        await _append_user_turn(sid, m)
        last = await dm_last_memory(m.from_user.id, m.chat.id, thread_id)
        ans = f"Последнее, что вы просили запомнить: “{html.escape(last)}”." if last else "Пока ничего не запомнил."
        await send_typing(m.chat.id, thread_id, delay=0.4)
        sent = await BOT.send_message(m.chat.id, ans, message_thread_id=thread_id, disable_web_page_preview=True)
        await save_assistant_dialog(sid, ans, tg_message_id=sent.message_id)
        return

    if TIME_RE.search(mtext):
        sid = await _get_or_start_session(m.from_user.id, m.chat.id, thread_id)
        await _append_user_turn(sid, m)
        ans = await _answer_time()
        await send_typing(m.chat.id, thread_id, delay=0.4)
        sent = await BOT.send_message(m.chat.id, ans, message_thread_id=thread_id, disable_web_page_preview=True)
        await save_assistant_dialog(sid, ans, tg_message_id=sent.message_id)
        return

    if WHERE_RE.search(mtext):
        sid = await _get_or_start_session(m.from_user.id, m.chat.id, thread_id)
        await _append_user_turn(sid, m)
        ans = await _answer_where(m.chat.id, thread_id)
        await send_typing(m.chat.id, thread_id, delay=0.4)
        sent = await BOT.send_message(m.chat.id, ans, message_thread_id=thread_id, disable_web_page_preview=True)
        await save_assistant_dialog(sid, ans, tg_message_id=sent.message_id)
        return

    # 4) полноценный диалог — LLM
    sid = await _get_or_start_session(m.from_user.id, m.chat.id, thread_id)
    await _append_user_turn(sid, m)

    memory = max(1, int(getattr(CONF.features, "memory_length", 1000) or 1000))
    ctx_msgs = await _load_session_context(sid, memory)

    await send_typing(m.chat.id, thread_id, delay=0.4)
    answer = await _llm_dialog_answer(ctx_msgs, text)
    await send_typing(m.chat.id, thread_id, delay=_typing_delay_for(answer))
    sent = await BOT.send_message(
        chat_id=m.chat.id,
        text=answer,
        message_thread_id=thread_id,
        disable_web_page_preview=True,
    )
    await save_assistant_dialog(sid, answer, tg_message_id=sent.message_id)

# ───────────────────── Старт/стоп ─────────────────────

async def on_startup():
    global NOTIFY_TASK, MY_ID, MY_USERNAME
    await kafka_start()

    # Порядок важен: сначала сессия БД, потом доступ
    DP.update.outer_middleware(DbSessionMiddleware(Session))
    DP.update.outer_middleware(AccessMiddleware())

    # Синхронизируем описания топиков из конфига
    await hydrate_preconfigured_topics()

    me = await BOT.me()
    MY_ID = me.id
    MY_USERNAME = (me.username or "").lower()

    from handlers.admin import router as admin_router
    from services.bot.handlers.help import router as help_router
    DP.include_router(admin_router)
    DP.include_router(help_router)
    DP.include_router(core)
    NOTIFY_TASK = asyncio.create_task(notifications_loop())
    print(f"[bot] started @{me.username} ({me.id}), hub_chat={CONF.telegram.hub_chat_id}")

async def on_shutdown():
    if NOTIFY_TASK:
        NOTIFY_TASK.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await NOTIFY_TASK
    await kafka_stop()
    await ENGINE.dispose()
    await HTTPX.aclose()
    print("[bot] stopped")

def main():
    DP.startup.register(on_startup)
    DP.shutdown.register(on_shutdown)
    asyncio.run(DP.start_polling(BOT))

if __name__ == "__main__":
    main()
