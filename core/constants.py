# core/constants.py
from __future__ import annotations
from typing import Final
import os
import pytz
import random

# --- Локаль/часовой пояс по умолчанию ---
DEFAULT_REGION: Final[str] = "RU"
DEFAULT_LOCALE: Final[str] = "ru_RU"
RUSSIAN_LOCALES: Final[tuple[str, ...]] = ("ru", "ru-RU", "ru_RU")

DEFAULT_TZ_NAME: Final[str] = os.getenv("DEFAULT_TIMEZONE", "Europe/Moscow")
DEFAULT_TIMEZONE = pytz.timezone(DEFAULT_TZ_NAME)

DATEPARSER_SETTINGS: Final[dict] = {
    "PREFER_DATES_FROM": "future",
    "TIMEZONE": DEFAULT_TZ_NAME,
    "RETURN_AS_TIMEZONE_AWARE": True,
    "LANGUAGES": ["ru", "en"],
}

# --- Бренд/границы по умолчанию ---
BOT_BRAND: Final[str] = "MOSCOS-секретарь"
BOT_ADMIN_ID: Final[int] = int(os.getenv("BOT_ADMIN_ID", "1542724"))
DEFAULT_MEMORY_LENGTH: Final[int] = 1000
THREADS_AWARE: Final[bool] = True

# --- Kafka топики по умолчанию (фолбэк, реальные берём из app.yaml) ---
DEFAULT_KAFKA_TOPIC_RAW: Final[str] = "raw.telegram_messages"
DEFAULT_KAFKA_TOPIC_NLP_CLASSIFIED: Final[str] = "nlp.classified"
DEFAULT_KAFKA_TOPIC_TASKS_EVENTS: Final[str] = "tasks.events"
DEFAULT_KAFKA_TOPIC_NOTIFICATIONS: Final[str] = "notifications.outbound"
DEFAULT_KAFKA_TOPIC_DLQ: Final[str] = "dlq"

# --- OpenAI модели по умолчанию (тоже фолбэк) ---
DEFAULT_OPENAI_MODEL: Final[str] = "gpt-4o-mini"
DEFAULT_OPENAI_EMBEDDING_MODEL: Final[str] = "text-embedding-3-small"

# --- Пределы/размеры страниц ---
TASKS_PAGE_SIZE: Final[int] = 10
REMINDERS_PAGE_SIZE: Final[int] = 10
KB_SUGGESTION_LIMIT: Final[int] = 3
KB_MAX_INLINE_LEN: Final[int] = 400

# --- Регэкспы проектов (фолбэк), реальные берём из app.yaml ---
PROJECT_PATTERNS: Final[tuple[str, ...]] = (
    r"(?<![#\w])([A-ZА-Я]\d{3})(?![\w])",
    r"(?<![#\w])(\d{4,5})(?![\w])",
)

# --- Лёгкие подсказки для справки ---
INTS: Final[list[str]] = [
    "Пиши коротко: «A306 оформить КГС до пт».",
    "Сводки и план-факт — прямо в теме проекта, без роуминга по чатам.",
    "Команда /project A306 покажет задачи/согласования/логистику.",
    "Команда /summary A306 — обзор за неделю.",
    "Команда /who A306 — участники и активность.",
]

def build_help_text(is_admin: bool = False) -> str:
    tip = random.choice(INTS)
    base = (
        f"🤖 <b>{BOT_BRAND}</b> v1.7.0\n\n"
        "Работаю в одной форум-супергруппе: кладу сводки в нужные темы.\n"
        "Распознаю номера проектов (A306 / 1560 / 1952), тяну факты, файлы, фото, допуски.\n\n"
        "🔹 <b>/ping</b> — связь\n"
        "🔹 <b>/health</b> — здоровье сервисов\n"
        "🔹 <b>/help</b> — справка\n\n"
        "📂 <b>Проекты</b>\n"
        "• <b>/project A306</b> — сводка: задачи, согласования, логистика\n"
        "• <b>/summary A306</b> — обзор за неделю\n"
        "• <b>/who A306</b> — активные участники\n\n"
        "📌 Подсказки\n"
        "— Указывай дедлайн: «до 18:00», «завтра утром», «13–22.10».\n"
        "— В теме проекта бот дополнит контекстом и файлами.\n"
    )
    admin = (
        "\n"
        "🛡️ <b>Админ</b>\n"
        "• <b>/topic_map</b> — карта тем (категория → thread)\n"
        "• <b>/topic_link</b> категория thread_id\n"
        "• <b>/topic_rescan</b> — принять текущую тему\n"
        "• <b>/adduser</b> / <b>/listusers</b> — пользователи\n"
        "• <b>/addchat</b> / <b>/listchats</b> — входные чаты\n"
        "• <b>/algo</b> — алгоритм бота\n"
    )
    footer = (
        "\n"
        f"⚡️ Подсказка дня: {tip}\n"
        "⚙️ Технологии: Aiogram, PostgreSQL 16, Kafka, APScheduler, OpenAI.\n"
    )
    return base + (admin if is_admin else "") + footer

HELP_TEXT = build_help_text(is_admin=False)
HELP_TEXT_ADMIN = build_help_text(is_admin=True)

def now_msk():
    from datetime import datetime
    return datetime.now(DEFAULT_TIMEZONE)
