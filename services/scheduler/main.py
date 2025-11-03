# services/scheduler/main.py
from __future__ import annotations

import os
import asyncio
import json
import logging
import signal
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from aiokafka import AIOKafkaProducer
from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import text as sql
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from core.config import cfg
from core.constants import DEFAULT_TIMEZONE

# ───────────────────── конфиг/инициализация ───────────────────── #

CONF = cfg()
ENGINE = create_async_engine(CONF.db.async_url, pool_pre_ping=True)
Session = async_sessionmaker(ENGINE, expire_on_commit=False)

LOG = logging.getLogger("scheduler")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# интервалы (можно переопределить через ENV)
DUE_SOON_HOURS     = int(os.getenv("SCHED_DUE_SOON_HOURS", "24"))
OVERDUE_MINUTES    = int(os.getenv("SCHED_OVERDUE_MINUTES", "60"))
CHECK_INTERVAL_MIN = int(os.getenv("SCHED_CHECK_INTERVAL_MIN", "30"))
OVERDUE_CHECK_MIN  = int(os.getenv("SCHED_OVERDUE_CHECK_MIN", "60"))

ACCESS_WARN_24H    = os.getenv("SCHED_ACCESS_WARN_24H", "1") not in {"0", "false", "False"}
ACCESS_WARN_2H     = os.getenv("SCHED_ACCESS_WARN_2H", "1")  not in {"0", "false", "False"}

# проактивный коуч
COACH_ENABLED       = os.getenv("SCHED_COACH_ENABLED", "1") not in {"0", "false", "False"}
COACH_LOOKBACK_MIN  = int(os.getenv("SCHED_COACH_LOOKBACK_MIN", "45"))  # смотреть активность за последние X минут

class KafkaBus:
    def __init__(self) -> None:
        self._producer: AIOKafkaProducer | None = None
    @property
    def producer(self) -> AIOKafkaProducer:
        assert self._producer is not None
        return self._producer
    async def start(self) -> None:
        # гарантируем наличие топика перед стартом продьюсера
        await _ensure_kafka_topics()
        self._producer = AIOKafkaProducer(
            bootstrap_servers=CONF.kafka.brokers,
            client_id=f"{CONF.kafka.client_id}-scheduler",
            acks="all",
            linger_ms=20,
            compression_type="gzip",
        )
        await self._producer.start()
        LOG.info("Kafka producer started")
    async def stop(self) -> None:
        if self._producer:
            await self._producer.stop()
            LOG.info("Kafka producer stopped")

BUS = KafkaBus()

# ───────────────────── утилиты времени ───────────────────── #

def _now_utc() -> datetime: return datetime.now(timezone.utc)
def _fmt_dt_local(dt: datetime) -> str: return dt.astimezone(DEFAULT_TIMEZONE).strftime("%d.%m %H:%M")

# ───────────────────── Kafka topics ensure ───────────────────── #

async def _ensure_kafka_topics() -> None:
    """Создать notifications.outbound, если ещё нет, и дождаться его готовности."""
    topic = CONF.kafka.topics.notifications
    admin = AIOKafkaAdminClient(bootstrap_servers=CONF.kafka.brokers,
                                client_id=f"{CONF.kafka.client_id}-scheduler-admin")
    try:
        await admin.start()
        existing = set(await admin.list_topics())
        if topic not in existing:
            try:
                await admin.create_topics([NewTopic(name=topic, num_partitions=1, replication_factor=1)],
                                          request_timeout_ms=15000)
                LOG.info("Created Kafka topic %s", topic)
            except Exception as e:
                LOG.warning("Create topic %s: %s", topic, e)
    finally:
        try:
            await admin.close()
        except Exception:
            pass
    # лёгкое ожидание появления партиций
    prod = AIOKafkaProducer(bootstrap_servers=CONF.kafka.brokers, linger_ms=0)
    await prod.start()
    try:
        for _ in range(20):
            parts = await prod.partitions_for(topic)
            if parts:
                return
            await asyncio.sleep(1)
        LOG.warning("Kafka topic %s not ready in time; continuing anyway", topic)
    finally:
        try:
            await prod.stop()
        except Exception:
            pass

# ───────────────────── публикация уведомлений ───────────────────── #

