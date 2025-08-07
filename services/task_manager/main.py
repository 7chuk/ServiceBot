"""
services/task_manager/main.py

Фоновая служба обработки событий-поручений MOSCOS.

Ключевые фичи:
- Универсальный логгер через core.logger.setup_logger
- Pydantic 2.x для валидации входящих событий
- Ретраи при сбоях БД, DLQ для некорректных сообщений
- Гибкий парсинг дат (ISO, DD.MM.YYYY HH:MM, 'Z' → +00:00)
- Автоматическое создание Kafka-топика(ов)
- CamelCase-нейминг
- Батч-коммиты + graceful shutdown без потери оффсетов

© MOSCOS, 2025
"""

from __future__ import annotations

import json
import os
import re
import signal
import time
from contextlib import contextmanager
from datetime import datetime
from typing import Generator, Optional

from confluent_kafka import Consumer, KafkaError, KafkaException, Producer
from confluent_kafka.admin import AdminClient, NewTopic
from pydantic import BaseModel, Field, ValidationError, field_validator
from sqlalchemy import JSON, TIMESTAMP, create_engine, func
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import (
    Mapped,
    Session as SASession,
    declarative_base,
    mapped_column,
    sessionmaker,
)

from core.config import cfg
from core.logger import setup_logger

# Публичные объекты модуля (для внешнего импорта и тестов)
__all__ = ["EventIn", "Event", "save_event", "main"]

# ─────────────────────────────────────────────────────────────────────────────
# Константы / конфигурация
# ─────────────────────────────────────────────────────────────────────────────
appCfg = cfg()
# отдельный файл лога не обязателен — если хочешь, укажи "task_manager.log"
log = setup_logger(__name__)

KAFKA_BROKERS: str = ",".join(appCfg.kafka.brokers)
TASKS_TOPIC: str = appCfg.kafka.topics.tasks

notif_topic = appCfg.kafka.topics.notifications
dlq_topic = f"{notif_topic}.dlq" if os.getenv("ENABLE_DLQ", "1") == "1" else None

BATCH_SIZE: int = int(os.getenv("TASK_MANAGER_BATCH", 100))
COMMIT_INTERVAL_S: float = float(os.getenv("TASK_MANAGER_COMMIT_INTERVAL", 5))
GROUP_ID: str = os.getenv("KAFKA_GROUP_ID", "task_manager")
AUTO_OFFSET_RESET: str = os.getenv("KAFKA_AUTO_OFFSET_RESET", "earliest")
TOPIC_PARTITIONS: int = int(os.getenv("KAFKA_TOPIC_PARTITIONS", 3))
TOPIC_REPLICATION: int = int(os.getenv("KAFKA_TOPIC_REPLICATION", 1))

# ─────────────────────────────────────────────────────────────────────────────
# Автоматическое создание топика(ов), если нет
# ─────────────────────────────────────────────────────────────────────────────
def ensureTopicExists(topic: str, num_partitions: int = TOPIC_PARTITIONS, replication: int = TOPIC_REPLICATION) -> None:
    """Идемпотентно создаёт Kafka-топик, если он отсутствует."""
    admin = AdminClient({"bootstrap.servers": KAFKA_BROKERS})
    md = admin.list_topics(timeout=5)
    if topic in md.topics:
        return
    log.warning("Kafka-топик «%s» не найден – создаём…", topic)
    fs = admin.create_topics([NewTopic(topic, num_partitions, replication)])
    try:
        fs[topic].result()  # блокируемся до результата
        log.info("Kafka-топик «%s» создан.", topic)
    except KafkaException as exc:
        # На некоторых кластерах вернётся ошибка, хотя топик уже появился/существует
        try:
            code = exc.args[0].code()
        except Exception:
            code = None
        if code == KafkaError.TOPIC_ALREADY_EXISTS:
            return
        log.error("Не удалось создать топик «%s»: %s", topic, exc)

# ─────────────────────────────────────────────────────────────────────────────
# SQLAlchemy — модель + подключение
# ─────────────────────────────────────────────────────────────────────────────
Base = declarative_base()

class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(nullable=False)
    created_by: Mapped[int] = mapped_column(nullable=False)
    assignee_id: Mapped[Optional[int]]
    chat_id: Mapped[int] = mapped_column(nullable=False, index=True)
    description: Mapped[str] = mapped_column(nullable=False)
    context: Mapped[Optional[dict]] = mapped_column(JSON)
    event_time: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True))
    remind_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True))
    status: Mapped[str] = mapped_column(nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now(), nullable=False, index=True
    )

engine = create_engine(appCfg.db.sync_url, future=True, pool_pre_ping=True)
SessionMaker = sessionmaker(engine, expire_on_commit=False)
Base.metadata.create_all(engine, checkfirst=True)

