# core/topics.py
from __future__ import annotations
from enum import Enum

class Topic(str, Enum):
    """Физические Kafka-топики."""
    RAW = "raw"                    # bot → nlp (сырой текст/команды)
    TASKS = "tasks"                # доменные события по задачам
    NOTIFICATIONS = "notifications"  # что бот должен отправить в Telegram
    DLQ = "dlq"                    # невалидные/ошибочные сообщения
    # EVENTS = "events"              # опционально, если нужна общая шина

class EventType(str, Enum):
    """Типы событий внутри payload (value['type'])."""
    TASK_CREATED = "task_created"
    TASK_UPDATED = "task_updated"
    TASK_COMPLETED = "task_completed"
    TASK_REMINDER_SET = "task_reminder_set"
    TASK_REMINDER_DUE = "task_reminder_due"
    TASK_ANALYTICS = "task_analytics"
    BOT_COMMAND = "bot_command"
    BOT_NOTIFICATION = "bot_notification"
