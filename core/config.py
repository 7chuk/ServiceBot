# core/config.py
from __future__ import annotations

import os
import logging
from functools import lru_cache
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator

from core.constants import (
    DEFAULT_KAFKA_TOPIC_RAW,
    DEFAULT_KAFKA_TOPIC_TASKS,
    DEFAULT_KAFKA_TOPIC_NOTIFICATIONS,
    DEFAULT_KAFKA_TOPIC_DLQ,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_MEMORY_LENGTH,
)

# ─────────────────── setup ─────────────────── #

load_dotenv()
log = logging.getLogger("config")

class ConfigError(RuntimeError):
    """Raised when a required environment variable is missing."""

_WARNED_EVENTS_ALIAS = False  # чтобы не спамить варнингом

def _env(name: str) -> str:
    try:
        return os.environ[name]
    except KeyError as e:
        log.error("Configuration error: missing environment variable '%s'", name)
        raise ConfigError(f"Environment variable '{name}' is required") from e

# ─────────────────── модели ─────────────────── #

class KafkaTopics(BaseModel):
    raw: str = DEFAULT_KAFKA_TOPIC_RAW
    tasks: str = DEFAULT_KAFKA_TOPIC_TASKS
    notifications: str = DEFAULT_KAFKA_TOPIC_NOTIFICATIONS  # бот-уведомления
    dlq: str = DEFAULT_KAFKA_TOPIC_DLQ                      # невалидные сообщения

    # alias для старого кода: topics.events → topics.notifications
    @property
    def events(self) -> str:  # deprecated
        global _WARNED_EVENTS_ALIAS
        if not _WARNED_EVENTS_ALIAS:
            log.warning("KAFKA_TOPICS_EVENTS is deprecated, use KAFKA_TOPICS_NOTIFICATIONS.")
            _WARNED_EVENTS_ALIAS = True
        return self.notifications

class KafkaConfig(BaseModel):
    brokers: List[str]
    topics: KafkaTopics

    @field_validator("brokers", mode="before")
    @classmethod
    def split_brokers(cls, v):
        if isinstance(v, str):
            return [b.strip() for b in v.split(",") if b.strip()]
        return v

class TelegramConfig(BaseModel):
    token: str
    main_chat: int = 0

class OpenAIConfig(BaseModel):
    key: str
    model: str = DEFAULT_OPENAI_MODEL

class DatabaseConfig(BaseModel):
    user: str
    password: str
    db: str
    host: str = "postgres"
    port: int = 5432

    @property
    def sync_url(self) -> str:
        return f"postgresql+psycopg2://{self.user}:{self.password}@{self.host}:{self.port}/{self.db}"

    @property
    def async_url(self) -> str:
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.db}"

class AppConfig(BaseModel):
    kafka: KafkaConfig
    db: DatabaseConfig
    telegram: TelegramConfig
    openai: OpenAIConfig
    memory_length: int = Field(default=DEFAULT_MEMORY_LENGTH, ge=1)

# ─────────────────── сборка конфига ─────────────────── #

@lru_cache
def cfg() -> AppConfig:
    # Backward-compat: KAFKA_TOPICS_EVENTS → notifications
    legacy_events = os.getenv("KAFKA_TOPICS_EVENTS")
    if legacy_events and not os.getenv("KAFKA_TOPICS_NOTIFICATIONS"):
        log.warning("KAFKA_TOPICS_EVENTS is deprecated, use KAFKA_TOPICS_NOTIFICATIONS.")

    return AppConfig(
        kafka=KafkaConfig(
            brokers=_env("KAFKA_BROKERS"),
            topics=KafkaTopics(
                raw=os.getenv("KAFKA_TOPICS_RAW", DEFAULT_KAFKA_TOPIC_RAW),
                tasks=os.getenv("KAFKA_TOPICS_TASKS", DEFAULT_KAFKA_TOPIC_TASKS),
                notifications=os.getenv(
                    "KAFKA_TOPICS_NOTIFICATIONS",
                    legacy_events or DEFAULT_KAFKA_TOPIC_NOTIFICATIONS,
                ),
                dlq=os.getenv("KAFKA_TOPICS_DLQ", DEFAULT_KAFKA_TOPIC_DLQ),
            ),
        ),
        db=DatabaseConfig(
            user=_env("POSTGRES_USER"),
            password=_env("POSTGRES_PASSWORD"),
            db=_env("POSTGRES_DB"),
            host=os.getenv("POSTGRES_HOST", "postgres"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
        ),
        telegram=TelegramConfig(
            token=_env("TELEGRAM_TOKEN"),
            main_chat=int(os.getenv("TELEGRAM_MAIN_CHAT_ID", "0") or 0),
        ),
        openai=OpenAIConfig(
            key=_env("OPENAI_API_KEY"),
            model=os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL),
        ),
        memory_length=int(os.getenv("BOT_MEMORY_LENGTH", str(DEFAULT_MEMORY_LENGTH))),
    )
