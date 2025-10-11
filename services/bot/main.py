"""
MOSCOS-bot — «умная секретарша»: фиксирует задачи, напоминает, ведёт рейтинг,
понимает русскую речь и /команды, не мешает общению. (версия с «глубинной памятью»)
© MOSCOS 2025
"""
from __future__ import annotations

###############################################################################
# 1) standard-lib
###############################################################################
import asyncio
import contextlib
import html
import json
import random
import socket
import time
from collections import deque
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Optional, Tuple, Dict, Deque, List

import dateparser

###############################################################################
# 2) third-party
###############################################################################
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatAction, ParseMode
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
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

# Kafka: используем confluent-kafka, как в requirements.txt
from confluent_kafka import Producer  # type: ignore

###############################################################################
# 3) internal
###############################################################################
from core.config import cfg
from core.constants import (
    BOT_ADMIN_ID,
    DEFAULT_MEMORY_LENGTH,
    TASKS_PAGE_SIZE,
    build_help_text,
)
from core.logger import setup_logger
from middlewares.access import AccessMiddleware

# Хэндлер справки (на отдельном роутере)
try:
    from handlers.help import router as help_router
    from handlers.admin import router as admin_router
except Exception:
    # запасной путь, если структура пакетов иная
    from services.bot.handlers.help import router as help_router
    from services.bot.handlers.admin import router as admin_router

# Доп. роутеры базы знаний (если уже добавлены в проект)
try:
    from handlers.admin_knowledge import router as admin_kb_router  # type: ignore
    from handlers.auto_knowledge import router as auto_kb_router  # type: ignore
except Exception:
    admin_kb_router = None
    auto_kb_router = None

BOT_VERSION = "1.7.0"
log = setup_logger("moscos.bot", "bot.log")
log.info("====== Запуск MOSCOS-bot (версия %s) ======", BOT_VERSION)

###############################################################################
# 4) конфиг и клиенты
###############################################################################
CONF = cfg()

# Единый HTTP-клиент (для OpenAI и /health → ERP)
HTTPX = AsyncClient(timeout=Timeout(20))

# OpenAI (json-mode поддержан в openai>=1.3+, у нас 1.23.0)
OPENAI = AsyncOpenAI(api_key=CONF.openai.key, http_client=HTTPX)

# Бот — по умолчанию HTML (в коде ниже везде HTML-разметка)
BOT = Bot(
    token=CONF.telegram.token,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)

# Динамические сведения о боте (для упоминаний и контекста)
BOT_USERNAME: Optional[str] = None
BOT_USER_ID: Optional[int] = None

# БД
ENGINE: AsyncEngine = create_async_engine(CONF.db.async_url, pool_pre_ping=True)
SessionMaker = async_sessionmaker(ENGINE, expire_on_commit=False)

@asynccontextmanager
async def db() -> AsyncSession:
    async with SessionMaker() as s:
        yield s

# Kafka (confluent-kafka)
KAFKA: Optional[Producer] = None


def _kafka_init() -> None:
    global KAFKA
    if KAFKA is not None:
        return
    conf = {
        "bootstrap.servers": ",".join(CONF.kafka.brokers),
        "client.id": f"moscos-bot-{socket.gethostname()}",
        "enable.idempotence": True,
        "linger.ms": 5,
        "acks": "all",
    }
    KAFKA = Producer(conf)
    log.info("Kafka producer ready")


def _kafka_send(topic: str, value: dict) -> None:
    assert KAFKA is not None, "Kafka producer is not initialized"
    payload = json.dumps(value, ensure_ascii=False).encode("utf-8")

    def _delivery(err, msg):
        if err is not None:
            log.warning("Kafka delivery error: %s", err)

    try:
        KAFKA.produce(topic=topic, value=payload, callback=_delivery)
    except BufferError:
        # очередь переполнена — дадим драйверу отправить накопившееся
        KAFKA.poll(0.5)
        KAFKA.produce(topic=topic, value=payload, callback=_delivery)
    KAFKA.poll(0)  # обслуживаем коллбеки


async def safe_kafka_send(topic: str, data: dict):
    try:
        _kafka_send(topic, data)
    except Exception as e:
        log.warning("Kafka send error: %s", e)


###############################################################################
# 5) константы / util
###############################################################################
STOPWORDS = {
    "добрый день",
    "спасибо",
    "ок",
    "окей",
    "хорошо",
    "понял",
    "поняла",
    "да",
    "нет",
    "ага",
    "лол",
    "ку",
    "тест",
    "скопируй текст",
    "отправь скрин",
    "голосовое сообщение",
}
def is_chatter(text: Optional[str]) -> bool:
    text = (text or "").lower().strip()
    return text in STOPWORDS or len(text) < 7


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


def is_mention(text: Optional[str]) -> bool:
    """Проверка явного упоминания бота в тексте."""
    if not text:
        return False
    t = text.lower()
    if "бот" in t:
        return True
    if BOT_USERNAME and f"@{BOT_USERNAME.lower()}" in t:
        return True
    return False