async def _publish_notification(text: str, thread_id: int | None) -> None:
    msg = {
        "chat_id": CONF.telegram.hub_chat_id,
        "thread_id": thread_id,
        "text": text,
        "parse_mode": "HTML",
        "typing_simulate": True,  # бот-потребитель включит печать
    }
    await BUS.producer.send_and_wait(
        topic=CONF.kafka.topics.notifications,
        value=json.dumps(msg, ensure_ascii=False).encode("utf-8"),
    )

# ───────────────────── запросы к БД ───────────────────── #

async def _fetch_due_soon(session: AsyncSession, now_utc: datetime, soon_utc: datetime) -> list[dict[str, Any]]:
    rows = await session.execute(sql("""
        SELECT id, project_key, title, due_date, thread_id
          FROM tasks
         WHERE status IN ('todo','in_progress')
           AND due_date IS NOT NULL
           AND due_date BETWEEN :now AND :soon
         ORDER BY due_date
         LIMIT 200
    """), {"now": now_utc, "soon": soon_utc})
    return [dict(r._mapping) for r in rows]

async def _fetch_overdue(session: AsyncSession, border_utc: datetime) -> list[dict[str, Any]]:
    rows = await session.execute(sql("""
        SELECT id, project_key, title, due_date, thread_id
          FROM tasks
         WHERE status IN ('todo','in_progress')
           AND due_date IS NOT NULL
           AND due_date < :border
         ORDER BY due_date
         LIMIT 200
    """), {"border": border_utc})
    return [dict(r._mapping) for r in rows]

async def _fetch_approvals_due(session: AsyncSession, now_utc: datetime, soon_utc: datetime):
    rows = await session.execute(sql("""
        SELECT id, project_key, kind, status, due
          FROM approvals
         WHERE due BETWEEN :now AND :soon
           AND status NOT IN ('approved','cancelled')
         ORDER BY due
         LIMIT 200
    """), {"now": now_utc, "soon": soon_utc})
    return [dict(r._mapping) for r in rows]

async def _fetch_access_windows(session: AsyncSession, from_utc: datetime, to_utc: datetime):
    rows = await session.execute(sql("""
        SELECT id, project_key, authority, location, window_from, window_to, status
          FROM access_windows
         WHERE window_from BETWEEN :from AND :to
           AND status IN ('requested','approved')
         ORDER BY window_from
         LIMIT 200
    """), {"from": from_utc, "to": to_utc})
    return [dict(r._mapping) for r in rows]

async def _fetch_logistics_tomorrow(session: AsyncSession, day_utc: datetime):
    next_day = day_utc + timedelta(days=1)
    rows = await session.execute(sql("""
        SELECT id, project_key, type, date_from, date_to, status
          FROM logistics
         WHERE date_from >= :d AND date_from < :d2
           AND status IN ('planned','in_progress')
         ORDER BY date_from
         LIMIT 200
    """), {"d": day_utc.replace(hour=0, minute=0, second=0, microsecond=0),
           "d2": next_day.replace(hour=0, minute=0, second=0, microsecond=0)})
    return [dict(r._mapping) for r in rows]

async def _fetch_procurements_due_payment(session: AsyncSession, now_utc: datetime, soon_utc: datetime):
    rows = await session.execute(sql("""
        SELECT id, project_key, supplier, status, due
          FROM procurements
         WHERE status IN ('in_system','approved') AND due BETWEEN :now AND :soon
         ORDER BY due
         LIMIT 200
    """), {"now": now_utc, "soon": soon_utc})
    return [dict(r._mapping) for r in rows]

# ───────────────────── проактивный коуч ───────────────────── #

async def _recent_threads(session: AsyncSession, minutes: int = 45) -> list[dict[str, Any]]:
    """Треды с активностью за последние minutes, плюс список project_keys из них."""
    rows = await session.execute(sql("""
        SELECT
          thread_id,
          array_remove(array_agg(DISTINCT unnest(project_keys)), NULL) AS pkeys
        FROM tg_messages
        WHERE target_chat_id = :cid
          AND thread_id IS NOT NULL
          AND sent_at > (now() AT TIME ZONE 'UTC') - (:mins::text || ' minutes')::interval
        GROUP BY thread_id
        ORDER BY max(sent_at) DESC
        LIMIT 20
    """), {"cid": CONF.telegram.hub_chat_id, "mins": minutes})
    return [dict(r._mapping) for r in rows]

