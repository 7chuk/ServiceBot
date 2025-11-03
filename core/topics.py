# core/topics.py
from __future__ import annotations
from enum import Enum

class Topic(str, Enum):
    RAW = "raw"
    TASKS = "tasks"
    NOTIFICATIONS = "notifications"
    DLQ = "dlq"

class EventType(str, Enum):
    TASK_CREATED = "task_created"
    TASK_UPDATED = "task_updated"
    TASK_COMPLETED = "task_completed"
    TASK_REMINDER_SET = "task_reminder_set"
    TASK_REMINDER_DUE = "task_reminder_due"
    TASK_ANALYTICS = "task_analytics"
    BOT_COMMAND = "bot_command"
    BOT_NOTIFICATION = "bot_notification"