# ─────────────────────────────────────────────────────────────────────────────
# Pydantic-схема
# ─────────────────────────────────────────────────────────────────────────────
class EventIn(BaseModel):
    type: str = Field(default="note")
    description: str
    chat_id: int
    created_by: int
    assignee_id: Optional[int] = None
    context: Optional[dict] = None
    event_time: Optional[datetime] = None
    remind_at: Optional[datetime] = None
    status: str = Field(default="active")

    @field_validator("event_time", "remind_at", mode="before")
    @classmethod
    def parseDatetime(cls, value):
        """Поддерживаем ISO-8601, '...Z', и русские форматы 'DD.MM.YYYY HH:MM' / 'DD.MM.YYYY'."""
        if not value:
            return None
        if isinstance(value, datetime):
            return value

        v = str(value).strip()
        # Приводим 'Z' к ISO-зоне
        if v.endswith("Z"):
            v = v[:-1]
            if not re.search(r"[+-]\d{2}:\d{2}$", v):
                v = v + "+00:00"
        # Удаляем дублирующиеся +00:00
        v = re.sub(r"(\+00:00){2,}$", "+00:00", v)

        try:
            return datetime.fromisoformat(v)
        except ValueError:
            pass

        for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y"):
            try:
                return datetime.strptime(v, fmt)
            except ValueError:
                continue
        raise ValueError(f"Unsupported datetime format: {value}")

# ─────────────────────────────────────────────────────────────────────────────
# Утилиты БД
# ─────────────────────────────────────────────────────────────────────────────
@contextmanager
def sessionScope() -> Generator[SASession, None, None]:
    session: SASession = SessionMaker()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

def persistEvents(events: list[EventIn]) -> None:
    """Батч-сохранение: одна транзакция на пачку."""
    if not events:
        return
    models = [Event(**e.model_dump()) for e in events]
    delay = 1.0
    for attempt in range(5):
        try:
            with sessionScope() as s:
                s.add_all(models)
            log.debug("Сохранено событий: %d", len(models))
            return
        except OperationalError as err:
            log.warning("БД недоступна (%s). Ретрай #%d через %.1fs", err, attempt + 1, delay)
            time.sleep(delay)
            delay *= 2
    log.error("Не удалось сохранить события после повторов (%d шт.).", len(models))

def persistEvent(evt: EventIn) -> None:
    """Сохранение одного события (используется при дрене буфера на shutdown)."""
    persistEvents([evt])

# ─────────────────────────────────────────────────────────────────────────────
# DLQ
# ─────────────────────────────────────────────────────────────────────────────
def makeProducer() -> Optional[Producer]:
    return Producer({"bootstrap.servers": KAFKA_BROKERS}) if DLQ_TOPIC else None

def sendToDlq(prod: Optional[Producer], raw: bytes, errMsg: str) -> None:
    if not prod or not DLQ_TOPIC:
        return
    try:
        payload = {"error": errMsg, "payload": raw.decode("utf-8", "replace")}
        prod.produce(DLQ_TOPIC, key="bad_event", value=json.dumps(payload, ensure_ascii=False))
        prod.flush()
    except KafkaException as exc:
        log.error("DLQ send error: %s", exc)

# ─────────────────────────────────────────────────────────────────────────────
# Совместимость/утилита для внешних вызовов
# ─────────────────────────────────────────────────────────────────────────────
def save_event(event: dict) -> None:
    """Вставка события извне (например, из тестов) через ORM-путь."""
    evt = EventIn(**event)
    persistEvent(evt)

# ─────────────────────────────────────────────────────────────────────────────
# Главный процесс
# ─────────────────────────────────────────────────────────────────────────────
running: bool = True

def shutdown(_sig, _frame):
    global running
    log.info("Получен сигнал остановки. Завершаем…")
    running = False

def main() -> None:
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    # Гарантируем наличие рабочих топиков
    ensureTopicExists(TASKS_TOPIC)
    if DLQ_TOPIC:
        ensureTopicExists(DLQ_TOPIC)

    consumer = Consumer(
        {
            "bootstrap.servers": KAFKA_BROKERS,
            "group.id": GROUP_ID,
            "auto.offset.reset": AUTO_OFFSET_RESET,
            "enable.auto.commit": False,
        }
    )
    consumer.subscribe([TASKS_TOPIC])
    producer = makeProducer()

    log.info("Task Manager listening «%s»", TASKS_TOPIC)

    buf: list[EventIn] = []
    lastCommit = time.time()

    try:
        while running:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                if msg.error().code() != KafkaError._PARTITION_EOF:
                    log.error("Kafka error: %s", msg.error())
                continue

            rawVal = msg.value()
            try:
                buf.append(EventIn.model_validate_json(rawVal))
            except (json.JSONDecodeError, ValidationError) as exc:
                log.warning("Invalid message → DLQ: %s", exc)
                sendToDlq(producer, rawVal, str(exc))

            # Флашим по размеру батча или по таймеру
            if buf and (len(buf) >= BATCH_SIZE or time.time() - lastCommit >= COMMIT_INTERVAL_S):
                persistEvents(buf)
                buf.clear()
                consumer.commit(asynchronous=False)
                lastCommit = time.time()

    finally:
        # Дреним остатки
        if buf:
            persistEvents(buf)
            consumer.commit(asynchronous=False)
        consumer.close()
        if producer:
            producer.flush()
        log.info("Task Manager stopped gracefully.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