async def _coach_snapshot_for_thread(session: AsyncSession, pkeys: list[str], thread_id: int) -> Optional[str]:
    if not pkeys:
        return None

    # задачи без due/assignee
    row = (await session.execute(sql("""
        SELECT
          COUNT(*) FILTER (WHERE due_date IS NULL AND status IN ('todo','in_progress'))       AS no_due,
          COUNT(*) FILTER (WHERE assignee_id IS NULL AND status IN ('todo','in_progress'))   AS no_asg
        FROM tasks
        WHERE project_key = ANY(:pkeys)
          AND (thread_id = :tid OR thread_id IS NULL)
    """), {"pkeys": pkeys, "tid": thread_id})).first()
    no_due = int(row[0] or 0)
    no_asg = int(row[1] or 0)

    # согласования на 48ч
    appr = await session.execute(sql("""
        SELECT kind, COUNT(*)
          FROM approvals
         WHERE project_key = ANY(:pkeys)
           AND status NOT IN ('approved','cancelled')
           AND due BETWEEN (now() AT TIME ZONE 'UTC') AND (now() AT TIME ZONE 'UTC' + interval '48 hours')
         GROUP BY kind
    """), {"pkeys": pkeys})
    appr_lines = [f"{k}: {c}" for (k, c) in appr.fetchall()]

    # закупки к оплате 36ч
    prc = await session.execute(sql("""
        SELECT COUNT(*)
          FROM procurements
         WHERE project_key = ANY(:pkeys)
           AND status IN ('in_system','approved')
           AND due BETWEEN (now() AT TIME ZONE 'UTC') AND (now() AT TIME ZONE 'UTC' + interval '36 hours')
    """), {"pkeys": pkeys})
    prc_cnt = int(prc.scalar() or 0)

    if not (no_due or no_asg or appr_lines or prc_cnt):
        return None

    lines = ["🧭 Короткая проверка:"]
    if no_due:
        lines.append(f"• задач без срока: <b>{no_due}</b>")
    if no_asg:
        lines.append(f"• задач без исполнителя: <b>{no_asg}</b>")
    if appr_lines:
        lines.append("• согласования (48ч): " + ", ".join(appr_lines))
    if prc_cnt:
        lines.append(f"• закупки «к оплате» (36ч): <b>{prc_cnt}</b>")
    lines.append("Уточните сроки/ответственных или подтвердите допуски/оплату — чтобы не ловить просрочки.")
    return "\n".join(lines)

async def _coach_proactive_job() -> None:
    if not COACH_ENABLED:
        return
    async with Session() as s:
        threads = await _recent_threads(s, minutes=COACH_LOOKBACK_MIN)
        for th in threads:
            tid = th["thread_id"]
            pkeys: list[str] = th.get("pkeys") or []
            snap = await _coach_snapshot_for_thread(s, pkeys, tid)
            if snap:
                await _publish_notification(snap, thread_id=tid)

# ───────────────────── джобы планировщика ───────────────────── #

async def due_soon_job() -> None:
    now_utc = _now_utc()
    soon_utc = now_utc + timedelta(hours=DUE_SOON_HOURS)
    async with Session() as s:
        tasks = await _fetch_due_soon(s, now_utc, soon_utc)
    for t in tasks:
        await _publish_notification(
            f"⏰ Скоро дедлайн: <b>{t['title']}</b> (#{t['id']})\nПроект: {t['project_key']}\nСрок: {_fmt_dt_local(t['due_date'])}",
            thread_id=t.get("thread_id"),
        )

async def overdue_job() -> None:
    border_utc = _now_utc() - timedelta(minutes=OVERDUE_MINUTES)
    async with Session() as s:
        tasks = await _fetch_overdue(s, border_utc)
    for t in tasks:
        await _publish_notification(
            f"⚠️ Просрочено: <b>{t['title']}</b> (#{t['id']})\nПроект: {t['project_key']}\nДедлайн был: {_fmt_dt_local(t['due_date'])}",
            thread_id=t.get("thread_id"),
        )

async def approvals_job() -> None:
    now_utc = _now_utc()
    soon_utc = now_utc + timedelta(hours=48)
    async with Session() as s:
        appr = await _fetch_approvals_due(s, now_utc, soon_utc)
    for a in appr:
        await _publish_notification(
            f"📎 Согласование {a['kind']} приближается: {a['status']}\nПроект: {a['project_key']}\nСрок: {_fmt_dt_local(a['due'])}",
            thread_id=None,
        )

