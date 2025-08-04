import os
import logging
from functools import lru_cache
from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator

from core.constants import (
    DEFAULT_KAFKA_TOPIC_RAW,
    DEFAULT_KAFKA_TOPIC_TASKS,
    DEFAULT_KAFKA_TOPIC_EVENTS,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_MEMORY_LENGTH,   # <--- теперь константа памяти здесь!
)

# Загрузка переменных окружения из файла .env
load_dotenv()

log = logging.getLogger("config")

# Пользовательское исключение для ошибок конфигурации
class ConfigError(RuntimeError):
    """Raised when a required environment variable is missing."""

# --- Модели конфигурации ---

class KafkaTopics(BaseModel):
    raw: str = DEFAULT_KAFKA_TOPIC_RAW
    tasks: str = DEFAULT_KAFKA_TOPIC_TASKS
    events: str = DEFAULT_KAFKA_TOPIC_EVENTS

class KafkaConfig(BaseModel):
    brokers: list[str]
    topics: KafkaTopics

    @field_validator('brokers', mode='before')
    @classmethod
    def split_brokers(cls, v):
        return v.split(",") if isinstance(v, str) else v

class TelegramConfig(BaseModel):
    token: str
    main_chat: int = Field(0)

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
    memory_length: int = Field(default=DEFAULT_MEMORY_LENGTH)

@lru_cache
def cfg() -> AppConfig:
    try:
        return AppConfig(
            kafka=KafkaConfig(
                brokers=os.environ["KAFKA_BROKERS"],
                topics=KafkaTopics(
                    raw=os.getenv("KAFKA_TOPICS_RAW", DEFAULT_KAFKA_TOPIC_RAW),
                    tasks=os.getenv("KAFKA_TOPICS_TASKS", DEFAULT_KAFKA_TOPIC_TASKS),
                    events=os.getenv("KAFKA_TOPICS_EVENTS", DEFAULT_KAFKA_TOPIC_EVENTS),
                ),
            ),
            db=DatabaseConfig(
                user=os.environ["POSTGRES_USER"],
                password=os.environ["POSTGRES_PASSWORD"],
                db=os.environ["POSTGRES_DB"],
                host=os.getenv("POSTGRES_HOST", "postgres"),
                port=int(os.getenv("POSTGRES_PORT", 5432)),
            ),
            telegram=TelegramConfig(
                token=os.environ["TELEGRAM_TOKEN"],
                main_chat=int(os.getenv("TELEGRAM_MAIN_CHAT_ID", 0)),
            ),
            openai=OpenAIConfig(
                key=os.environ["OPENAI_API_KEY"],
                model=os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL),
            ),
            memory_length=int(os.getenv("BOT_MEMORY_LENGTH", DEFAULT_MEMORY_LENGTH)),  # <-- теперь настраивается тут
        )
    except KeyError as e:
        missing_var = e.args[0]
        log.error(f"Configuration error: missing environment variable '{missing_var}'")
        raise ConfigError(f"Environment variable '{missing_var}' is required") from e