def should_answer_qa(m: Message, text: str) -> bool:
    """
    В ЛС можно отвечать на любой вопрос.
    В группах/супергруппах — только если есть явное упоминание бота (чтобы не «болтать ни с кем»).
    """
    chat_type = getattr(m.chat, "type", "private") or "private"
    if chat_type == "private":
        return text.endswith("?") or is_mention(text)
    # В группах — только по упоминанию
    return is_mention(text)


###############################################################################
# 6) модели (Pydantic)
###############################################################################
class LLMTask(BaseModel):
    type: str = Field(pattern="^(task|reminder)$")
    description: str
    assignee_username: Optional[str] = None
    remind_at: Optional[str] = None  # raw-строка («завтра», «17:00», …)


class Intent(BaseModel):
    intent: str  # show_my, show_all, ...
    task_id: Optional[int] = None
    text: Optional[str] = None
    type: Optional[str] = None  # 'task', 'reminder', или None


###############################################################################
# 7) память последних сообщений (по user+chat+thread)
###############################################################################
CtxKey = Tuple[int, int, Optional[int]]
# message_memory[(user_id, chat_id, thread_id)] = deque[str]
message_memory: Dict[CtxKey, Deque[str]] = {}


def key_for(m: Message) -> CtxKey:
    return (m.from_user.id, m.chat.id, getattr(m, "message_thread_id", None))


def remember_msg(m: Message) -> None:
    dq = message_memory.setdefault(key_for(m), deque(maxlen=getattr(CONF, "memory_length", DEFAULT_MEMORY_LENGTH)))
    dq.append(m.text or "")


def last_messages_for(m: Message) -> List[str]:
    return list(message_memory.get(key_for(m), []))


###############################################################################
# 8) OpenAI & парсеры (NLP)
###############################################################################
async def llm(messages: list[dict], *, temp=0.3, json_mode=False) -> str:
    rsp = await OPENAI.chat.completions.create(
        model=CONF.openai.model,
        temperature=temp,
        messages=messages,
        **({"response_format": {"type": "json_object"}} if json_mode else {}),
    )
    return (rsp.choices[0].message.content or "").strip()


INTENT_PROMPT = (
    "Ты корпоративный секретарь-бот для бизнес-чата. "
    "Твоя задача — определить по сообщениям пользователя, что именно он хочет сделать, и выдать результат ТОЛЬКО в JSON.\n"
    "Требуется вернуть структуру:\n"
    '{"intent": str, "task_id": int|null, "text": str|null, "type": str|null}.\n\n'
    "intent может принимать значения:\n"
    "— show_my        — показать мои задачи (или напоминания)\n"
    "— show_all       — показать все задачи (или напоминания) чата\n"
    "— show_reminders — показать мои напоминания\n"
    "— show_all_reminders — показать все напоминания чата\n"
    "— show_one       — подробно по задаче или напоминанию с номером\n"
    "— complete       — отметить задачу или напоминание выполненным\n"
    "— undone         — вернуть задачу в работу\n"
    "— update_desc    — изменить описание задачи\n"
    "— search         — поиск задач или напоминаний по тексту\n"
    "— help           — справка\n"
    "— unknown        — не удалось распознать\n\n"
    "Поля:\n"
    "• task_id — номер задачи/напоминания (если указан)\n"
    "• text    — поисковый или новый текст\n"
    "• type    — task/reminder/null (если можно определить по смыслу)\n\n"
    "Примеры сообщений:\n"
    "— 'Покажи все задачи'            → show_all, type=task\n"
    "— 'Мои напоминания'              → show_my, type=reminder\n"
    "— 'Готово 7'                     → complete, task_id=7, type=task\n"
    "— 'Ищи отчёты по проекту'        → search, text='отчёты по проекту', type=task\n"
    "— 'Напомни позвонить в 17:00'    → show_my, type=reminder\n"
    "— '/myreminders'                 → show_my, type=reminder\n"
    "— 'help'                         → help\n"
    "— 'Измени задачу 5: отправить отчет' → update_desc, task_id=5, text='отправить отчет', type=task\n\n"
    "Учитывай предыдущие сообщения пользователя — последние 10 фраз. "
    "Всегда строго JSON и только по смыслу!"
)

async def parse_intent(text: str, ctx: list[str]) -> Optional[Intent]:
    try:
        raw = await llm(
            [
                {"role": "system", "content": INTENT_PROMPT},
                {"role": "user", "content": "\n".join(ctx + [text])},
            ],
            temp=0.15,
            json_mode=True,
        )
        if not raw or raw.lower() == "null":
            return None
        return Intent.model_validate_json(raw)
    except (ValidationError, Exception) as e:
        log.debug("parse_intent fail: %s", e)
        return None


