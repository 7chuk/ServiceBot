"""
services/scheduler/main.py
====================
Сервис‑планировщик напоминаний (Telegram → PostgreSQL).

© MOSCOS, 2025
"""

import asyncio
import logging
import signal
from datetime import datetime, timedelta
from typing import Any, Mapping, Optional

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from core.config import cfg
from core.constants import DEFAULT_TIMEZONE  # pytz.timezone("Europe/Moscow")

# ────────────── КОНФИГ И НАСТРОЙКИ ──────────────

CONF = cfg()
BOT: Bot = Bot(token=CONF.telegram.token)
CHECK_INTERVAL_SEC = 60         # интервал проверки напоминаний, секунд
OVERDUE_INTERVAL_MIN = 60       # "просрочка" - сколько минут назад

ENGINE = create_async_engine(CONF.db.async_url, echo=False, future=True)
SessionFactory = async_sessionmaker(ENGINE, expire_on_commit=False)

# ────────────── ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ──────────────

def build_keyboard(task_id: int) -> InlineKeyboardMarkup:
    """Инлайн-клавиши для статуса задачи."""
    return InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(text="✅ Выполнено", callback_data=f"done:{task_id}"),
            InlineKeyboardButton(text="❌ Не выполнено", callback_data=f"fail:{task_id}")
        ]]
    )

def mention(assignee_id: Optional[int]) -> str:
    """HTML-упоминание пользователя Telegram."""
    return f"<a href='tg://user?id={assignee_id}'>исполнитель</a>" if assignee_id else ""

async def _fetch_events(session, sql: str, params: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Унифицированная выборка событий — список RowMapping."""
    res = await session.execute(text(sql), params)
    return res.mappings().all()

# ────────────── ЛОГИКА ОТПРАВКИ НАПОМИНАНИЙ ──────────────

async def remind_events() -> None:
    """Отправляет напоминания по задачам с наступившим дедлайном."""
    now = datetime.now(DEFAULT_TIMEZONE)
    logging.info("🔔 Проверка актуальных напоминаний: %s", now.isoformat())

    async with SessionFactory() as session:
        events = await _fetch_events(session, """
            SELECT id, description, assignee_id, chat_id, remind_at
              FROM events
             WHERE status = 'active'
               AND remind_at IS NOT NULL
               AND remind_at <= :now
        """, {"now": now})

        if not events:
            logging.info("Нет задач для напоминания.")
            return

        for ev in events:
            try:
                await BOT.send_message(
                    chat_id=ev["chat_id"],
                    text=(
                        f"⏰ Напоминание: <b>{ev['description']}</b>\n"
                        f"{mention(ev['assignee_id'])}\n"
                        f"Срок: {ev['remind_at'].astimezone(DEFAULT_TIMEZONE):%d.%m %H:%M МСК}"
                    ),
                    parse_mode="HTML",
                    reply_markup=build_keyboard(ev["id"]),
                )
                logging.info("Напоминание #%s отправлено.", ev["id"])
                await session.execute(
                    text("UPDATE events SET status = 'notified' WHERE id = :id"),
                    {"id": ev["id"]},
                )
            except Exception as e:
                logging.error("Ошибка отправки напоминания #%s: %s", ev["id"], e)

        await session.commit()

async def remind_overdue() -> None:
    """Напоминает о просроченных более N минут задачах."""
    border = datetime.now(DEFAULT_TIMEZONE) - timedelta(minutes=OVERDUE_INTERVAL_MIN)
    logging.info("⚠️  Проверка просроченных задач с дедлайном до %s", border.isoformat())

    async with SessionFactory() as session:
        events = await _fetch_events(session, """
            SELECT id, description, assignee_id, chat_id, remind_at
              FROM events
             WHERE status = 'active'
               AND remind_at IS NOT NULL
               AND remind_at < :border
        """, {"border": border})

        if not events:
            return

        for ev in events:
            try:
                await BOT.send_message(
                    chat_id=ev["chat_id"],
                    text=(
                        f"⚠️ Задача просрочена: <b>{ev['description']}</b>\n"
                        f"{mention(ev['assignee_id'])}\n"
                        f"Дедлайн был: {ev['remind_at'].astimezone(DEFAULT_TIMEZONE):%d.%m %H:%M МСК}"
                    ),
                    parse_mode="HTML",
                    reply_markup=build_keyboard(ev["id"]),
                )
                logging.info("Просрочка #%s напомнена.", ev["id"])
            except Exception as e:
                logging.error("Ошибка напоминания просрочки #%s: %s", ev["id"], e)

# ────────────── ГРЕЙСФУЛ-ШАТДАУН ──────────────

async def _graceful_shutdown(
    scheduler: AsyncIOScheduler,
    stop_event: asyncio.Event,
) -> None:
    """Останавливаем планировщик, Telegram-бот и соединения с БД."""
    logging.info("⏳ Завершаем работу…")
    scheduler.shutdown(wait=False)
    await BOT.session.close()
    await ENGINE.dispose()
    stop_event.set()
    logging.info("🛑 Планировщик остановлен, соединения закрыты.")

# ────────────── MAIN ──────────────

async def main() -> None:
    """Инициализация и запуск планировщика."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    scheduler = AsyncIOScheduler(timezone=DEFAULT_TIMEZONE)
    scheduler.add_job(remind_events, trigger="interval", seconds=CHECK_INTERVAL_SEC)
    scheduler.add_job(remind_overdue, trigger="interval", minutes=OVERDUE_INTERVAL_MIN)
    scheduler.start()
    logging.info("✅ Scheduler запущен (%s сек)", CHECK_INTERVAL_SEC)

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(
            sig,
            lambda s=sig: asyncio.create_task(_graceful_shutdown(scheduler, stop_event)),
        )

    await stop_event.wait()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