async def access_windows_job() -> None:
    now_utc = _now_utc()
    async with Session() as s:
        windows24 = await _fetch_access_windows(s, now_utc, now_utc + timedelta(hours=26))
        windows2  = await _fetch_access_windows(s, now_utc, now_utc + timedelta(hours=3))
    if ACCESS_WARN_24H:
        for w in windows24:
            await _publish_notification(
                f"🚧 Окно доступа через ~24ч: {w['authority']} @ {w['location']}\n"
                f"Проект: {w['project_key']}\nИнтервал: {_fmt_dt_local(w['window_from'])}–{_fmt_dt_local(w['window_to'])}",
                thread_id=None,
            )
    if ACCESS_WARN_2H:
        for w in windows2:
            await _publish_notification(
                f"⏱ Окно доступа скоро (≤2ч): {w['authority']} @ {w['location']}\nНачало: {_fmt_dt_local(w['window_from'])}",
                thread_id=None,
            )

async def logistics_job() -> None:
    today_utc = _now_utc()
    async with Session() as s:
        rows = await _fetch_logistics_tomorrow(s, today_utc)
    for r in rows:
        span = f"{_fmt_dt_local(r['date_from'])}" + (f"–{_fmt_dt_local(r['date_to'])}" if r.get('date_to') else "")
        await _publish_notification(
            f"🚚 Логистика завтра: {r['type']} [{r['status']}]\nПроект: {r['project_key']}\nКогда: {span}",
            thread_id=None,
        )

async def procurements_job() -> None:
    now_utc = _now_utc()
    soon_utc = now_utc + timedelta(hours=36)
    async with Session() as s:
        rows = await _fetch_procurements_due_payment(s, now_utc, soon_utc)
    for r in rows:
        await _publish_notification(
            f"💳 Оплата по закупке скоро: {r['supplier'] or '—'} [{r['status']}]\nПроект: {r['project_key']}\nСрок: {_fmt_dt_local(r['due'])}",
            thread_id=None,
        )

# ───────────────────── завершение ───────────────────── #

async def _shutdown(scheduler: AsyncIOScheduler, stop_event: asyncio.Event) -> None:
    try:
        scheduler.shutdown(wait=False)
    except Exception:
        pass
    await BUS.stop()
    await ENGINE.dispose()
    stop_event.set()

# ───────────────────── точка входа ───────────────────── #

async def main() -> None:
    await BUS.start()

    scheduler = AsyncIOScheduler(timezone=DEFAULT_TIMEZONE)

    # базовые джобы 1.7
    scheduler.add_job(due_soon_job, "interval", minutes=CHECK_INTERVAL_MIN, id="due_soon",
                      coalesce=True, misfire_grace_time=300, max_instances=1, replace_existing=True)
    scheduler.add_job(overdue_job, "interval", minutes=OVERDUE_CHECK_MIN, id="overdue",
                      coalesce=True, misfire_grace_time=300, max_instances=1, replace_existing=True)
    scheduler.add_job(approvals_job, "interval", minutes=60, id="approvals",
                      coalesce=True, misfire_grace_time=300, max_instances=1, replace_existing=True)
    scheduler.add_job(access_windows_job, "interval", minutes=30, id="access",
                      coalesce=True, misfire_grace_time=300, max_instances=1, replace_existing=True)
    scheduler.add_job(logistics_job, "cron", hour="18", minute="00", id="logistics_daily",
                      coalesce=True, misfire_grace_time=300, max_instances=1, replace_existing=True)
    scheduler.add_job(procurements_job, "interval", minutes=60, id="procurements",
                      coalesce=True, misfire_grace_time=300, max_instances=1, replace_existing=True)

    # проактивный коуч — будни 08:00–18:00 каждые 30 минут
    if COACH_ENABLED:
        scheduler.add_job(_coach_proactive_job, "cron",
                          day_of_week="mon-fri", hour="8-18", minute="0,30",
                          id="coach_proactive",
                          coalesce=True, misfire_grace_time=300, max_instances=1, replace_existing=True)

    scheduler.start()
    LOG.info("Scheduler started: due_soon=%dh, overdue=%dm, coach=%s",
             DUE_SOON_HOURS, OVERDUE_MINUTES, "on" if COACH_ENABLED else "off")

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda s=sig: asyncio.create_task(_shutdown(scheduler, stop_event)))
    await stop_event.wait()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