TASK_PROMPT = (
    "Ты — корпоративный секретарь-бот. "
    "Твоя задача: распознавать новые поручения и напоминания из рабочих переписок.\n\n"

    "Когда тебе приходит сообщение, выполни такие шаги:\n"
    "1. Попробуй понять, есть ли в сообщении постановка ЗАДАЧИ или НАПОМИНАНИЯ (то есть человеку нужно что-то сделать или не забыть).\n"
    "2. Если видишь явную задачу или напоминание, верни JSON с распарсенными полями:\n"
    "   {'type': 'task' или 'reminder', 'description': str, 'assignee_username': str|null, 'remind_at': str|null}\n"
    "   - description: коротко что сделать (без «нужно», «прошу» и лишнего)\n"
    "   - assignee_username: кому поручено (ник, имя, или null — если не указано)\n"
    "   - remind_at: срок (строка из текста, например «завтра», «до 18:00», или null если не найден)\n"
    "3. Если что-то из этого не указано — верни JSON с теми полями, которые нашёл, и оставь остальные как null.\n"
    "4. Если задача явно не распознаётся — верни null.\n\n"

    "Когда СЕКРЕТАРЬ-БОТ получает не все элементы задачи, он должен в коде (в диалоге) запросить у пользователя уточнение (например: 'Когда дедлайн?' или 'Кто исполнитель?').\n"
    "Никогда не делай догадок — если нет явного срока или исполнителя, не придумывай их, а просто ставь null.\n\n"

    "Правила:\n"
    "- 'task' — обычное поручение (например, 'Сделай отчёт', 'Иван, проверь смету').\n"
    "- 'reminder' — если есть слова 'напомни', 'не забудь', 'напомни мне'.\n"
    "- Если в тексте 'мне', 'я', 'myself', 'сам' — это значит исполнитель = отправитель.\n"
    "- Если нет явного срока, но действие есть — remind_at = null.\n"
    "- Если нет явного исполнителя, но действие и срок есть — assignee_username = null.\n"
    "- Никогда не формируй задачи из благодарностей, обсуждений, приветствий, переписок без действия.\n\n"

    "Примеры:\n"
    "- 'Кирилл, подготовь отчёт до пятницы' => {'type': 'task', 'description': 'подготовить отчёт', 'assignee_username': 'Кирилл', 'remind_at': 'до пятницы'}\n"
    "- 'Нужно, чтобы @ivan отправил договор' => {'type': 'task', 'description': 'отправить договор', 'assignee_username': 'ivan', 'remind_at': null}\n"
    "- 'Напомни позвонить через 2 дня' => {'type': 'reminder', 'description': 'позвонить', 'assignee_username': null, 'remind_at': 'через 2 дня'}\n"
    "- 'Закрыть вопрос с оплатой' => {'type': 'task', 'description': 'закрыть вопрос с оплатой', 'assignee_username': null, 'remind_at': null}\n"
    "- 'Спасибо!' — null\n"
    "- 'Перешли файл' — null\n"
    "- 'Сделай' — null\n"
    "- 'Завтра крайний срок' — null\n"
    "\n"
    "Всегда возвращай только один из двух вариантов: корректный JSON с теми полями, которые явно есть в тексте, либо null."
)


async def parse_task(text: str, ctx: list[str]) -> Optional[LLMTask]:
    try:
        raw = await llm(
            [
                {"role": "system", "content": TASK_PROMPT},
                {"role": "user", "content": "\n".join(ctx + [text])},
            ],
            temp=0.25,
            json_mode=True,
        )
        if not raw or raw.lower() == "null":
            return None
        return LLMTask.model_validate_json(raw)
    except (ValidationError, Exception) as e:
        log.debug("parse_task fail: %s", e)
        return None


async def answer_llm(question: str, ctx: list[str]) -> str:
    try:
        return await llm(
            [
                {"role": "system", "content": "Ты корпоративный ассистент. Отвечай кратко и по делу. Не выдумывай 'списки задач' и 'напоминания' — никогда их не перечисляй."},
                {"role": "user", "content": "\n".join(ctx + [question])},
            ],
            temp=0.4,
        )
    except Exception as e:
        log.debug("answer_llm fail: %s", e)
        return "🤖 Сейчас не могу ответить."


###############################################################################
# 9) списки/форматирование
###############################################################################
async def list_reminders(msg: Message, *, assignee: Optional[int], page=1):
    PAGE = 25
    async with db() as s:
        clause = "FROM events WHERE type='reminder' AND chat_id=:cid"
        p = {"cid": msg.chat.id}
        if assignee:
            clause += " AND assignee_id=:uid"
            p["uid"] = assignee
        rows = (
            await s.execute(
                sql(
                    f"SELECT id,description,remind_at,status {clause} "
                    "ORDER BY remind_at ASC NULLS LAST LIMIT :l OFFSET :o"
                ),
                {**p, "l": PAGE, "o": (page - 1) * PAGE},
            )
        )
    rows = rows.fetchall()

    if not rows:
        return await msg.reply("Нет напоминаний.")

    hdr = "Мои напоминания" if assignee else "Напоминания чата"
    lines = [f"<b>{hdr} (стр. {page})</b>"]
    for r in rows:
        rid, desc, rdt, st = r
        emoji = "✅" if st == "done" else "🔔"
        dth = rdt.strftime("%d.%m %H:%M") if rdt else "-"
        lines.append(f"{emoji} <code>#{rid}</code> {html.escape((desc or '')[:80])} (до {dth})")

    await msg.reply("\n".join(lines))


