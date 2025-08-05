"""
MOSCOS‑bot — «умная секретарша»: фиксирует задачи, напоминает, ведёт рейтинг,
понимает русскую речь и /команды, не мешает общению. (версия с «глубинной памятью»)
© MOSCOS 2025
"""
from __future__ import annotations

###############################################################################
# 1. standard‑lib
###############################################################################
import asyncio
import contextlib
import json
import logging
import random
import re
import dateparser
import html
import time
import socket
from collections import deque
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Final, Optional


###############################################################################
# 2. third‑party
###############################################################################
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatAction, ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiokafka import AIOKafkaProducer
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from httpx import AsyncClient, Timeout
from openai import AsyncOpenAI
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import text as sql
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

###############################################################################
# 3. internal
###############################################################################
from core.config import cfg
from core.constants import (
    DEFAULT_MEMORY_LENGTH,
    TASKS_PAGE_SIZE,
)
from core.logger import setup_logger

log = setup_logger("moscos.bot", "bot.log")
log.info("====== Запуск MOSCOS‑bot (версия 1.5.0) ======")


###############################################################################
# ────────────────────────────  конфиг & клиенты  ────────────────────────────
###############################################################################

STOPWORDS = {
    "добрый день", "спасибо", "ок", "окей", "хорошо", "понял", "поняла",
    "свидетельство", "приложение", "реестр", "документ", "да", "нет", "ага",
    "лол", "ку", "тест", "скопируй текст", "отправь скрин", "голосовое сообщение"
}
def is_chatter(text):
    text = (text or "").lower().strip()
    return text in STOPWORDS or len(text) < 7


log = setup_logger("moscos.bot", "bot.log")
CONF = cfg()

BOT = Bot(CONF.telegram.token,
          default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN))
DP, ROUTER = Dispatcher(), Router()
DP.include_router(ROUTER)

HTTPX  = AsyncClient(timeout=Timeout(20))
OPENAI = AsyncOpenAI(api_key=CONF.openai.key, http_client=HTTPX)

ENGINE: AsyncEngine = create_async_engine(CONF.db.async_url, pool_pre_ping=True)
SessionMaker = async_sessionmaker(ENGINE, expire_on_commit=False)

@asynccontextmanager
async def db() -> AsyncSession:
    async with SessionMaker() as s:
        yield s

# Kafka (ленивое подключение)
PRODUCER: Optional[AIOKafkaProducer] = None
async def kafka() -> AIOKafkaProducer:
    global PRODUCER
    if PRODUCER and not PRODUCER._closed:
        return PRODUCER
    PRODUCER = AIOKafkaProducer(
        bootstrap_servers=CONF.kafka.brokers,
        value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode(),
    )
    await PRODUCER.start()
    log.info("Kafka producer ready")
    return PRODUCER

###############################################################################
# ─────────────────────────────  константы / util  ────────────────────────────
###############################################################################
MENTION_RE = re.compile(r"\bбот\b|@MoscosAlertBot", re.I)

HINTS: Final[list[str]] = [
    "Не забывайте указывать дедлайн.",
    "Команда /mytasks покажет ваши активные задачи.",
    "«Покажи все» — список задач команды.",
    "«Измени задачу 5: …» — поменять описание.",
]

HELP_TEXT = (
    "🤖 MOSCOS‑секретарь\n"
    "\n"
    "🔹 /ping — Проверка связи\n"
    "🔹 /health — Проверка сервисов\n"
    "🔹 /mytasks — Ваши задачи\n"
    "🔹 /alltasks — Все задачи чата\n"
    "🔹 /task 42 — Подробно о задаче №42\n"
    "🔹 /done 42 — Отметить задачу №42 как выполненную\n"
    "🔹 /undone 42 — Вернуть задачу №42 в работу\n"
    "🔹 /search текст — Поиск задач по тексту\n"
    "\n"
    "Пишите обычным языком:\n"
    "— Покажи все задачи\n"
    "— Мои задачи\n"
    "— Выполнил задачу 5\n"
    "— Измени задачу 8: отправить сегодня\n"
    "— Ищи отчёты по проекту\n"
    "…и др.\n"
    "\n"
    "⚡️ Я понимаю фразы из переписки, сам выделяю задачи, контролирую дедлайны и напоминаю!\n"
    "Всё для того, чтобы ничего не потерялось 🚀"
)


