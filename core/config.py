import os
from functools import lru_cache


class ConfigError(RuntimeError):
    """Raised when a required environment variable is missing."""


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ConfigError(f"Environment variable {name} is required")
    return value


@lru_cache
def cfg():
    return {
        "kafka": {
            "brokers": _require("KAFKA_BROKERS"),
            "topics": {
                "raw":    os.getenv("KAFKA_TOPICS_RAW"),
                "tasks":  os.getenv("KAFKA_TOPICS_TASKS"),
                "events": os.getenv("KAFKA_TOPICS_EVENTS"),
            },
        },
        "db_url": (
            f"postgresql+psycopg2://{_require('POSTGRES_USER')}:"
            f"{_require('POSTGRES_PASSWORD')}@postgres:5432/{_require('POSTGRES_DB')}"
        ),
        "telegram": {
            "token":     _require("TELEGRAM_TOKEN"),
            "main_chat": int(os.getenv("TELEGRAM_MAIN_CHAT_ID", "0")),
        },
        "openai": {
            "key":   _require("OPENAI_API_KEY"),
            "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        },
    }
