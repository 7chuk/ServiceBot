# services/bridge/main.py
"""
Bridge service: Kafka (bot2crm) -> MySQL (Yii1 CRM)
- Валидация событий
- Транзакционная запись (status/comment/start)
- Ретраи при сбоях БД
- Ручной коммит оффсетов Kafka
- DLQ на битые события
- MSK таймзона в MySQL-сессии
© MOSCOS, 2025
"""

from __future__ import annotations

import asyncio
import json
import os
import signal
from typing import Any, Optional

import aiomysql
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError, field_validator

from core.logger import setup_logger

# ──────────────────────────────────────────────────────────────────────────────
# 1) Конфиг/константы
# ──────────────────────────────────────────────────────────────────────────────

load_dotenv()

# Kafka
KAFKA_BROKERS = os.getenv("KAFKA_BROKERS", "kafka:9092")
KAFKA_TOPIC_BOT2CRM = os.getenv("KAFKA_TOPIC_BOT2CRM", "bot2crm")
KAFKA_TOPIC_DLQ = os.getenv("KAFKA_TOPIC_DLQ", "dlq.bot2crm")
KAFKA_GROUP_ID = os.getenv("KAFKA_GROUP_ID", "bridge-bot2crm")
KAFKA_CLIENT_ID = os.getenv("KAFKA_CLIENT_ID", "bridge")