MEMORY_LEN: int = getattr(CONF, "memory_length", DEFAULT_MEMORY_LENGTH)

def now_msk() -> datetime:
    from zoneinfo import ZoneInfo
    return datetime.now(tz=ZoneInfo("Europe/Moscow"))

async def show_typing(chat_id: int):
    """Имитация «печатает…»"""
    try:
        while True:
            await BOT.send_chat_action(chat_id, ChatAction.TYPING)
            await asyncio.sleep(4)
    except asyncio.CancelledError:
        pass

###############################################################################
# ────────────────────────────────  модели  ──────────────────────────────────
###############################################################################
class LLMTask(BaseModel):
    type: str = Field(pattern="^(task|reminder)$")
    description: str
    assignee_username: Optional[str] = None
    remind_at: Optional[str] = None       # raw‑строка («завтра», «17:00», …)

class Intent(BaseModel):
    intent: str                           # show_my, complete, search, …
    task_id: Optional[int] = None
    text:    Optional[str] = None

###############################################################################
# ──────────────────────────  память последних сообщений  ─────────────────────
###############################################################################
# message_memory[user_id] = deque[str]  (макс. MEMORY_LEN)
message_memory: dict[int, deque[str]] = {}

def remember(uid: int, text: str) -> None:
    dq = message_memory.setdefault(uid, deque(maxlen=MEMORY_LEN))
    dq.append(text)

def last_messages(uid: int) -> list[str]:
    return list(message_memory.get(uid, []))

###############################################################################
# ───────────────────────  OpenAI & парсеры (NLP)  ────────────────────────────
###############################################################################
async def llm(messages: list[dict], *, temp=0.3, json_mode=False) -> str:
    rsp = await OPENAI.chat.completions.create(
        model=CONF.openai.model,
        temperature=temp,
        messages=messages,
        **({"response_format": {"type": "json_object"}} if json_mode else {}),
    )
    return rsp.choices[0].message.content.strip()

# ---------- Intent -----------------------------------------------------------
INTENT_PROMPT = (
    "Ты корпоративный секретарь‑бот. На основе диалога определи намерение "
    "пользователя и верни **ТОЛЬКО** JSON: "
    '{"intent": str, "task_id": int|null, "text": str|null}. '
    "intent ∈ {show_my, show_all, show_one, complete, undone, "
    "update_desc, search, help, unknown}. "
    "Учитывай контекст последних сообщений."
)

async def parse_intent(text: str, ctx: list[str]) -> Optional[Intent]:
    try:
        raw = await llm(
            [
                {"role": "system", "content": INTENT_PROMPT},
                {"role": "user",   "content": "\n".join(ctx + [text])},
            ],
            temp=0.15,
            json_mode=True,
        )
        if raw.lower() == "null":
            return None
        return Intent.model_validate_json(raw)
    except (ValidationError, Exception):
        return None

# ---------- Task -------------------------------------------------------------
TASK_PROMPT = (
    "Ты корпоративный секретарь. "
    "Если пользователь явно ставит ЗАДАЧУ (есть действие, исполнитель и/или срок), верни JSON. "
    "Если это обсуждение, благодарность, уточнение, вопрос, пересылка, комментарий, болтовня или файл — всегда возвращай null."
)


async def parse_task(text: str, ctx: list[str]) -> Optional[LLMTask]:
    try:
        raw = await llm(
            [
                {"role": "system", "content": TASK_PROMPT},
                {"role": "user",   "content": "\n".join(ctx + [text])},
            ],
            temp=0.25,
            json_mode=True,
        )
        if raw.lower() == "null":
            return None
        return LLMTask.model_validate_json(raw)
    except (ValidationError, Exception):
        return None

async def answer_llm(question: str, ctx: list[str]) -> str:
    try:
        return await llm(
            [
                {"role": "system", "content": "Ты корпоративный ассистент. Отвечай кратко и по делу."},
                {"role": "user",   "content": "\n".join(ctx + [question])},
            ],
            temp=0.4,
        )
    except Exception:
        return "🤖 Сейчас не могу ответить."

###############################################################################
# ──────────────────────────  БД‑утилиты  ─────────────────────────────────────
###############################################################################
async def save_user(u: types.User):
    async with db() as s:
        await s.execute(
            sql("INSERT INTO users (id,username,first_name,last_name) "
                "VALUES (:i,:u,:f,:l) "
                "ON CONFLICT(id) DO UPDATE SET "
                "username=EXCLUDED.username, first_name=EXCLUDED.first_name, last_name=EXCLUDED.last_name"),
            {"i": u.id, "u": u.username, "f": u.first_name, "l": u.last_name},
        )
        await s.commit()