async def list_tasks(msg: Message, *, assignee: Optional[int], page=1, search=""):
    PAGE = TASKS_PAGE_SIZE
    MAX_REPLY_LEN = 3800

    async with db() as s:
        clause = "FROM events WHERE chat_id=:cid AND type='task'"
        p = {"cid": msg.chat.id}
        if assignee:
            clause += " AND assignee_id=:uid"
            p["uid"] = assignee
        if search:
            clause += " AND description ILIKE :q"
            p["q"] = f"%{search}%"
        rows = await s.execute(
            sql(
                f"SELECT id,description,status {clause} "
                "ORDER BY id DESC LIMIT :l OFFSET :o"
            ),
            {**p, "l": PAGE + 1, "o": (page - 1) * PAGE},
        )
        rows = rows.fetchall()
        has_next = len(rows) > PAGE
        rows = rows[:PAGE]

    if not rows:
        return await msg.reply("Нет задач.")

    hdr = "Мои задачи" if assignee else "Задачи чата"
    lines = [f"<b>{hdr} (стр. {page})</b>"]
    for r in rows:
        rid, desc, st = r
        emoji = "✅" if st == "done" else "🔴"
        lines.append(f"{emoji} <code>#{rid}</code> {html.escape((desc or '')[:80])}")

    # Ограничение по длине
    reply = ""
    for line in lines:
        if len(reply) + len(line) > MAX_REPLY_LEN:
            reply += "\n..."
            break
        reply += line + "\n"

    kb = InlineKeyboardBuilder()
    if page > 1:
        kb.button(text="⬅", callback_data=f"pg:{assignee}:{page - 1}:{search}")
    if has_next:
        kb.button(text="➡", callback_data=f"pg:{assignee}:{page + 1}:{search}")

    await msg.reply(reply, reply_markup=kb.as_markup())


async def show_task(m: Message, tid: int):
    async with db() as s:
        row = await s.execute(
            sql(
                "SELECT id,description,status,assignee_id,remind_at "
                "FROM events WHERE id=:id"
            ),
            {"id": tid},
        )
    row = row.first()
    if not row:
        return await m.reply("Задача не найдена.")

    rid, desc, st, assignee_id, rdt = row

    # Кнопки только если не done
    kb = None
    if st != "done":
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Выполнено", callback_data=f"done:{rid}"),
                    InlineKeyboardButton(text="❌ Не выполнено", callback_data=f"fail:{rid}"),
                ]
            ]
        )

    desc = html.escape(desc or "")
    user = html.escape(await tag(assignee_id))
    dt_h = rdt.strftime("%d.%m %H:%M") if rdt else "-"

    await m.reply(
        f"<b>#{rid}</b> {'✅' if st == 'done' else '🔴'}\n"
        f"{desc}\nИсполнитель: {user}\nДедлайн: {dt_h}",
        reply_markup=kb,
    )


###############################################################################
# 10) БД-утилиты
###############################################################################
async def ensure_chat(chat: types.Chat):
    """Гарантирует наличие записи о чате (для FK users_chats)."""
    title = chat.title or getattr(chat, "full_name", None) or chat.username or ""
    async with db() as s:
        await s.execute(
            sql(
                "INSERT INTO chats (id, title) VALUES (:id, :title) "
                "ON CONFLICT (id) DO NOTHING"
            ),
            {"id": chat.id, "title": title},
        )
        await s.commit()


async def save_user(u: types.User):
    async with db() as s:
        await s.execute(
            sql(
                "INSERT INTO users (id,username,first_name,last_name) "
                "VALUES (:i,:u,:f,:l) "
                "ON CONFLICT(id) DO UPDATE SET "
                "username=EXCLUDED.username, first_name=EXCLUDED.first_name, last_name=EXCLUDED.last_name"
            ),
            {"i": u.id, "u": u.username, "f": u.first_name, "l": u.last_name},
        )
        await s.commit()


async def tag(uid: Optional[int]) -> str:
    if not uid:
        return ""
    async with db() as s:
        row = await s.execute(
            sql("SELECT username,first_name,last_name FROM users WHERE id=:id"), {"id": uid}
        )
    row = row.first()
    if not row:
        return f"[{uid}]"
    username, first, last = row
    return f"@{username}" if username else (f"{first} {last}".strip() or f"[{uid}]")


async def touch_user_chat(user_id: int, chat_id: int):
    async with db() as s:
        await s.execute(
            sql(
                "INSERT INTO users_chats (user_id, chat_id, last_active) "
                "VALUES (:u, :c, now()) "
                "ON CONFLICT (user_id, chat_id) DO UPDATE SET last_active = EXCLUDED.last_active"
            ),
            {"u": user_id, "c": chat_id},
        )
        await s.commit()

###############################################################################
# 11) callback-handlers
###############################################################################
router = Router(name="main")

@router.callback_query(F.data.startswith("pg:"))
async def cb_pg(c: types.CallbackQuery):
    _, uid, pg, q = c.data.split(":", 3)
    await list_tasks(
        c.message,
        assignee=None if uid == "None" else int(uid),
        page=int(pg),
        search=q,
    )
    await c.answer()


