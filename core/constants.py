# core/constants.py
from __future__ import annotations

from typing import Final
import random
import pytz

# ────────────────────────────── РЕГИОН/ВРЕМЯ ──────────────────────────────
DEFAULT_REGION: Final[str] = "RU"
DEFAULT_LOCALE: Final[str] = "ru_RU"
RUSSIAN_LOCALES: Final[tuple[str, ...]] = ("ru", "ru-RU", "ru_RU")

# Часовой пояс по умолчанию (Москва) для всего проекта
DEFAULT_TIMEZONE = pytz.timezone("Europe/Moscow")

# Настройки для dateparser (если используешь)
DATEPARSER_SETTINGS: Final[dict] = {
    "PREFER_DATES_FROM": "future",
    "TIMEZONE": "Europe/Moscow",
    "RETURN_AS_TIMEZONE_AWARE": True,
    "LANGUAGES": ["ru", "en"],
}

# ────────────────────────────── БОТ/ПАМЯТЬ ────────────────────────────────
BOT_BRAND: Final[str] = "MOSCOS-секретарь"
BOT_ADMIN_ID: Final[int] = 1542724

# Сколько сообщений хранить в «глубокой памяти» ИИ
DEFAULT_MEMORY_LENGTH: Final[int] = 150

# Включённая поддержка топиков (Threads / message_thread_id)
THREADS_AWARE: Final[bool] = True

# ────────────────────────────── KAFKA ТОПИКИ ──────────────────────────────
DEFAULT_KAFKA_TOPIC_RAW: Final[str] = "moscos.raw"
DEFAULT_KAFKA_TOPIC_TASKS: Final[str] = "moscos.tasks"
DEFAULT_KAFKA_TOPIC_EVENTS: Final[str] = "moscos.events"
DEFAULT_KAFKA_TOPIC_NOTIFICATIONS: Final[str] = "moscos.notifications"
DEFAULT_KAFKA_TOPIC_DLQ: Final[str] = "moscos.dlq"

# ────────────────────────────── OPENAI (LLM) ──────────────────────────────
# Модель чата/понимания естественного языка
DEFAULT_OPENAI_MODEL: Final[str] = "gpt-4o-mini"
# Если понадобится эмбеддинги (например, для расширенной БЗ)
DEFAULT_OPENAI_EMBEDDING_MODEL: Final[str] = "text-embedding-3-small"

# ────────────────────────────── ПАГИНАЦИЯ/ЛИМИТЫ ──────────────────────────
TASKS_PAGE_SIZE: Final[int] = 5
REMINDERS_PAGE_SIZE: Final[int] = 10
KB_SUGGESTION_LIMIT: Final[int] = 3         # сколько решений предлагать из БЗ
KB_MAX_INLINE_LEN: Final[int] = 400         # усечение текста решения при авто-подсказке

# ────────────────────────────── ПОДСКАЗКИ/ИНТЕНТЫ ─────────────────────────
INTS: Final[list[str]] = [
    "Пиши обычным языком: «Кирилл, отчёт до пятницы» — я сам создам задачу.",
    "Указывай дедлайн сразу: «до 18:00», «завтра утром», «в пятницу».",
    "Команда /mytasks покажет твои активные задачи и ближайшие дедлайны.",
    "«Покажи все» — выведу задачи команды в текущем чате.",
    "«Измени задачу 5: …» — обновлю описание задачи №5.",
    "«Выполнил задачу 8» — отмечу её как сделанную.",
    "Используй напоминания: «Напомни завтра в 10:00 позвонить подрядчику».",
    "Команда /myreminders — список твоих активных напоминаний.",
    "Работаю в топиках: учитываю message_thread_id при создании и поиске задач.",
    "База знаний МОСКОС: /kb «поиск» — покажу типовые решения.",
    "Админ может пополнить БЗ: /addsolution вопрос --- решение --- тег1,тег2.",
    "Ищу задачи по тексту: /search <фраза> — полнотекстовый поиск.",
    "Назначение исполнителя: «@ivan сделай чертёж до завтра» — привяжу задачу к @ivan.",
    "Команда /task <id> — подробности и быстрые действия по задаче.",
    "Команды /done <id> и /undone <id> — завершить/вернуть в работу.",
]

# ────────────────────────────── HELP TEXT ─────────────────────────────────
def build_help_text(is_admin: bool = False) -> str:
    tip = random.choice(INTS)
    base = (
        f"🤖 <b>{BOT_BRAND}</b>\n\n"
        "Я превращаю переписку в задачи, напоминания и знания. "
        "Понимаю естественный язык, слежу за дедлайнами и подсказываю типовые решения.\n\n"
        "🔹 <b>/ping</b> — Проверка связи\n"
        "🔹 <b>/health</b> — Проверка сервисов\n"
        "🔹 <b>/help</b> — Краткая справка и подсказки\n\n"
        "📂 <b>Задачи</b>\n"
        "• <b>/mytasks</b> — Ваши задачи и ближайшие дедлайны\n"
        "• <b>/alltasks</b> — Все задачи текущего чата/топика\n"
        "• <b>/task 42</b> — Подробно о задаче №42\n"
        "• <b>/done 42</b> / <b>/undone 42</b> — Завершить / вернуть в работу\n"
        "• <b>/search текст</b> — Поиск задач по тексту\n\n"
        "⏰ <b>Напоминания</b>\n"
        "• <b>/myreminders</b> — Ваши активные напоминания\n"
        "• Или напишите: <i>«Напомни завтра в 10:00 позвонить подрядчику»</i>\n\n"
        "🧠 <b>База знаний МОСКОС</b>\n"
        "• <b>/kb</b> <i>текст</i> — Найти типовые решения\n"
        "• Автоподсказки: при знакомых ситуациях предложу готовое решение\n\n"
        "💬 <b>Примеры фраз</b>\n"
        "— «Покажи все задачи»\n"
        "— «Мои задачи»\n"
        "— «Выполнил задачу 5»\n"
        "— «Измени задачу 8: отправить сегодня»\n"
        "— «Ищи отчёты по проекту»\n"
    )
    admin = (
        "\n"
        "🛡️ <b>Администратору</b>\n"
        "• <b>/adduser &lt;tg_id&gt;</b> — Разрешить доступ пользователю\n"
        "• <b>/addsolution</b> <i>вопрос --- решение --- теги</i> — Пополнить базу знаний\n"
        "• Доступы и ограничения проверяются через middleware и БД\n"
    )
    footer = (
        "\n"
        f"⚡️ Подсказка дня: {tip}\n"
        "⚙️ Технологии: Aiogram 3, PostgreSQL 16, SQLAlchemy 2, Kafka, APScheduler, OpenAI.\n"
        "📌 Учитываю контекст чата и топика (Threads) при создании и поиске задач.\n"
        "Чтобы ничего не потерялось 🚀"
    )
    return base + (admin if is_admin else "") + footer


# Совместимость с кодом, который ожидает строковые HELP-константы
HELP_TEXT: Final[str] = build_help_text(is_admin=False)
HELP_TEXT_ADMIN: Final[str] = build_help_text(is_admin=True)

# ────────────────────────────── УТИЛИТЫ ВРЕМЕНИ ───────────────────────────
def now_msk():
    """Текущее время в МСК (aware)."""
    from datetime import datetime
    return datetime.now(DEFAULT_TIMEZONE)