async def tag(uid: Optional[int]) -> str:
    if not uid:
        return ""
    async with db() as s:
        row = (await s.execute(sql("SELECT username,first_name,last_name FROM users WHERE id=:id"), {"id": uid})).first()
    if not row:
        return f"[{uid}]"
    username, first, last = row
    return f"@{username}" if username else (f"{first} {last}".strip() or f"[{uid}]")

###############################################################################
# ──────────────────────────  UI: список задач  ───────────────────────────────
###############################################################################
async def list_tasks(msg: Message, *, assignee: Optional[int], page=1, search=""):
    MAX_TASK_LINES = 25
    MAX_REPLY_LEN = 3800

    async with db() as s:
        clause, p = "FROM events WHERE chat_id=:cid", {"cid": msg.chat.id}
        if assignee:
            clause += " AND assignee_id=:uid"
            p["uid"] = assignee
        if search:
            clause += " AND description ILIKE :q"
            p["q"] = f"%{search}%"
        rows = (await s.execute(
            sql(f"SELECT id,description,status {clause} ORDER BY id DESC LIMIT :l OFFSET :o"),
            {**p, "l": TASKS_PAGE_SIZE, "o": (page - 1) * TASKS_PAGE_SIZE},
        )).all()

    rows = rows[:MAX_TASK_LINES]
    if not rows:
        return await msg.reply("Нет задач.")

    hdr = "Мои задачи" if assignee else "Задачи чата"
    lines = [f"*{hdr} (стр. {page})*"]
    for r in rows:
        emoji = "✅" if r.status == "done" else "🔴"
        lines.append(f"{emoji} `#{r.id}` {r.description[:60]}")

    # Лимит на размер сообщения Telegram
    reply = ""
    for line in lines:
        if len(reply) + len(line) > MAX_REPLY_LEN:
            reply += "\n..."
            break
        reply += line + "\n"

    kb = InlineKeyboardBuilder()
    if page > 1:
        kb.button(text="⬅", callback_data=f"pg:{assignee}:{page-1}:{search}")
    if len(rows) == TASKS_PAGE_SIZE:
        kb.button(text="➡", callback_data=f"pg:{assignee}:{page+1}:{search}")

    await msg.reply(reply, reply_markup=kb.as_markup())


@ROUTER.callback_query(F.data.startswith("pg:"))
async def cb_pg(c: types.CallbackQuery):
    _, uid, pg, q = c.data.split(":", 3)
    await list_tasks(c.message,
                     assignee=None if uid == "None" else int(uid),
                     page=int(pg),
                     search=q)
    await c.answer()

@ROUTER.callback_query(F.data.startswith("done:"))
async def cb_done(c: types.CallbackQuery):
    tid = int(c.data.split(":")[1])
    try:
        await mark_status(tid, "done", c.message)
        await c.message.edit_text("✅ Задача выполнена!")
    except Exception as ex:
        await c.answer("Ошибка: задача не найдена или уже завершена.", show_alert=True)
    else:
        await c.answer()


@ROUTER.callback_query(F.data.startswith("fail:"))
async def cb_fail(c: types.CallbackQuery):
    tid = int(c.data.split(":")[1])
    await mark_status(tid, "failed", c.message)
    await c.message.edit_text("❌ Задача отменена!")
    await c.answer()



###############################################################################
# ────────────────────────  напоминания / рейтинг  ────────────────────────────
###############################################################################
async def remind_job():
    now, hl = datetime.now(UTC), datetime.now(UTC) + timedelta(hours=1)
    async with db() as s:
        rows = (await s.execute(
            sql("SELECT id,description,assignee_id "
                "FROM events WHERE status='active' AND remind_at BETWEEN :n AND :h"),
            {"n": now, "h": hl},
        )).all()
    for r in rows:
        if r.assignee_id:
            try:
                await BOT.send_message(
                    r.assignee_id,
                    f"⏰ Через час дедлайн `#{r.id}`: {r.description}",
                )
            except Exception:
                pass

