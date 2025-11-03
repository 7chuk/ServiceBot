# services/task_manager/main.py
from __future__ import annotations

import json
import os
import signal
import time
from datetime import datetime, timezone
from typing import Optional

from confluent_kafka import Consumer, KafkaError, KafkaException, Producer
from confluent_kafka.admin import AdminClient, NewTopic
from pydantic import BaseModel, Field, ValidationError, field_validator, ConfigDict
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

appCfg = cfg()
log = setup_logger(__name__)

KAFKA_BROKERS: str = ",".join(appCfg.kafka.brokers)
TASKS_TOPIC: str = appCfg.kafka.topics.tasks_events  # <-- FIX
ENABLE_DLQ: bool = os.getenv("ENABLE_DLQ", "1") != "0"
DLQ_TOPIC: Optional[str] = appCfg.kafka.topics.dlq if ENABLE_DLQ else None

BATCH_SIZE: int = int(os.getenv("TASK_MANAGER_BATCH", 100))
COMMIT_INTERVAL_S: float = float(os.getenv("TASK_MANAGER_COMMIT_INTERVAL", 5))
GROUP_ID: str = os.getenv("KAFKA_GROUP_ID", "task_manager")
AUTO_OFFSET_RESET: str = os.getenv("KAFKA_AUTO_OFFSET_RESET", "earliest")
TOPIC_PARTITIONS: int = int(os.getenv("KAFKA_TOPIC_PARTITIONS", 3))
TOPIC_REPLICATION: int = int(os.getenv("KAFKA_TOPIC_REPLICATION", 1))

Base = declarative_base()

class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(nullable=False, index=True)
    created_by: Mapped[int] = mapped_column(nullable=False, index=True, default=0)
    assignee_id: Mapped[Optional[int]] = mapped_column(index=True)
    chat_id: Mapped[int] = mapped_column(nullable=False, index=True, default=0)
    description: Mapped[str] = mapped_column(nullable=False)
    context: Mapped[Optional[dict]] = mapped_column(JSON)
    event_time: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True))
    remind_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True), index=True)
    status: Mapped[str] = mapped_column(nullable=False, default="active", index=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False, index=True)

engine = create_engine(appCfg.db.sync_url, future=True, pool_pre_ping=True)
SessionMaker = sessionmaker(engine, expire_on_commit=False)
Base.metadata.create_all(engine, checkfirst=True)

class EventIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    type: str = Field(default="task")
    description: str
    chat_id: int = 0
    created_by: int = 0
    assignee_id: Optional[int] = None
    context: Optional[dict] = None
    event_time: Optional[datetime] = None
    remind_at: Optional[datetime] = None
    status: str = Field(default="active")

def ensureTopicExists(topic: str, num_partitions: int = TOPIC_PARTITIONS, replication: int = TOPIC_REPLICATION) -> None:
    admin = AdminClient({"bootstrap.servers": KAFKA_BROKERS})
    md = admin.list_topics(timeout=5)
    if topic in md.topics and not md.topics[topic].error:
        return
    fs = admin.create_topics([NewTopic(topic, num_partitions, replication)])
    try:
        fs[topic].result()
    except KafkaException:
        pass

def makeProducer() -> Optional[Producer]:
    return Producer({"bootstrap.servers": KAFKA_BROKERS}) if DLQ_TOPIC else None

def sendToDlq(prod: Optional[Producer], raw: bytes, errMsg: str, topic: Optional[str] = None,
              partition: Optional[int] = None, offset: Optional[int] = None) -> None:
    if not prod or not DLQ_TOPIC:
        return
    payload = {"error": errMsg, "topic": topic, "partition": partition, "offset": offset, "payload": raw.decode("utf-8", "replace")}
    prod.produce(DLQ_TOPIC, key="bad_event", value=json.dumps(payload, ensure_ascii=False))
    prod.flush()

def persistEvents(events: list[EventIn]) -> None:
    if not events:
        return
    models = [Event(**e.model_dump()) for e in events]
    for _attempt in range(3):
        try:
            with SessionMaker() as s:
                s.add_all(models)
                s.commit()
            return
        except OperationalError:
            time.sleep(1.0)
    log.error("Не удалось сохранить события (%d шт.).", len(models))

running: bool = True

def shutdown(_sig, _frame):
    global running
    running = False

def main() -> None:
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
    ensureTopicExists(TASKS_TOPIC)
    if DLQ_TOPIC:
        ensureTopicExists(DLQ_TOPIC)

    consumer = Consumer({
        "bootstrap.servers": KAFKA_BROKERS,
        "group.id": GROUP_ID,
        "auto.offset.reset": AUTO_OFFSET_RESET,
        "enable.auto.commit": False,
    })
    consumer.subscribe([TASKS_TOPIC])
    producer = makeProducer()

    buf: list[EventIn] = []
    lastCommit = time.time()

    try:
        while running:
            msg = consumer.poll(1.0)
            if msg is None:
                if buf and (time.time() - lastCommit >= COMMIT_INTERVAL_S):
                    persistEvents(buf); buf.clear()
                    consumer.commit(asynchronous=False); lastCommit = time.time()
                continue
            if msg.error():
                if msg.error().code() != KafkaError._PARTITION_EOF:
                    log.error("Kafka error: %s", msg.error())
                continue
            rawVal = msg.value() or b""
            try:
                buf.append(EventIn.model_validate_json(rawVal))
            except (json.JSONDecodeError, ValidationError) as exc:
                sendToDlq(producer, rawVal, str(exc), topic=msg.topic(), partition=msg.partition(), offset=msg.offset())
            if buf and (len(buf) >= 100 or time.time() - lastCommit >= COMMIT_INTERVAL_S):
                persistEvents(buf); buf.clear()
                consumer.commit(asynchronous=False); lastCommit = time.time()
    finally:
        try:
            if buf:
                persistEvents(buf)
                consumer.commit(asynchronous=False)
        finally:
            consumer.close()
            if producer:
                producer.flush()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
