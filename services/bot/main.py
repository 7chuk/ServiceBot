# services/bot/main.py
"""
Telegram‑бот MOSCOS:
• фиксация и контроль задач;
• автопарсинг поручений через OpenAI (GPT);
• публикация событий в Kafka;
• плановые сообщения по расписанию (APS Scheduler).
© MOSCOS, 2025
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import random
import re
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Final, Optional

from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.enums import ParseMode, ChatAction
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiokafka import AIOKafkaProducer
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from httpx import AsyncClient, Timeout
from openai import AsyncOpenAI
from pydantic import BaseModel, Field, TypeAdapter, ValidationError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from core.config import cfg
from core.constants import (
    DEFAULT_KAFKA_TOPIC_RAW,
    DEFAULT_KAFKA_TOPIC_TASKS,
    TASKS_PAGE_SIZE,
)
from core.logger import setup_logger

# ───── Логгер ────────────────────────────────────────────────────────────────
log = setup_logger("moscos.bot", "bot.log")

# ───── Конфиг ────────────────────────────────────────────────────────────────
CONF = cfg()

# ───── Инициализация клиентов ────────────────────────────────────────────────
BOT = Bot(
    CONF.telegram.token,
    default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN)
)
DP = Dispatcher()
ROUTER = Router()
DP.include_router(ROUTER)

HTTPX_CLIENT = AsyncClient(timeout=Timeout(30.0), proxies=None)
OPENAI_CLIENT = AsyncOpenAI(api_key=CONF.openai.key, http_client=HTTPX_CLIENT)

ENGINE: AsyncEngine = create_async_engine(CONF.db.async_url, pool_pre_ping=True)
SessionFactory = async_sessionmaker(ENGINE, expire_on_commit=False)


@asynccontextmanager
async def db_session() -> AsyncSession:
    async with SessionFactory() as session:
        yield session


KAFKA_PRODUCER: Optional[AIOKafkaProducer] = None


async def get_producer() -> AIOKafkaProducer:
    """Гарантирует, что продюсер существует и подключён (ленивое переподключение)."""
    global KAFKA_PRODUCER
    if KAFKA_PRODUCER and not KAFKA_PRODUCER._closed:
        return KAFKA_PRODUCER
    log.warning("Kafka producer absent, trying to (re)connect...")
    KAFKA_PRODUCER = AIOKafkaProducer(
        bootstrap_servers=CONF.kafka.brokers,
        value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode(),
        linger_ms=100,
    )
    await KAFKA_PRODUCER.start()
    log.info("Kafka producer started lazily.")
    return KAFKA_PRODUCER


MENTION_RE = re.compile(r"\bбот\b|@MoscosAlertBot", flags=re.I)
HELPFUL_HINTS: Final[list[str]] = [
    "Не забывайте фиксировать исполнителей и сроки поручений.",
    "Команда /mytasks покажет все ваши активные задачи.",
    "Закрывайте выполненные задачи командой /done <id>.",
    "Формулируйте поручения явно: кому, что, когда.",
    "Для просмотра всех задач в чате используйте /alltasks.",
    "Создавайте напоминания простым языком: «Позвони клиенту в 13:00».",
]


def now_msk() -> datetime:
    from zoneinfo import ZoneInfo
    return datetime.now(tz=ZoneInfo("Europe/Moscow"))


def random_hint() -> str:
    return random.choice(HELPFUL_HINTS)


async def show_typing(bot: Bot, chat_id: int, interval: float = 4.0):
    try:
        while True:
            await bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
            await asyncio.sleep(interval)
    except asyncio.CancelledError:
        pass


def kb_status(task_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Выполнено", callback_data=f"done:{task_id}"),
                InlineKeyboardButton(text="❌ Не выполнено", callback_data=f"fail:{task_id}"),
            ]
        ]
    )


class LLMTask(BaseModel):
    type: str = Field(..., pattern="^(task|reminder)$")
    description: str = Field(min_length=3)
    assignee_username: Optional[str] = None
    remind_at: Optional[str] = None


LLMTaskAdapter = TypeAdapter(LLMTask)


# ───── OpenAI & парсинг поручений ────────────────────────────────────────────
async def call_chat(
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        *,
        retries: int = 2,
        json_mode: bool = False,
) -> str:
    backoff = 2.0
    for attempt in range(retries + 1):
        try:
            rsp = await OPENAI_CLIENT.chat.completions.create(
                model=CONF.openai.model,
                temperature=temperature,
                messages=messages,
                **({"response_format": {"type": "json_object"}} if json_mode else {}),
            )
            return rsp.choices[0].message.content.strip()
        except Exception as exc:
            if attempt == retries:
                log.exception("LLM failed after retries: %s", exc)
                raise
            await asyncio.sleep(backoff)
            backoff *= 2


async def ask_llm(question: str) -> str:
    try:
        answer = await call_chat(
            [
                {"role": "system", "content": "Ты корпоративный ассистент. Отвечай кратко и по делу."},
                {"role": "user", "content": question},
            ]
        )
        return answer or "🤖 (пустой ответ LLM)"
    except Exception:
        return "🤖 Не могу сейчас ответить, попробуйте позже."


async def parse_task_llm(text_raw: str) -> Optional[LLMTask]:
    prompt = (
        "Ты — AI‑помощник. Проверь сообщение пользователя. "
        "Если в сообщении есть поручение или напоминание, ответь *строго* одним JSON‑объектом "
        "со схемой {\"type\":\"task|reminder\",\"description\":str,"
        "\"assignee_username\":str|null,\"remind_at\":str|null}. "
        "Без комментариев, перевода строк и пояснений. "
        "Если поручения нет — верни null."
    )
    try:
        raw_json = await call_chat(
            [
                {"role": "system", "content": prompt},
                {"role": "user", "content": text_raw},
            ],
            temperature=0.2,
            json_mode=True,
        )
        if raw_json.lower() in {"", "null"}:
            return None
        try:
            return LLMTaskAdapter.validate_json(raw_json)
        except (ValidationError, json.JSONDecodeError):
            # Fallback: выдёргиваем первую {...}
            if match := re.search(r"\{.*\}", raw_json, flags=re.S):
                try:
                    return LLMTaskAdapter.validate_json(match.group(0))
                except Exception:
                    pass
        return None
    except Exception:
        return None


# ───── Отправка в Kafka с диагностикой ──────────────────────────────────────
async def safe_kafka_send(topic: str, value: dict) -> None:
    try:
        producer = await get_producer()
        await producer.send_and_wait(topic, value)
    except Exception as exc:
        log.exception(f"Kafka send failed for topic {topic}: {exc}")


# ───── БД-утилиты ────────────────────────────────────────────────────────────
async def ensure_user_saved(user: types.User) -> None:
    async with db_session() as session:
        await session.execute(
            text(
                """
                INSERT INTO users (id, username, first_name, last_name)
                VALUES (:id, :un, :fn, :ln)
                ON CONFLICT (id) DO UPDATE SET
                      username    = COALESCE(EXCLUDED.username, users.username),
                      first_name  = COALESCE(EXCLUDED.first_name, users.first_name),
                      last_name   = COALESCE(EXCLUDED.last_name, users.last_name)
                """
            ),
            {
                "id": user.id,
                "un": user.username,
                "fn": user.first_name,
                "ln": user.last_name,
            },
        )
        await session.commit()


async def get_user_tag(user_id: Optional[int]) -> str:
    if not user_id:
        return ""
    async with db_session() as session:
        res = await session.execute(
            text("SELECT username, first_name, last_name FROM users WHERE id=:id"),
            {"id": user_id},
        )
        row = res.first()
    if not row:
        return f"[{user_id}]"
    username, first, last = row
    return f"@{username}" if username else (f"{first} {last}".strip() or f"[{user_id}]")


# ───── Список, поиск, пагинация задач ────────────────────────────────────────

async def show_tasks(m: Message, user_id: Optional[int], chat_id: int, page: int = 1, search: str = ""):
    async with db_session() as session:
        query = "SELECT id, description, status FROM events WHERE chat_id=:cid"
        params = {"cid": chat_id}
        if user_id:
            query += " AND assignee_id=:uid"
            params["uid"] = user_id
        if search:
            query += " AND description ILIKE :search"
            params["search"] = f"%{search}%"
        query += " ORDER BY id DESC LIMIT :limit OFFSET :offset"
        params["limit"] = TASKS_PAGE_SIZE
        params["offset"] = (page - 1) * TASKS_PAGE_SIZE
        res = await session.execute(text(query), params)
        tasks = res.fetchall()

        if not tasks:
            await m.reply("Нет задач.")
            return

        text_lines = [f"*Задачи (стр. {page}):*"]
        for task in tasks:
            emoji = "✅" if task.status == "done" else "🔴"
            text_lines.append(f"{emoji} #{task.id}: {task.description[:50]} /task {task.id}")
        text = "\n".join(text_lines)

        builder = InlineKeyboardBuilder()
        if page > 1:
            builder.button(text="⬅️ Назад", callback_data=f"tasks_prev:{user_id}:{chat_id}:{page - 1}:{search}")
        if len(tasks) == TASKS_PAGE_SIZE:
            builder.button(text="➡️ Далее", callback_data=f"tasks_next:{user_id}:{chat_id}:{page + 1}:{search}")

        await m.reply(text, reply_markup=builder.as_markup())


@ROUTER.callback_query(F.data.startswith("tasks_prev:") | F.data.startswith("tasks_next:"))
async def cb_pagination(c: types.CallbackQuery):
    parts = c.data.split(":")
    user_id = int(parts[1]) if parts[1] != "None" else None
    chat_id = int(parts[2])
    page = int(parts[3])
    search = parts[4] if len(parts) > 4 else ""
    await show_tasks(c.message, user_id, chat_id, page, search)
    await c.answer()


async def show_task_detail(m: Message, task_id: int):
    async with db_session() as session:
        res = await session.execute(text(
            "SELECT id, description, status, assignee_id, remind_at FROM events WHERE id=:id"
        ), {"id": task_id})
        row = res.first()
        if not row:
            await m.reply("Задача не найдена.")
            return
        tag = await get_user_tag(row.assignee_id)
        remind = row.remind_at or "-"
        emoji = "✅" if row.status == "done" else "🔴"
        await m.reply(
            f"{emoji} *#{row.id}*\n"
            f"{row.description}\n"
            f"Исполнитель: {tag}\n"
            f"Статус: {row.status}\n"
            f"Дедлайн: {remind}"
        )


# ───── Команды и обработчики ────────────────────────────────────────────────

@ROUTER.message(CommandStart())
async def cmd_start(m: Message) -> None:
    await m.reply(f"👋 Привет, {m.from_user.first_name}!\nЯ помогаю вести задачи и дедлайны.\nДля справки — /help.")


@ROUTER.message(F.text.casefold() == "/ping")
async def cmd_ping(m: Message) -> None:
    await m.reply("pong")


@ROUTER.message(F.text.casefold() == "/help")
async def cmd_help(m: Message) -> None:
    await m.reply(
        "🤖 *AI‑ассистент MOSCOS*\n"
        "/ping — проверка связи\n"
        "/health — статус сервисов\n"
        "/mytasks — мои задачи\n"
        "/alltasks — все задачи\n"
        "/task <id> — подробности\n"
        "/done <id> — выполнить\n"
        "/undone <id> — вернуть в работу\n"
        "/search <текст> — поиск\n"
        "/assign @user <текст> — вручную"
    )


@ROUTER.message(Command("mytasks"))
async def cmd_mytasks(m: Message, command: CommandObject):
    await show_tasks(m, m.from_user.id, m.chat.id, page=1)


@ROUTER.message(Command("alltasks"))
async def cmd_alltasks(m: Message, command: CommandObject):
    await show_tasks(m, None, m.chat.id, page=1)


@ROUTER.message(Command("task"))
async def cmd_task(m: Message, command: CommandObject):
    try:
        task_id = int(command.args.strip())
    except Exception:
        await m.reply("Укажи id задачи, например: /task 123")
        return
    await show_task_detail(m, task_id)


@ROUTER.message(Command("undone"))
async def cmd_undone(m: Message, command: CommandObject):
    try:
        task_id = int(command.args.strip())
    except Exception:
        await m.reply("Укажи id задачи, например: /undone 123")
        return
    async with db_session() as session:
        await session.execute(text("UPDATE events SET status='active' WHERE id=:id"), {"id": task_id})
        await session.commit()
    await m.reply(f"🔁 Задача #{task_id} возвращена в активные")


@ROUTER.message(Command("search"))
async def cmd_search(m: Message, command: CommandObject):
    query = command.args.strip()
    if not query:
        await m.reply("Укажи поисковый текст, например: /search отчет")
        return
    await show_tasks(m, m.from_user.id, m.chat.id, page=1, search=query)


@ROUTER.message(F.text.casefold() == "/health")
async def cmd_health(m: Message) -> None:
    results: list[str] = []
    try:
        async with ENGINE.connect() as conn:
            await conn.execute(text("SELECT 1"))
        results.append("✅ DB")
    except Exception as exc:
        results.append(f"❌ DB ({exc})")
    try:
        producer = await get_producer()
        await producer.send_and_wait(
            topic=CONF.kafka.topics.raw,
            value={"health": datetime.utcnow().isoformat()},
        )
        results.append("✅ Kafka")
    except Exception as exc:
        results.append(f"❌ Kafka ({exc})")
    try:
        await call_chat([{"role": "user", "content": ""}], retries=0)
        results.append("✅ AI")
    except Exception as exc:
        results.append(f"❌ AI ({exc})")
    await m.reply(" | ".join(results))


@ROUTER.callback_query(F.data.startswith("done:"))
async def cb_done(c: types.CallbackQuery) -> None:
    task_id = int(c.data.split(":", maxsplit=1)[1])
    async with db_session() as session:
        await session.execute(text("UPDATE events SET status='done' WHERE id=:id"), {"id": task_id})
        await session.commit()
    await c.message.edit_text(f"✅ Задача #{task_id} выполнена!")
    await c.answer()


@ROUTER.callback_query(F.data.startswith("fail:"))
async def cb_fail(c: types.CallbackQuery) -> None:
    task_id = int(c.data.split(":", maxsplit=1)[1])
    async with db_session() as session:
        await session.execute(text("UPDATE events SET status='failed' WHERE id=:id"), {"id": task_id})
        await session.commit()
    await c.message.edit_text(f"❌ Задача #{task_id} не выполнена!")
    await c.answer()


@ROUTER.message()
async def on_message(m: Message) -> None:
    text_raw = m.text or ""
    await ensure_user_saved(m.from_user)

    typing_task = asyncio.create_task(show_typing(BOT, m.chat.id))

    try:
        # 1. LLM-ответ (если вопрос или обращение к боту)
        if text_raw.endswith("?") or MENTION_RE.search(text_raw):
            await m.reply(await ask_llm(text_raw))
            return

        # 2. Пропускаем команды
        if text_raw.startswith(("/", "!", "@")):
            return

        # 3. Парсим через LLM
        parsed = await parse_task_llm(text_raw)
        if parsed:
            assignee_id: Optional[int] = None
            if parsed.assignee_username:
                async with db_session() as session:
                    res = await session.execute(
                        text("SELECT id FROM users WHERE username=:un"), {"un": parsed.assignee_username}
                    )
                    row = res.first()
                    assignee_id = row.id if row else None
            event_payload = {
                "type": parsed.type,
                "description": parsed.description,
                "assignee_id": assignee_id,
                "chat_id": m.chat.id,
                "created_by": m.from_user.id,
                "remind_at": parsed.remind_at,
                "status": "active",
            }
            await safe_kafka_send(CONF.kafka.topics.tasks, event_payload)
            tag = await get_user_tag(assignee_id)
            await m.reply(f"🆕 {parsed.description} {tag}".strip())
            return

        # 4. Просто пишем сырое сообщение в Kafka
        await safe_kafka_send(
            CONF.kafka.topics.raw,
            {
                "message_id": m.message_id,
                "chat_id": m.chat.id,
                "from_id": m.from_user.id,
                "text": text_raw,
                "date": m.date.isoformat(),
            },
        )
    finally:  # ВЫНЕСЕН ВНЕ БЛОКА if parsed!
        typing_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await typing_task

# ───── Планировщик напоминаний ──────────────────────────────────────────────
SCHEDULER = AsyncIOScheduler(timezone=now_msk().tzinfo)


async def send_morning() -> None:
    msg = f"🌞 Доброе утро!\nСегодня {now_msk():%A, %d %B}.\n{random_hint()}"
    await BOT.send_message(CONF.telegram.main_chat, msg)


async def send_hint() -> None:
    await BOT.send_message(CONF.telegram.main_chat, f"💡 {random_hint()}")


def schedule_tasks() -> None:
    SCHEDULER.add_job(send_morning, "cron", hour=9, minute=0)
    for hour, minute in [(9, 30), (13, 0), (15, 30)]:
        SCHEDULER.add_job(send_hint, "cron", hour=hour, minute=minute)


# ───── Жизненный цикл ───────────────────────────────────────────────────────
async def on_startup() -> None:
    global KAFKA_PRODUCER
    import os
    log.info(f"KAFKA_BROKERS from env: {os.environ.get('KAFKA_BROKERS')!r}")
    log.info(f"Parsed brokers: {CONF.kafka.brokers!r}")
    try:
        log.info(f"Kafka brokers from config: {CONF.kafka.brokers!r}")
        KAFKA_PRODUCER = AIOKafkaProducer(
            bootstrap_servers=CONF.kafka.brokers,
            value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode(),
            linger_ms=100,
        )
        await KAFKA_PRODUCER.start()
        log.info("Kafka producer started.")
    except Exception as e:
        log.error(f"Kafka producer FAILED to start: {e}", exc_info=True)
        KAFKA_PRODUCER = None

    schedule_tasks()
    SCHEDULER.start()
    log.info("Scheduler started.")


async def on_shutdown() -> None:
    log.info("Shutting down...")
    SCHEDULER.shutdown(wait=False)
    if KAFKA_PRODUCER:
        await KAFKA_PRODUCER.stop()
    await BOT.session.close()
    await ENGINE.dispose()
    await OPENAI_CLIENT.close()
    await HTTPX_CLIENT.aclose()
    log.info("Shutdown complete.")


# ───── Точка входа ──────────────────────────────────────────────────────────
def main() -> None:
    try:
        asyncio.run(DP.start_polling(BOT, on_startup=on_startup, on_shutdown=on_shutdown))
    except (KeyboardInterrupt, SystemExit):
        log.info("Interrupted by user")


if __name__ == "__main__":
    main()