async def leaderboard_job():
    week = datetime.now(UTC) - timedelta(days=7)
    async with db() as s:
        rows = (await s.execute(
            sql("SELECT assignee_id, COUNT(*) cnt, "
                "AVG(EXTRACT(EPOCH FROM (completed_at - created_at))/3600) hrs "
                "FROM events WHERE status='done' AND completed_at>=:d "
                "GROUP BY assignee_id ORDER BY cnt DESC"),
            {"d": week},
        )).all()
    if not rows:
        return

    msg = ["🏆 <b>Топ исполнителей недели</b>"]
    for i, r in enumerate(rows, 1):
        place = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
        msg.append(f"{place} {await tag(r.assignee_id)} — {r.cnt} задач, ⏱ {r.hrs:.1f} ч")

    await BOT.send_message(CONF.telegram.main_chat, "\n".join(msg), parse_mode="HTML")


###############################################################################
# ───────────────────────────  Slash‑команды  ────────────────────────────────
###############################################################################
@ROUTER.message(CommandStart())
async def cmd_start(m: Message):
    await save_user(m.from_user)
    await m.reply(f"👋 Привет, {m.from_user.first_name}!\nНапиши /help для справки.")

@ROUTER.message(Command("help"))
async def cmd_help(m: Message):
    await m.answer(HELP_TEXT, parse_mode="HTML")

@ROUTER.message(Command("init_chats"))
async def cmd_init_chats(m: Message):
    """Админ-команда: проверить и инициализировать все уникальные чаты (ручной тест)"""
    # Проверка: есть ли уже запись о чате в БД
    chat_id = m.chat.id
    async with db() as s:
        res = await s.execute(sql("SELECT id FROM chats WHERE id=:id"), {"id": chat_id})
        exists = res.scalar()
        if exists:
            await m.reply(f"Чат {chat_id} уже инициализирован.")
        else:
            await s.execute(sql("INSERT INTO chats (id, type, title) VALUES (:id, :type, :title)"),
                            {"id": chat_id, "type": m.chat.type, "title": m.chat.title})
            await s.commit()
            await m.reply(f"Чат {chat_id} успешно инициализирован.")


@ROUTER.message(Command("memdebug"))
async def cmd_memdebug(m: Message):
    ctx = last_messages(m.from_user.id)
    if ctx:
        await m.reply("🧠 Вот твои последние сообщения:\n\n" + "\n".join(f"- {line}" for line in ctx))
    else:
        await m.reply("Память пуста.")


@ROUTER.message(Command("ping"))
async def cmd_ping(m: Message):
    await m.answer("pong")

@ROUTER.message(Command("mytasks"))
async def cmd_mytasks(m: Message):
    await list_tasks(m, assignee=m.from_user.id)

@ROUTER.message(Command("alltasks"))
async def cmd_alltasks(m: Message):
    await list_tasks(m, assignee=None)

@ROUTER.message(Command("task"))
async def cmd_task(m: Message):
    arg = (m.text.split(maxsplit=1)[1].strip() if len(m.text.split(maxsplit=1)) > 1 else "")
    if not arg.isdigit():
        return await m.reply("Пример: /task 42")
    await show_task(m, int(arg))

async def show_task(m: Message, tid: int):
    async with db() as s:
        row = (await s.execute(
            sql("SELECT id,description,status,assignee_id,remind_at "
                "FROM events WHERE id=:id"), {"id": tid})
        ).first()
    if not row:
        return await m.reply("Задача не найдена.")

    # Кнопка "Выполнено" только для невыполненных задач!
    kb = None
    if row.status != "done":
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Выполнено", callback_data=f"done:{row.id}"),
                    InlineKeyboardButton(text="❌ Не выполнено", callback_data=f"fail:{row.id}")
                ]
            ]
        )

    desc = html.escape(row.description)
    user = html.escape(await tag(row.assignee_id))
    dt = html.escape(row.remind_at or "-")
    await m.reply(
        f"<b>#{row.id}</b> {'✅' if row.status == 'done' else '🔴'}<br>"
        f"{desc}<br>Исполнитель: {user}<br>Дедлайн: {dt}",
        parse_mode="HTML",
        reply_markup=kb
    )


@ROUTER.message(Command("search"))
async def cmd_search(m: Message):
    # Вытаскиваем аргумент команды вручную из текста сообщения
    query = (m.text.split(maxsplit=1)[1].strip() if len(m.text.split(maxsplit=1)) > 1 else "")
    if not query:
        return await m.reply("Пример: /search отчёт")
    await list_tasks(m, assignee=m.from_user.id, search=query)


