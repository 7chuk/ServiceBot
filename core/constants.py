# core/constants.py

import pytz

# Региональные настройки
DEFAULT_REGION = "RU"

# Количество сообщений для глубинной памяти ИИ
DEFAULT_MEMORY_LENGTH = 100

BOT_ADMIN_ID = 1542724

# Часовой пояс по умолчанию для всего проекта (Москва)
DEFAULT_TIMEZONE = pytz.timezone("Europe/Moscow")

# Kafka топики по умолчанию
DEFAULT_KAFKA_TOPIC_RAW = "moscos.raw"
DEFAULT_KAFKA_TOPIC_TASKS = "moscos.tasks"
DEFAULT_KAFKA_TOPIC_EVENTS = "moscos.events"

# OpenAI
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"

TASKS_PAGE_SIZE = 5