@router.callback_query(F.data.startswith("done:"))
async def cb_done(c: types.CallbackQuery):
    tid = int(c.data.split(":")[1])
    try:
        await mark_status(tid, "done", c.message)
        await c.message.edit_text("✅ Задача выполнена!")
    except Exception as ex:
        log.error("cb_done error: %s", ex)
        await c.answer("Ошибка: задача не найдена или уже завершена.", show_alert=True)
    else:
        await c.answer()


@router.callback_query(F.data.startswith("fail:"))
async def cb_fail(c: types.CallbackQuery):
    tid = int(c.data.split(":")[1])
    await mark_status(tid, "failed", c.message)
    await c.message.edit_text("❌ Задача отменена!")
    await c.answer()


###############################################################################
# 12) напоминания / рейтинг
###############################################################################
async def remind_job():
    now, hl = datetime.now(UTC), datetime.now(UTC) + timedelta(hours=1)
    async with db() as s:
        rows = await s.execute(
            sql(
                "SELECT id,description,assignee_id "
                "FROM events WHERE status='active' AND remind_at BETWEEN :n AND :h"
            ),
            {"n": now, "h": hl},
        )
    rows = rows.fetchall()
    for rid, desc, uid in rows:
        if uid:
            try:
                await BOT.send_message(
                    uid, f"⏰ Через час дедлайн <code>#{rid}</code>: {html.escape(desc or '')}"
                )
            except Exception:
                pass


async def leaderboard_job():
    # Требуется столбец events.completed_at (см. ensure_schema_patches)
    week = datetime.now(UTC) - timedelta(days=7)
    async with db() as s:
        rows = await s.execute(
            sql(
                "SELECT assignee_id, COUNT(*) cnt, "
                "AVG(EXTRACT(EPOCH FROM (completed_at - created_at))/3600) hrs "
                "FROM events WHERE status='done' AND completed_at>=:d "
                "GROUP BY assignee_id ORDER BY cnt DESC"
            ),
            {"d": week},
        )
    rows = rows.fetchall()
    if not rows:
        return

    msg = ["🏆 <b>Топ исполнителей недели</b>"]
    for i, (uid, cnt, hrs) in enumerate(rows, 1):
        place = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
        msg.append(f"{place} {html.escape(await tag(uid))} — {cnt} задач, ⏱ {(hrs or 0):.1f} ч")

    await BOT.send_message(CONF.telegram.main_chat, "\n".join(msg))


###############################################################################
# 13) Slash-команды
###############################################################################
@router.message(Command("ping"))
async def cmd_ping(m: Message):
    await ensure_chat(m.chat)
    await save_user(m.from_user)
    await m.answer("pong")


@router.message(Command("mytasks"))
async def cmd_mytasks(m: Message):
    await ensure_chat(m.chat)
    await save_user(m.from_user)
    await list_tasks(m, assignee=m.from_user.id)


@router.message(Command("alltasks"))
async def cmd_alltasks(m: Message):
    await ensure_chat(m.chat)
    await save_user(m.from_user)
    await list_tasks(m, assignee=None)


@router.message(Command("task"))
async def cmd_task(m: Message):
    await ensure_chat(m.chat)
    await save_user(m.from_user)
    parts = m.text.split(maxsplit=1)
    arg = parts[1].strip() if len(parts) > 1 else ""
    if not arg.isdigit():
        return await m.reply("Пример: /task 42")
    await show_task(m, int(arg))


@router.message(Command("myreminders"))
async def cmd_myreminders(m: Message):
    await ensure_chat(m.chat)
    await save_user(m.from_user)
    await list_reminders(m, assignee=m.from_user.id)


@router.message(Command("reminders"))
async def cmd_reminders(m: Message):
    await ensure_chat(m.chat)
    await save_user(m.from_user)
    await list_reminders(m, assignee=None)


@router.message(Command("search"))
async def cmd_search(m: Message):
    await ensure_chat(m.chat)
    await save_user(m.from_user)
    parts = m.text.split(maxsplit=1)
    query = parts[1].strip() if len(parts) > 1 else ""
    if not query:
        return await m.reply("Пример: /search отчёт")
    await list_tasks(m, assignee=m.from_user.id, search=query)


###############################################################################
# 14) intent / постановка задач
###############################################################################
async def exec_intent(m: Message, i: Intent) -> bool:
    if i.intent == "show_my":
        # если явно указал напоминания — покажем их
        if (i.type or "").lower() == "reminder":
            await list_reminders(m, assignee=m.from_user.id)
        else:
            await list_tasks(m, assignee=m.from_user.id)
    elif i.intent == "show_all":
        if (i.type or "").lower() == "reminder":
            await list_reminders(m, assignee=None)
        else:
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
        is_admin = m.from_user and m.from_user.id == BOT_ADMIN_ID
        await m.reply(build_help_text(is_admin=is_admin))
    elif i.intent == "show_reminders":
        await list_reminders(m, assignee=m.from_user.id)
    elif i.intent == "show_all_reminders":
        await list_reminders(m, assignee=None)
    else:
        return False
    return True