###############################################################################
# ───────────────────────────────  /health  ──────────────────────────────────
###############################################################################

BOT_VERSION = "1.6.0"

@ROUTER.message(F.text.casefold() == "/health")
async def cmd_health(m: Message):
    from time import perf_counter

    results: list[str] = []
    checks = []

    log.info(f"/health requested by {m.from_user.id} ({await tag(m.from_user.id)})")

    # DB
    t0 = perf_counter()
    try:
        async with ENGINE.connect() as c:
            await c.execute(sql("SELECT 1"))
        elapsed = int((perf_counter() - t0) * 1000)
        results.append(f"✅ <b>DB</b> <code>{elapsed}мс</code>")
        log.info(f"DB health: OK ({elapsed} ms)")
    except Exception as e:
        results.append(f"❌ <b>DB</b> <code>{str(e)}</code>")
        log.error(f"DB health: {e}")

    # Kafka
    t0 = perf_counter()
    try:
        await (await kafka()).send_and_wait(
            topic=CONF.kafka.topics.raw,
            value={"ts": datetime.now(UTC).isoformat()},
        )
        elapsed = int((perf_counter() - t0) * 1000)
        results.append(f"✅ <b>Kafka</b> <code>{elapsed}мс</code>")
        log.info(f"Kafka health: OK ({elapsed} ms)")
    except Exception as e:
        results.append(f"❌ <b>Kafka</b> <code>{str(e)}</code>")
        log.error(f"Kafka health: {e}")

    # OpenAI
    t0 = perf_counter()
    try:
        await llm([{"role": "user", "content": ""}], temp=0.4)
        elapsed = int((perf_counter() - t0) * 1000)
        results.append(f"✅ <b>AI</b> <code>{elapsed}мс</code>")
        log.info(f"OpenAI health: OK ({elapsed} ms)")
    except Exception as e:
        results.append(f"❌ <b>AI</b> <code>{str(e)}</code>")
        log.error(f"OpenAI health: {e}")

    # ERP (если настроено)
    erp_url = getattr(CONF, "erp_url", None)
    if erp_url:
        t0 = perf_counter()
        try:
            r = await HTTPX.get(erp_url, timeout=5)
            elapsed = int((perf_counter() - t0) * 1000)
            if r.status_code == 200:
                results.append(f"✅ <b>ERP</b> <code>{elapsed}мс</code>")
                log.info(f"ERP health: OK ({elapsed} ms)")
            else:
                results.append(f"❌ <b>ERP</b> <code>{r.status_code}</code>")
                log.warning(f"ERP health: status {r.status_code}")
        except Exception as e:
            results.append(f"❌ <b>ERP</b> <code>{str(e)}</code>")
            log.error(f"ERP health: {e}")

    msg = (
        "<b>MOSCOS‑бот: Healthcheck</b>\n"
        f"{' | '.join(results)}\n"
        f"v{BOT_VERSION} | <code>{socket.gethostname()}</code> | <code>{datetime.now().strftime('%H:%M:%S')}</code>"
    )
    await m.reply(msg, parse_mode="HTML")


###############################################################################
# ───────────────────────────  Главный handler  ──────────────────────────────
###############################################################################
@ROUTER.message()
async def incoming(m: Message):
    await save_user(m.from_user)
    remember(m.from_user.id, m.text or "")

    # Логируем память сразу после сохранения
    ctx = last_messages(m.from_user.id)[:-1]
    log.info(f"[MEMORY] User {m.from_user.id} last messages: {ctx}")

    # Новый фильтр: не реагируем на болтовню/обсуждение/файлы
    if is_chatter(m.text) or m.content_type != "text":
        return


    typing_task = asyncio.create_task(show_typing(m.chat.id))
    try:
        ctx = last_messages(m.from_user.id)[:-1]  # всё, кроме текущего

        # 1. intent‑NLP
        if (inp := await parse_intent(m.text or "", ctx)) and await exec_intent(m, inp):
            return

        # 2. direct question to bot
        if m.text and (m.text.endswith("?") or MENTION_RE.search(m.text)):
            return await m.reply(await answer_llm(m.text, ctx))

        # 3. task detection
        if (t := await parse_task(m.text or "", ctx)):
            return await register_task(m, t)

        # 4. raw log to Kafka
        await safe_kafka_send(CONF.kafka.topics.raw, {
            "chat_id": m.chat.id,
            "from_id": m.from_user.id,
            "text": m.text,
            "ts": datetime.now(UTC).isoformat(),
        })
    finally:
        typing_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await typing_task

