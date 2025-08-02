# core/topics.py

from enum import Enum

class KafkaTopic(str, Enum):
    TASK_CREATED      = 'task_created'
    TASK_UPDATED      = 'task_updated'
    TASK_COMPLETED    = 'task_completed'
    TASK_REMINDER     = 'task_reminder'
    TASK_ANALYTICS    = 'task_analytics'
    BOT_COMMAND       = 'bot_command'
    BOT_NOTIFICATION  = 'bot_notification'
    # Добавляй свои топики по мере роста проекта