async def mark_status(tid: int, st: str, m: Message):
    async with db() as s:
        # Храним completed_at только при done
        if st == "done":
            await s.execute(
                sql(
                    "UPDATE events SET status=:s, completed_at=NOW() AT TIME ZONE 'UTC' "
                    "WHERE id=:id"
                ),
                {"s": st, "id": tid},
            )
        else:
            await s.execute(sql("UPDATE events SET status=:s WHERE id=:id"), {"s": st, "id": tid})
        await s.commit()
    await m.reply("✅ Выполнено!" if st == "done" else "🔁 Вернул в работу")


async def update_desc(tid: int, desc: str, m: Message):
    async with db() as s:
        await s.execute(sql("UPDATE events SET description=:d WHERE id=:id"), {"d": desc, "id": tid})
        await s.commit()
    await m.reply("📝 Описание обновлено")


# ---- уточнения при постановке задачи ---------------------------------------
# pending_state[(user_id, chat_id, thread_id)] = {'task': LLMTask, 'last_msg_time': float, 'asked': bool}
pending_state: Dict[CtxKey, dict] = {}


def parse_deadline(raw: str) -> Optional[str]:
    dt = dateparser.parse(
        raw,
        languages=["ru"],
        settings={
            "PREFER_DATES_FROM": "future",
            "TIMEZONE": "Europe/Moscow",
            "RETURN_AS_TIMEZONE_AWARE": True,
            "RELATIVE_BASE": now_msk(),
        },
    )
    if not dt:
        return None
    return dt.astimezone().isoformat(timespec="minutes")


async def get_active_usernames(chat_id: Optional[int] = None) -> list[str]:
    # users.last_chat_id в схеме нет → используем связку через users_chats
    async with db() as s:
        if chat_id:
            rows = await s.execute(
                sql(
                    "SELECT DISTINCT u.username "
                    "FROM users u "
                    "JOIN users_chats uc ON uc.user_id = u.id "
                    "WHERE uc.chat_id = :cid AND u.username IS NOT NULL AND u.username <> '' "
                    "ORDER BY u.username"
                ),
                {"cid": chat_id},
            )
        else:
            rows = await s.execute(
                sql(
                    "SELECT DISTINCT username FROM users "
                    "WHERE username IS NOT NULL AND username <> '' ORDER BY username"
                )
            )
    return [f"@{r[0]}" for r in rows.fetchall()]


async def register_task(m: Message, t: LLMTask):
    """
    Регистрирует задачу либо переводит её в режим уточнений.
    Поддерживает «размазанные» постановки через pending_state.
    """
    await ensure_chat(m.chat)
    await save_user(m.from_user)

    uid = m.from_user.id
    now_ts = time.time()
    k = key_for(m)

    PENDING_TTL_SEC = 600
    MIN_DESC_LEN = 8
    BAD_VERBS = {
        "напомнить",
        "напоминание",
        "сделать",
        "позвонить",
        "отправить",
        "сообщить",
        "спросить",
        "уточнить",
        "узнать",
        "обсудить",
    }

    # Очистка старого состояния
    entry = pending_state.get(k)
    if isinstance(entry, dict) and (now_ts - entry.get("last_msg_time", now_ts) > PENDING_TTL_SEC):
        pending_state.pop(k, None)
        entry = None

    prev_task = entry.get("task") if isinstance(entry, dict) else None

    # Слияние недостающих полей
    if prev_task:
        t.description = t.description or prev_task.description
        t.assignee_username = t.assignee_username or prev_task.assignee_username
        t.remind_at = t.remind_at or prev_task.remind_at

    # Проверка описания
    desc_raw = (t.description or "").strip()
    if not desc_raw or len(desc_raw) < MIN_DESC_LEN or desc_raw.lower() in BAD_VERBS:
        pending_state[k] = {"task": t, "last_msg_time": now_ts, "asked": True}
        return await m.answer("Нужна конкретика по задаче: что сделать? Пример: «Сверстать отчёт по проекту А»")

    warnings: list[str] = []

    # Дедлайн → ISO (по возможности)
    remind_at_raw = (t.remind_at or "").strip()
    if remind_at_raw:
        parsed = parse_deadline(remind_at_raw)
        if parsed:
            t.remind_at = parsed
        else:
            warnings.append(f"не распознал дедлайн «{remind_at_raw}»")
            t.remind_at = None
    else:
        t.remind_at = None

    # Исполнитель
    assignee_id = None
    assignee_raw = (t.assignee_username or "").strip()
    uname = assignee_raw.lower()
    ME_SYNONYMS = {"мне", "я", "сам", "сама", "себе", "myself", "self"}
    if not assignee_raw or uname in ME_SYNONYMS:
        assignee_id = uid
    else:
        lookup = uname[1:] if uname.startswith("@") else uname
        async with db() as s:
            row = await s.execute(sql("SELECT id FROM users WHERE LOWER(username)=:u"), {"u": lookup})
        row = row.first()
        if row:
            assignee_id = row[0]
        else:
            warnings.append(f"не нашёл пользователя «{assignee_raw}»")

    # Всё ок — публикуем событие
    pending_state.pop(k, None)

    context_meta = {
        "bot_id": BOT_USER_ID,
        "src_chat_id": m.chat.id,
        "src_thread_id": getattr(m, "message_thread_id", None),
        "src_message_id": m.message_id,
    }
    if assignee_raw:
        context_meta["assignee_username_raw"] = assignee_raw
    if remind_at_raw:
        context_meta["remind_at_raw"] = remind_at_raw
    if warnings:
        context_meta["warnings"] = warnings

    payload = {
        "type": t.type,
        "description": desc_raw,
        "assignee_id": assignee_id,
        "chat_id": m.chat.id,
        "created_by": uid,
        "remind_at": t.remind_at,  # ISO
        "status": "active",
        # Метаданные источника — для дедупликации и привязки к контексту
        "context": context_meta,
    }
    await safe_kafka_send(CONF.kafka.topics.tasks, payload)

    # Ответ
    desc = html.escape(desc_raw)
    reply_parts = [f"🆕 {desc}"]
    if assignee_id:
        reply_parts.append(html.escape(await tag(assignee_id)))
    elif assignee_raw:
        reply_parts.append(html.escape(assignee_raw))
    else:
        reply_parts.append("без исполнителя")

    if t.remind_at:
        dt_human = datetime.fromisoformat(t.remind_at).strftime("%d.%m %H:%M")
        reply_parts.append(f"до {dt_human}")
    else:
        reply_parts.append("без дедлайна")

    if warnings:
        escaped_warnings = "; ".join(html.escape(w) for w in warnings)
        reply_parts.append("⚠️ " + escaped_warnings)

    await m.answer(" ".join(reply_parts))