###############################################################################
# ───────────────────────────  Task helpers  ─────────────────────────────────
###############################################################################
async def exec_intent(m: Message, i: Intent) -> bool:
    if i.intent == "show_my":
        await list_tasks(m, assignee=m.from_user.id)
    elif i.intent == "show_all":
        await list_tasks(m, assignee=None)
    elif i.intent == "show_one" and i.task_id:
        await show_task(m, i.task_id)
    elif i.intent == "complete" and i.task_id:
        await mark_status(i.task_id, "done", m)
    elif i.intent == "undone" and i.task_id:
        await mark_status(i.task_id, "active", m)
    elif i.intent == "update_desc" and i.task_id and i.text:
        await update_desc(i.task_id, i.text, m)
    elif i.intent == "search" and i.text:
        await list_tasks(m, assignee=m.from_user.id, search=i.text)
    elif i.intent == "help":
        await m.reply(HELP_TEXT)
    else:
        return False
    return True

async def mark_status(tid: int, st: str, m: Message):
    async with db() as s:
        await s.execute(
            sql("UPDATE events SET status=:s, completed_at=NOW() AT TIME ZONE 'UTC' "
                "WHERE id=:id"),
            {"s": st, "id": tid},
        )
        await s.commit()
    await m.reply("✅ Выполнено!" if st == "done" else "🔁 Вернул в работу")

async def update_desc(tid: int, desc: str, m: Message):
    async with db() as s:
        await s.execute(sql("UPDATE events SET description=:d WHERE id=:id"), {"d": desc, "id": tid})
        await s.commit()
    await m.reply("📝 Описание обновлено")

# ------------------- уточнения при постановке задачи ------------------------
import time
pending_state: dict[int, tuple[LLMTask, float]] = {}

def parse_deadline(raw: str) -> Optional[str]:
    dt = dateparser.parse(
        raw,
        languages=["ru"],
        settings={"PREFER_DATES_FROM": "future", "RELATIVE_BASE": now_msk()},
    )
    if not dt:
        return None
    return dt.astimezone().isoformat(timespec="minutes")

async def get_active_usernames(chat_id=None) -> list[str]:
    async with db() as s:
        if chat_id:
            rows = await s.execute(sql(
                "SELECT DISTINCT username FROM users "
                "WHERE username IS NOT NULL AND username != '' AND last_chat_id=:cid"
            ), {"cid": chat_id})
        else:
            rows = await s.execute(sql("SELECT username FROM users WHERE username IS NOT NULL AND username != ''"))
        return [f"@{row[0]}" for row in rows.fetchall()]


