#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
services/task_manager/main.py

Фоновая служба обработки событий-поручений MOSCOS.

Ключевые фичи:
- Универсальный логгер через core.logger.setup_logger
- Pydantic 2.x для валидации входящих событий
- Ретраи при сбоях БД, DLQ для некорректных сообщений
- Гибкий парсинг дат (ISO, DD.MM.YYYY HH:MM)
- Автоматическое создание Kafka-топика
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

# Публичные объекты модуля
__all__ = ["save_event"]

# ---------------------------------------------------------------------------
# Константы / конфигурация
# ---------------------------------------------------------------------------
appCfg = cfg()
log = setup_logger(__name__)

KAFKA_BROKERS: str = ",".join(appCfg.kafka.brokers)
TASKS_TOPIC: str = appCfg.kafka.topics.tasks
DLQ_TOPIC: Optional[str] = (
    f"{appCfg.kafka.topics.events}.dlq" if os.getenv("ENABLE_DLQ", "1") == "1" else None
)

BATCH_SIZE: int = int(os.getenv("TASK_MANAGER_BATCH", 100))
COMMIT_INTERVAL_S: float = float(os.getenv("TASK_MANAGER_COMMIT_INTERVAL", 5))

# ---------------------------------------------------------------------------
# Автоматическое создание топика, если его нет
# ---------------------------------------------------------------------------
def ensureTopicExists(topic: str, num_partitions: int = 3, replication: int = 1) -> None:
    admin = AdminClient({"bootstrap.servers": KAFKA_BROKERS})
    md = admin.list_topics(timeout=5)
    if topic in md.topics:
        return
    log.warning("Kafka‑топик «%s» не найден – создаём…", topic)
    fs = admin.create_topics([NewTopic(topic, num_partitions, replication)])
    try:
        fs[topic].result()
        log.info("Kafka‑топик «%s» создан.", topic)
    except KafkaException as exc:
        if exc.args[0].code() == KafkaError.TOPIC_ALREADY_EXISTS:
            return
        log.error("Не удалось создать топик «%s»: %s", topic, exc)

# ---------------------------------------------------------------------------
# SQLAlchemy — модель + подключение
# ---------------------------------------------------------------------------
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

# ---------------------------------------------------------------------------
# Pydantic‑схема
# ---------------------------------------------------------------------------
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
        if not value:
            return None
        if isinstance(value, datetime):
            return value
        value = str(value).strip()
        # Если строка заканчивается на 'Z', а ДО этого нет +00:00
        if value.endswith('Z'):
            value = value[:-1]
            if not re.search(r"[+-][0-9]{2}:[0-9]{2}$", value):
                value = value + "+00:00"
        # Удаляем лишние дублирующиеся +00:00
        value = re.sub(r'(\+00:00){2,}$', '+00:00', value)
        try:
            return datetime.fromisoformat(value)
        except ValueError as e:
            log.warning("Datetime parse error: raw='%s', err=%s", value, e)
        for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y"):
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue
        raise ValueError(f"Unsupported datetime format: {value}")

# ---------------------------------------------------------------------------
# Помощники
# ---------------------------------------------------------------------------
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


def save_event(event: dict) -> None:
    """Сохраняет событие в таблицу ``events``.

    При наличии полноценного окружения использует модели ``EventIn`` и
    ``Event`` вместе с фабрикой ``SessionMaker``. В облегчённых сценариях
    (например, в тестах) достаточно передать сессионную фабрику ``Session``
    и функцию ``text`` для выполнения SQL‑вставки напрямую.
    """

    if {"EventIn", "Event", "SessionMaker"}.issubset(globals()):
        evt = EventIn(**event)
        with SessionMaker() as session:
            session.add(Event(**evt.model_dump()))
            session.commit()
        return

    session_factory = globals().get("Session")
    if session_factory is None:
        raise RuntimeError("Session factory not configured")

    ctx = event.get("context")
    with session_factory() as session:
        session.execute(
            text(
                """
                INSERT INTO events (type, created_by, assignee_id, chat_id, description,
                                    context, event_time, remind_at, status)
                VALUES (:type, :created_by, :assignee_id, :chat_id, :description,
                        :context, :event_time, :remind_at, :status)
                """
            ),
            {
                **event,
                "context": json.dumps(ctx) if isinstance(ctx, (dict, list)) else ctx,
            },
        )
        session.commit()

def persistEvent(evt: EventIn) -> None:
    model = Event(**evt.model_dump())
    delay = 1.0
    for attempt in range(5):
        try:
            with sessionScope() as s:
                s.add(model)
            log.debug("Событие сохранено: %s | %s", evt.type, evt.description)
            return
        except OperationalError as err:
            log.warning("БД недоступна (%s). Ретрай #%d через %.1fs", err, attempt + 1, delay)
            time.sleep(delay)
            delay *= 2
    log.error("Не удалось сохранить событие после повторов.")

def makeProducer() -> Optional[Producer]:
    return Producer({"bootstrap.servers": KAFKA_BROKERS}) if DLQ_TOPIC else None

def sendToDlq(prod: Optional[Producer], raw: bytes, errMsg: str) -> None:
    if not prod:
        return
    try:
        prod.produce(DLQ_TOPIC, key="bad_event", value=json.dumps({"error": errMsg, "payload": raw.decode()}))
        prod.flush()
    except KafkaException as exc:
        log.error("DLQ send error: %s", exc)

# ---------------------------------------------------------------------------
# Главный процесс
# ---------------------------------------------------------------------------
running: bool = True

def shutdown(_sig, _frame):
    global running
    log.info("Получен сигнал остановки. Завершаем…")
    running = False

def main() -> None:
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    ensureTopicExists(TASKS_TOPIC)

    consumer = Consumer(
        {
            "bootstrap.servers": KAFKA_BROKERS,
            "group.id": "task_manager",
            "auto.offset.reset": "earliest",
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
                log.warning("Invalid message (DLQ): %s", exc)
                sendToDlq(producer, rawVal, str(exc))

            if buf and (len(buf) >= BATCH_SIZE or time.time() - lastCommit >= COMMIT_INTERVAL_S):
                for ev in buf:
                    persistEvent(ev)
                buf.clear()
                consumer.commit(asynchronous=False)
                lastCommit = time.time()

    finally:
        if buf:
            for ev in buf:
                persistEvent(ev)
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