###############################################################################
# 15) главный handler
###############################################################################
# ВАЖНО: общий обработчик НЕ ДОЛЖЕН ловить slash-команды — иначе /help и /health «теряются».
# Поэтому ставим фильтр: текст НЕ начинается с "/".
@router.message(~F.text.startswith("/"), flags={"block": False})
async def incoming(m: Message):
    # игнор сервисных событий
    if not m.from_user:
        return

    await ensure_chat(m.chat)
    await save_user(m.from_user)
    await touch_user_chat(m.from_user.id, m.chat.id)

    remember_msg(m)

    # Логируем последние реплики (без текущей)
    ctx = last_messages_for(m)[:-1]
    log.info("[MEMORY] key=%s last messages: %s", key_for(m), ctx)

    # Не реагируем на «болтовню»
    if not m.text or is_chatter(m.text):
        return

    typing_task = asyncio.create_task(show_typing(m.chat.id))
    try:
        # 1) intent
        if (inp := await parse_intent(m.text or "", ctx)) and await exec_intent(m, inp):
            return

        # 2) прямой вопрос боту (Q&A) — в группах только по упоминанию
        if m.text and should_answer_qa(m, m.text):
            return await m.reply(await answer_llm(m.text, ctx))

        # 3) постановка задачи/напоминания
        if (t := await parse_task(m.text or "", ctx)):
            return await register_task(m, t)

        # 4) сырой лог в Kafka
        await safe_kafka_send(
            CONF.kafka.topics.raw,
            {
                "chat_id": m.chat.id,
                "from_id": m.from_user.id,
                "text": m.text,
                "ts": datetime.now(UTC).isoformat(),
                "thread_id": getattr(m, "message_thread_id", None),
            },
        )
    finally:
        typing_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await typing_task


###############################################################################
# 16) healthcheck
###############################################################################
@router.message(Command("health"))
async def cmd_health(m: Message):
    from time import perf_counter

    await ensure_chat(m.chat)
    await save_user(m.from_user)

    results: list[str] = []
    log.info("/health requested by %s", m.from_user.id)

    # DB
    t0 = perf_counter()
    try:
        _kafka_init()  # гарантируем, что продюсер есть
        async with ENGINE.connect() as c:
            await c.execute(sql("SELECT 1"))
        results.append(f"✅ <b>DB</b> <code>{int((perf_counter()-t0)*1000)}мс</code>")
    except Exception as e:
        results.append(f"❌ <b>DB</b> <code>{html.escape(str(e))}</code>")

    # Kafka
    t0 = perf_counter()
    try:
        _kafka_send(CONF.kafka.topics.raw, {"ts": datetime.now(UTC).isoformat(), "probe": True})
        results.append(f"✅ <b>Kafka</b> <code>{int((perf_counter()-t0)*1000)}мс</code>")
    except Exception as e:
        results.append(f"❌ <b>Kafka</b> <code>{html.escape(str(e))}</code>")

    # OpenAI
    t0 = perf_counter()
    try:
        # даём нейронке простой, но валидный промпт (пустой текст может дать 400)
        await llm([{"role": "user", "content": "ping"}], temp=0.4)
        results.append(f"✅ <b>AI</b> <code>{int((perf_counter()-t0)*1000)}мс</code>")
    except Exception as e:
        results.append(f"❌ <b>AI</b> <code>{html.escape(str(e))}</code>")

    # ERP
    erp_url = getattr(CONF, "erp_url", None)
    if erp_url:
        t0 = perf_counter()
        try:
            r = await HTTPX.get(erp_url, timeout=5)
            ms = int((perf_counter() - t0) * 1000)
            if r.status_code == 200:
                results.append(f"✅ <b>ERP</b> <code>{ms}мс</code>")
            else:
                results.append(f"❌ <b>ERP</b> <code>{r.status_code}</code>")
        except Exception as e:
            results.append(f"❌ <b>ERP</b> <code>{html.escape(str(e))}</code>")

    msg = (
        "<b>MOSCOS-бот: Healthcheck</b>\n"
        f"{' | '.join(results)}\n"
        f"v{BOT_VERSION} | <code>{socket.gethostname()}</code> | <code>{datetime.now().strftime('%H:%M:%S')}</code>"
    )
    await m.reply(msg)