async def register_task(m: Message, t: LLMTask):
    uid = m.from_user.id

    # --- 1. Проверка pending-state (ожидание уточнений) ---
    entry = pending_state.get(uid)
    prev = None
    if entry:
        prev, created_at = entry
        # Автоочистка pending после 10 минут
        if time.time() - created_at > 600:
            pending_state.pop(uid)
            prev = None

    # --- 2. Список «пустых» глаголов, которые не считаются задачами ---
    BAD_VERBS = {
        "напомнить", "напоминание", "сделать", "позвонить", "отправить",
        "сообщить", "спросить", "уточнить", "узнать", "обсудить"
    }
    desc_clean = (t.description or "").strip().lower()
    if desc_clean in BAD_VERBS or not t.description or len(desc_clean) < 8:
        return  # Не создаём задачу из мусора

    # --- 3. Если ждали уточнение — подтянуть недостающие поля из pending ---
    if prev:
        t.description = prev.description
        if not t.remind_at:
            t.remind_at = parse_deadline(m.text or "") or prev.remind_at
        if not t.assignee_username:
            t.assignee_username = prev.assignee_username

    # --- 4. Проверяем обязательные поля, если их нет — сохраняем state и уточняем ---
    if not t.remind_at:
        pending_state[uid] = (t, time.time())
        return await m.reply("🕒 Когда дедлайн? Например: «до пятницы», «17:00», «завтра».")

    if not t.assignee_username:
        pending_state[uid] = (t, time.time())
        return await m.reply("Кто исполнитель? Напишите «@user» или «мне».")

    # --- 5. Определяем ID исполнителя ---
    assignee_id = None
    uname = (t.assignee_username or "").strip().lower()
    if uname in {"", "мне", "я", "myself"}:
        assignee_id = uid
    else:
        if uname.startswith("@"):
            uname = uname[1:]
        async with db() as s:
            row = (await s.execute(
                sql("SELECT id FROM users WHERE LOWER(username)=:u"), {"u": uname}
            )).first()
            assignee_id = row.id if row else None

    # --- 6. Если не найден — предлагаем варианты ---
    if not assignee_id:
        user_list = await get_active_usernames()
        msg = "Не знаю такого пользователя. Напишите «@user» или «мне»."
        if user_list:
            msg += "\nДоступные исполнители: " + ", ".join(user_list)
        pending_state[uid] = (t, time.time())
        return await m.reply(msg)

    # --- 7. Всё ок — очищаем pending и сохраняем задачу ---
    pending_state.pop(uid, None)

    payload = {
        "type": t.type,
        "description": t.description,
        "assignee_id": assignee_id,
        "chat_id": m.chat.id,
        "created_by": uid,
        "remind_at": t.remind_at,
        "status": "active",
    }
    await safe_kafka_send(CONF.kafka.topics.tasks, payload)

    # --- 8. Красивый вывод, HTML-экранирование ---
    dt_human = datetime.fromisoformat(t.remind_at).strftime("%d.%m %H:%M")
    desc = html.escape(t.description)
    user = html.escape(await tag(assignee_id))
    dt = html.escape(dt_human)
    await m.reply(f"🆕 {desc} {user} (до {dt})", parse_mode="HTML")

    log.info(f"Поставлена задача: {desc} -> {user} (до {dt})")


# -------------------------  Kafka helper  ------------------------------------
async def safe_kafka_send(topic: str, data: dict):
    try:
        await (await kafka()).send_and_wait(topic=topic, value=data)
    except Exception as e:
        log.warning("Kafka send error: %s", e)

###############################################################################
# ─────────────────────────────  Scheduler  ───────────────────────────────────
###############################################################################
SCHED = AsyncIOScheduler(timezone=now_msk().tzinfo)
SCHED.add_job(remind_job,     "interval", minutes=30)
SCHED.add_job(leaderboard_job,"cron",     day_of_week="mon", hour=9)
SCHED.add_job(lambda: BOT.send_message(
        CONF.telegram.main_chat,
        f"🌞 Доброе утро!\nСегодня {now_msk():%A, %d %B}."),
    "cron", hour=9)
for h, m_ in [(9, 30), (13, 0), (15, 30)]:
    SCHED.add_job(lambda: BOT.send_message(CONF.telegram.main_chat,
                                           f"💡 {random.choice(HINTS)}"),
                  "cron", hour=h, minute=m_)

###############################################################################
# ─────────────────────────────  Lifecycle  ───────────────────────────────────
###############################################################################
async def startup():
    log.info("→ Инициализация бота MOSCOS...")
    try:
        await kafka()
        log.info("→ Kafka: готово")
    except Exception as e:
        log.error(f"Kafka connection error: {e}")
    SCHED.start()
    log.info("→ Планировщик задач (apscheduler) стартовал")
    log.info(f"→ BOT user: {await BOT.me()}")


async def shutdown():
    log.info("→ Остановка MOSCOS‑bot ...")
    SCHED.shutdown(wait=False)
    if PRODUCER:
        await PRODUCER.stop()
        log.info("→ Kafka producer остановлен")
    await HTTPX.aclose()
    await ENGINE.dispose()
    log.info("→ Все соединения закрыты")


from middlewares.access import AccessMiddleware

# Создай функцию-фабрику для передачи SessionMaker через data
class DBSessionMiddleware:
    def __init__(self, session_maker):
        self.session_maker = session_maker

    async def __call__(self, handler, event, data):
        async with self.session_maker() as session:
            data['session'] = session
            return await handler(event, data)

DP.message.middleware(DBSessionMiddleware(SessionMaker))
DP.message.middleware(AccessMiddleware())

def main():
    asyncio.run(DP.start_polling(BOT, on_startup=startup, on_shutdown=shutdown))

if __name__ == "__main__":  # pragma: no cover
    main()
