# core/config.py
from __future__ import annotations

import os
import logging
from functools import lru_cache
from typing import List, Optional, Any

from pydantic import BaseModel, Field, field_validator, ConfigDict
from dotenv import load_dotenv
import yaml

load_dotenv()
log = logging.getLogger("config")


class ConfigError(RuntimeError): ...


def _env(name: str, default: Optional[str] = None) -> str:
    v = os.getenv(name, default)
    if v is None:
        log.error("Missing required environment variable '%s'", name)
        raise ConfigError(f"Environment variable '{name}' is required")
    return v


def _read_yaml(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        log.warning("Config YAML not found at %s — relying on ENV/defaults", path)
        return {}
    except Exception as e:
        log.error("Failed to read YAML at %s: %s", path, e)
        raise


class KafkaTopics(BaseModel):
    raw: str
    nlp_classified: str
    tasks_events: str
    notifications: str
    dlq: str


class KafkaConfig(BaseModel):
    brokers: List[str] | str
    client_id: str
    group_suffix: str
    topics: KafkaTopics

    @field_validator("brokers", mode="before")
    @classmethod
    def split_brokers(cls, v):
        if isinstance(v, str):
            return [b.strip() for b in v.split(",") if b.strip()]
        return v


class TelegramConfig(BaseModel):
    model_config = ConfigDict(extra="allow")
    token: str
    hub_chat_id: int
    inbound_chats: List[int] = Field(default_factory=list)
    allow_topic_autocreate: bool = False


class OpenAIConfig(BaseModel):
    key: str
    model: str
    embedding_model: Optional[str] = None


class DatabaseConfig(BaseModel):
    dsn: Optional[str] = None
    user: str = ""
    password: str = ""
    db: str = ""
    host: str = "postgres"
    port: int = 5432

    @property
    def sync_url(self) -> str:
        if self.dsn:
            return self.dsn.replace("postgres://", "postgresql+psycopg2://")
        return f"postgresql+psycopg2://{self.user}:{self.password}@{self.host}:{self.port}/{self.db}"

    @property
    def async_url(self) -> str:
        if self.dsn:
            return self.dsn.replace("postgres://", "postgresql+asyncpg://")
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.db}"


class PatternsConfig(BaseModel):
    letter3: str
    numeric: str
    mufta: str | None = None
    docs: str | None = None


class CRMConfig(BaseModel):
    enabled: bool = False
    system: Optional[str] = None
    dsn: Optional[str] = None
    base_url: Optional[str] = None


class FeaturesConfig(BaseModel):
    memory_length: int = Field(ge=1, default=150)
    coach_mode: bool = True
    auto_assign: bool = True
    ocr_enabled: bool = True


class TimeConfig(BaseModel):
    default_timezone: str = "Europe/Moscow"


class AppConfig(BaseModel):
    version: str = "v1.7.0"
    kafka: KafkaConfig
    db: DatabaseConfig
    telegram: TelegramConfig
    openai: OpenAIConfig
    patterns: PatternsConfig
    crm: CRMConfig = Field(default_factory=CRMConfig)
    features: FeaturesConfig = Field(default_factory=FeaturesConfig)
    time: TimeConfig = Field(default_factory=TimeConfig)
    erp_url: Optional[str] = None


@lru_cache
def cfg() -> AppConfig:
    cfg_path = os.getenv("APP_CONFIG_PATH", "/app/config/app.yaml")
    data: dict[str, Any] = _read_yaml(cfg_path)

    if "database" in data and "db" not in data:
        data["db"] = data.pop("database")

    for key, default in (
        ("kafka", {}),
        ("kafka.topics", {}),
        ("telegram", {}),
        ("openai", {}),
        ("db", {}),
        ("patterns", {}),
        ("features", {}),
        ("time", {}),
    ):
        d = data
        parts = key.split(".")
        for p in parts[:-1]:
            d = d.setdefault(p, {})
        d.setdefault(parts[-1], default)

    tg_token_env = (data.get("telegram") or {}).get("token_env") or "TELEGRAM_TOKEN"
    tg_token = _env(tg_token_env)
    oa_key_env = (data.get("openai") or {}).get("key_env") or "OPENAI_API_KEY"
    oa_key = _env(oa_key_env)

    data["kafka"]["brokers"] = os.getenv("KAFKA_BROKERS", data["kafka"].get("brokers"))
    t = data["kafka"]["topics"]
    t["raw"]            = os.getenv("KAFKA_TOPIC_RAW",            t.get("raw"))
    t["nlp_classified"] = os.getenv("KAFKA_TOPIC_NLP_CLASSIFIED", t.get("nlp_classified"))
    t["tasks_events"]   = os.getenv("KAFKA_TOPIC_TASKS",          t.get("tasks_events"))
    t["notifications"]  = os.getenv("KAFKA_TOPIC_NOTIFICATIONS",  t.get("notifications"))
    t["dlq"]            = os.getenv("KAFKA_TOPIC_DLQ",            t.get("dlq"))

    data["db"]["dsn"]      = os.getenv("POSTGRES_DSN",      data["db"].get("dsn"))
    data["db"]["user"]     = os.getenv("POSTGRES_USER",     data["db"].get("user", ""))
    data["db"]["password"] = os.getenv("POSTGRES_PASSWORD", data["db"].get("password", ""))
    data["db"]["db"]       = os.getenv("POSTGRES_DB",       data["db"].get("db", ""))
    data["db"]["host"]     = os.getenv("POSTGRES_HOST",     data["db"].get("host", "postgres"))
    data["db"]["port"]     = int(os.getenv("POSTGRES_PORT", str(data["db"].get("port", 5432))))

    data["telegram"]["token"] = tg_token
    data["openai"]["key"] = oa_key

    tz_env = os.getenv("DEFAULT_TIMEZONE")
    if tz_env:
        data.setdefault("time", {})
        data["time"]["default_timezone"] = tz_env

    app_section = data.get("app") or {}
    data["version"] = app_section.get("version", data.get("version", "v1.7.0"))
    data["erp_url"] = (data.get("erp") or {}).get("url")

    return AppConfig.model_validate(data)
