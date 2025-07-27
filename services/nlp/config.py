import os
from functools import lru_cache

@lru_cache
def cfg():
    return {
        "kafka": {
            "brokers": os.getenv("KAFKA_BROKERS"),
            "topics": {
                "raw": os.getenv("KAFKA_TOPICS_RAW"),
                "tasks": os.getenv("KAFKA_TOPICS_TASKS"),
                "events": os.getenv("KAFKA_TOPICS_EVENTS"),
                "schema": os.getenv("KAFKA_TOPICS_SCHEMA")
            },
        },
        "db_url": (
            f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:"
            f"{os.getenv('POSTGRES_PASSWORD')}@postgres:5432/{os.getenv('POSTGRES_DB')}"
        ),
        "telegram": {
            "token": os.getenv("TELEGRAM_TOKEN"),
            "main_chat": int(os.getenv("TELEGRAM_MAIN_CHAT_ID", "0")),
        },
        "openai": {
            "key": os.getenv("OPENAI_API_KEY"),
            "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        },
    }