# MySQL
MYSQL = {
    "host": os.getenv("MYSQL_HOST", "mysql"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", ""),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "db": os.getenv("MYSQL_DB", ""),
    "minsize": int(os.getenv("MYSQL_POOL_MIN", "1")),
    "maxsize": int(os.getenv("MYSQL_POOL_MAX", "10")),
    # Важно: транзакции руками
    "autocommit": False,
}

# Таймзона для MySQL сессии (для стабильности лучше offset, чем имя таймзоны)
APP_TZ = os.getenv("APP_TZ", "+03:00")  # Europe/Moscow

# Ретраи БД
DB_RETRIES = int(os.getenv("BRIDGE_DB_RETRIES", "3"))
DB_BACKOFF_SEC = float(os.getenv("BRIDGE_DB_BACKOFF_SEC", "1.5"))

# Карта статусов (можно переопределить env-переменной в JSON)
DEFAULT_STATUS_MAP = {"started": 1, "done": 2, "paused": 3}
try:
    STATUS_MAP = json.loads(os.getenv("BRIDGE_STATUS_MAP", "")) or DEFAULT_STATUS_MAP
except json.JSONDecodeError:
    STATUS_MAP = DEFAULT_STATUS_MAP

logger = setup_logger("bridge", "bridge.log")

# ──────────────────────────────────────────────────────────────────────────────
# 2) Модель события
# ──────────────────────────────────────────────────────────────────────────────

class BridgeEvent(BaseModel):
    optionId: int = Field(..., description="ID опции/задачи в CRM")
    userId: int = Field(..., description="ID пользователя в CRM")
    action: str = Field(..., description="started|done|paused|comment")
    comment: Optional[str] = Field(None, description="Текст комментария")

    # Принимаем и snake_case поля
    @field_validator("optionId", mode="before")
    @classmethod
    def accept_option_id_variants(cls, v, info):
        if v is not None:
            return v
        raw = info.data
        return raw.get("option_id")

    @field_validator("userId", mode="before")
    @classmethod
    def accept_user_id_variants(cls, v, info):
        if v is not None:
            return v
        raw = info.data
        return raw.get("user_id")

    @field_validator("action", mode="before")
    @classmethod
    def normalize_action(cls, v: Any):
        if not isinstance(v, str):
            raise ValueError("action must be a string")
        v = v.strip().lower()
        # Частые синонимы
        if v in {"start", "begin", "in_progress"}:
            return "started"
        if v in {"finish", "complete", "completed", "done"}:
            return "done"
        if v in {"pause", "hold", "stopped"}:
            return "paused"
        if v in {"comment", "note", "remark"}:
            return "comment"
        return v


# ──────────────────────────────────────────────────────────────────────────────
# 3) SQL-операции (каждая — часть одной транзакции)
# ──────────────────────────────────────────────────────────────────────────────

async def set_session_tz(conn: aiomysql.Connection) -> None:
    async with conn.cursor() as cur:
        await cur.execute("SET time_zone = %s", (APP_TZ,))

async def update_task_status(conn: aiomysql.Connection, option_id: int, user_id: int, status_id: int) -> None:
    async with conn.cursor() as cur:
        # Вставляем статус в историю
        await cur.execute(
            """
            INSERT INTO crm_projectsOptionStatusData (optionId, statusId, type, date)
            VALUES (%s, %s, 1, CURDATE())
            """,
            (option_id, status_id),
        )
        logger.info(f"statusId={status_id} записан для optionId={option_id} (userId={user_id}).")

async def add_comment(conn: aiomysql.Connection, option_id: int, user_id: int, comment: str) -> None:
    if not comment:
        return
    async with conn.cursor() as cur:
        # Запись в аналитику
        await cur.execute(
            """
            INSERT INTO crm_projectsOptionsAnalytics (optionId, userId, type, dateTime, taskId, statusId)
            VALUES (%s, %s, 1, NOW(), 0, 0)
            """,
            (option_id, user_id),
        )
        # Аппенд комментария к задаче
        await cur.execute(
            "UPDATE crm_projectsOptions SET comment = CONCAT(IFNULL(comment, ''), %s) WHERE id=%s",
            (f"\n{comment}", option_id),
        )
        logger.info(f"Комментарий добавлен для optionId={option_id} (userId={user_id}).")

async def start_task(conn: aiomysql.Connection, option_id: int, user_id: int) -> None:
    async with conn.cursor() as cur:
        # Игнорим дубликаты старта
        await cur.execute(
            """
            INSERT IGNORE INTO crm_startedtask (userId, optionId, started, completed)
            VALUES (%s, %s, NOW(), 0)
            """,
            (user_id, option_id),
        )
        logger.info(f"Старт задачи зафиксирован (optionId={option_id}, userId={user_id}).")

# ──────────────────────────────────────────────────────────────────────────────
# 4) Бизнес-логика обработки одного события в транзакции
# ──────────────────────────────────────────────────────────────────────────────

async def apply_event(conn: aiomysql.Connection, e: BridgeEvent) -> None:
    if e.action == "done":
        await update_task_status(conn, e.optionId, e.userId, STATUS_MAP["done"])
    elif e.action == "started":
        await start_task(conn, e.optionId, e.userId)
        await update_task_status(conn, e.optionId, e.userId, STATUS_MAP["started"])
    elif e.action == "paused":
        await update_task_status(conn, e.optionId, e.userId, STATUS_MAP["paused"])
    elif e.action == "comment":
        await add_comment(conn, e.optionId, e.userId, e.comment or "")
    else:
        raise ValueError(f"Неизвестное действие: {e.action}")

# ──────────────────────────────────────────────────────────────────────────────
# 5) Основной цикл: Kafka -> validate -> DB(tx) -> commit offset | DLQ
# ──────────────────────────────────────────────────────────────────────────────

async def process_message(
    pool: aiomysql.Pool,
    producer: AIOKafkaProducer,
    consumer: AIOKafkaConsumer,
    msg,
) -> None:
    # 5.1 Парсинг/валидация
    try:
        payload = msg.value
        if isinstance(payload, (bytes, bytearray)):
            payload = json.loads(payload.decode("utf-8"))
        event = BridgeEvent.model_validate(payload)
    except (json.JSONDecodeError, ValidationError, ValueError) as ex:
        logger.error(f"Невалидное событие, в DLQ. Ошибка: {ex}; raw={msg.value!r}")
        try:
            await producer.send_and_wait(
                topic=KAFKA_TOPIC_DLQ,
                value=json.dumps(
                    {"error": str(ex), "raw": msg.value.decode("utf-8") if isinstance(msg.value, (bytes, bytearray)) else msg.value},
                    ensure_ascii=False,
                ).encode("utf-8"),
            )
        finally:
            # Коммитим offset, чтобы не крутить одно и то же
            await consumer.commit()
        return

    # 5.2 Транзакция БД с ретраями
    attempt = 1
    while True:
        async with pool.acquire() as conn:
            try:
                await set_session_tz(conn)
                # Транзакция на событие
                await apply_event(conn, event)
                await conn.commit()
                logger.info(f"Событие применено: {event.model_dump()}")
                # Только теперь — коммит Kafka offset
                await consumer.commit()
                return
            except Exception as db_ex:
                await conn.rollback()
                if attempt >= DB_RETRIES:
                    logger.error(f"БД ошибка после {attempt} попыток: {db_ex}. В DLQ…")
                    try:
                        await producer.send_and_wait(
                            topic=KAFKA_TOPIC_DLQ,
                            value=json.dumps(
                                {"error": str(db_ex), "event": event.model_dump()},
                                ensure_ascii=False,
                            ).encode("utf-8"),
                        )
                    finally:
                        # Коммитим offset, чтобы не зациклиться на токсичном сообщении
                        await consumer.commit()
                    return
                else:
                    delay = DB_BACKOFF_SEC * (2 ** (attempt - 1))
                    logger.warning(f"БД ошибка: {db_ex}. Повтор через {delay:.2f}s (#{attempt}/{DB_RETRIES})")
                    await asyncio.sleep(delay)
                    attempt += 1

# ──────────────────────────────────────────────────────────────────────────────
# 6) Инициализация и graceful shutdown
# ──────────────────────────────────────────────────────────────────────────────

async def run() -> None:
    logger.info("Bridge service запускается…")

    # Kafka consumer
    consumer = AIOKafkaConsumer(
        KAFKA_TOPIC_BOT2CRM,
        bootstrap_servers=KAFKA_BROKERS,
        group_id=KAFKA_GROUP_ID,
        client_id=KAFKA_CLIENT_ID,
        enable_auto_commit=False,
        auto_offset_reset="earliest",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")) if isinstance(m, (bytes, bytearray)) else m,
    )

    # Kafka producer (DLQ)
    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BROKERS,
        client_id=f"{KAFKA_CLIENT_ID}-producer",
        value_serializer=lambda d: d if isinstance(d, (bytes, bytearray)) else json.dumps(d, ensure_ascii=False).encode("utf-8"),
    )

    # MySQL pool
    pool = await aiomysql.create_pool(
        host=MYSQL["host"],
        port=MYSQL["port"],
        user=MYSQL["user"],
        password=MYSQL["password"],
        db=MYSQL["db"],
        minsize=MYSQL["minsize"],
        maxsize=MYSQL["maxsize"],
        autocommit=MYSQL["autocommit"],
    )

    # Запуск Kafka
    await producer.start()
    await consumer.start()
    logger.info(f"Слушаем Kafka topic: {KAFKA_TOPIC_BOT2CRM}, group: {KAFKA_GROUP_ID}")

    stop_event = asyncio.Event()

    def _handle_stop(*_):
        stop_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _handle_stop)
        except NotImplementedError:
            # Windows / ограниченные окружения
            pass

    try:
        while not stop_event.is_set():
            msg = await consumer.getone()
            try:
                await process_message(pool, producer, consumer, msg)
            except Exception as ex:
                # Любой неожиданный фэйл — в DLQ и коммит
                logger.exception(f"Критическая ошибка обработки: {ex}")
                try:
                    await producer.send_and_wait(
                        topic=KAFKA_TOPIC_DLQ,
                        value=json.dumps(
                            {"error": str(ex), "raw": msg.value},
                            ensure_ascii=False,
                        ).encode("utf-8"),
                    )
                finally:
                    await consumer.commit()
    finally:
        logger.info("Остановка Bridge service…")
        await consumer.stop()
        await producer.stop()
        pool.close()
        await pool.wait_closed()
        logger.info("Bridge service остановлен.")

# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    asyncio.run(run())