###############################################################################
# 17) middleware + scheduler + lifecycle
###############################################################################
class DBSessionMiddleware:
    def __init__(self, session_maker):
        self.session_maker = session_maker

    async def __call__(self, handler, event, data):
        async with self.session_maker() as session:
            data["session"] = session
            return await handler(event, data)


async def ensure_schema_patches():
    """Мини-патчи схемы, чтобы не падать (лучше оформить миграцией Alembic)."""
    async with ENGINE.begin() as conn:
        # уже есть:
        await conn.execute(sql("ALTER TABLE events ADD COLUMN IF NOT EXISTS completed_at TIMESTAMPTZ"))
        await conn.execute(sql("CREATE INDEX IF NOT EXISTS idx_events_chat_type ON events(chat_id, type)"))

        # гарантируем структуру users/chats/users_chats
        await conn.execute(sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS username TEXT"))
        await conn.execute(sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS first_name TEXT"))
        await conn.execute(sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS last_name TEXT"))
        await conn.execute(sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS registered_at TIMESTAMPTZ DEFAULT now()"))

        await conn.execute(sql("ALTER TABLE chats ADD COLUMN IF NOT EXISTS profile TEXT DEFAULT ''"))

        await conn.execute(sql("""
            CREATE TABLE IF NOT EXISTS users_chats (
                user_id BIGINT REFERENCES users(id) ON DELETE CASCADE,
                chat_id BIGINT REFERENCES chats(id) ON DELETE CASCADE,
                last_active TIMESTAMPTZ,
                PRIMARY KEY (user_id, chat_id)
            )
        """))

SCHED = AsyncIOScheduler(timezone=now_msk().tzinfo)

HINTS = [
    "Держи задачи короткими и конкретными.",
    "Старайся всегда указывать исполнителя и дедлайн.",
    "Проверяй просрочки каждое утро.",
]

async def startup():
    global BOT_USERNAME, BOT_USER_ID
    log.info("→ Инициализация бота MOSCOS...")
    _kafka_init()
    SCHED.add_job(remind_job, "interval", minutes=30)
    SCHED.add_job(leaderboard_job, "cron", day_of_week="mon", hour=9)
    SCHED.add_job(
        lambda: BOT.send_message(
            CONF.telegram.main_chat, f"🌞 Доброе утро!\nСегодня {now_msk():%A, %d %B}."
        ),
        "cron",
        hour=9,
    )
    for h, m_ in [(9, 30), (13, 0), (15, 30)]:
        SCHED.add_job(
            lambda: BOT.send_message(CONF.telegram.main_chat, f"💡 {random.choice(HINTS)}"),
            "cron",
            hour=h,
            minute=m_,
        )
    await ensure_schema_patches()
    SCHED.start()
    me = await BOT.me()
    BOT_USERNAME = me.username
    BOT_USER_ID = me.id
    log.info("→ BOT user: @%s (%s)", me.username, me.id)
    log.info("→ Планировщик задач стартовал")


async def shutdown():
    log.info("→ Остановка MOSCOS-bot ...")
    SCHED.shutdown(wait=False)
    # Kafka flush
    if KAFKA:
        try:
            KAFKA.flush(3)
        except Exception:
            pass
    await HTTPX.aclose()
    await ENGINE.dispose()
    log.info("→ Все соединения закрыты")


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    # подключаем middleware после инициализации SessionMaker
    dp.message.middleware(DBSessionMiddleware(SessionMaker))
    dp.callback_query.middleware(DBSessionMiddleware(SessionMaker))
    dp.message.middleware(AccessMiddleware())
    dp.callback_query.middleware(AccessMiddleware())

    # основные роутеры
    dp.include_router(help_router)
    dp.include_router(admin_router)
    if admin_kb_router:
        dp.include_router(admin_kb_router)  # /addsolution …
    if auto_kb_router:
        dp.include_router(auto_kb_router)   # автоподсказки БЗ
    dp.include_router(router)               # основной (последним — чтобы не перехватывал команды)

    return dp


def main():
    dp = build_dispatcher()
    dp.startup.register(startup)
    dp.shutdown.register(shutdown)
    asyncio.run(dp.start_polling(BOT))


if __name__ == "__main__":  # pragma: no cover
    main()
