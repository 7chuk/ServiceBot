import asyncio
import os
import json
from aiokafka import AIOKafkaConsumer
import aiomysql
from dotenv import load_dotenv
from core.logger import setup_logger

# --- Загрузка переменных окружения ---
load_dotenv()
KAFKA_BROKERS = os.getenv("KAFKA_BROKERS", "localhost:9092")
KAFKA_TOPIC_BOT2CRM = os.getenv("KAFKA_TOPIC_BOT2CRM", "bot2crm")
MYSQL = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER"),
    "password": os.getenv("MYSQL_PASSWORD"),
    "db": os.getenv("MYSQL_DB"),
}

logger = setup_logger("bridge", "bridge.log")

# --- SQL операции ---

async def update_task_status(conn, option_id, user_id, status_id):
    """
    Фиксация нового статуса задачи.
    """
    async with conn.cursor() as cur:
        await cur.execute(
            "INSERT INTO crm_projectsOptionStatusData (optionId, statusId, type, date) VALUES (%s, %s, 1, CURDATE())",
            (option_id, status_id)
        )
        logger.info(f"Status {status_id} for optionId={option_id} by userId={user_id} записан.")
        await conn.commit()

async def add_comment(conn, option_id, user_id, comment):
    """
    Добавление комментария к задаче (и в аналитику).
    """
    async with conn.cursor() as cur:
        await cur.execute(
            "INSERT INTO crm_projectsOptionsAnalytics (optionId, userId, type, dateTime, taskId, statusId) VALUES (%s, %s, 1, NOW(), 0, 0)",
            (option_id, user_id)
        )
        await cur.execute(
            "UPDATE crm_projectsOptions SET comment = CONCAT(IFNULL(comment, ''), %s) WHERE id=%s",
            (f"\n{comment}", option_id)
        )
        logger.info(f"Комментарий добавлен: optionId={option_id} userId={user_id}")
        await conn.commit()

async def start_task(conn, option_id, user_id):
    """
    Фиксация старта задачи (если требуется).
    """
    async with conn.cursor() as cur:
        await cur.execute(
            "INSERT IGNORE INTO crm_startedtask (userId, optionId, started, completed) VALUES (%s, %s, NOW(), 0)",
            (user_id, option_id)
        )
        logger.info(f"Старт задачи зафиксирован: optionId={option_id} userId={user_id}")
        await conn.commit()

# --- Главная логика сервиса ---

async def process_event(event, conn):
    """
    Анализ события и отправка его в БД.
    """
    option_id = event["optionId"]
    user_id = event["userId"]
    action = event.get("action")
    comment = event.get("comment", "")
    # Пример соответствия статусов (настрой по своему коду статусов ERP)
    status_map = {"started": 1, "done": 2, "paused": 3}

    if action == "done":
        await update_task_status(conn, option_id, user_id, status_map["done"])
    elif action == "started":
        await start_task(conn, option_id, user_id)
        await update_task_status(conn, option_id, user_id, status_map["started"])
    elif action == "paused":
        await update_task_status(conn, option_id, user_id, status_map["paused"])
    elif action == "comment" and comment:
        await add_comment(conn, option_id, user_id, comment)
    else:
        logger.warning(f"Неизвестное действие: {action} (optionId={option_id}, userId={user_id})")

async def main():
    logger.info("Bridge service запускается...")
    consumer = AIOKafkaConsumer(
        KAFKA_TOPIC_BOT2CRM,
        bootstrap_servers=KAFKA_BROKERS,
        value_deserializer=lambda m: json.loads(m.decode("utf-8"))
    )
    await consumer.start()
    pool = await aiomysql.create_pool(**MYSQL, autocommit=True)
    logger.info(f"Слушаем Kafka topic: {KAFKA_TOPIC_BOT2CRM}")

    try:
        async for msg in consumer:
            event = msg.value
            logger.info(f"Получено событие: {event}")
            async with pool.acquire() as conn:
                try:
                    await process_event(event, conn)
                except Exception as e:
                    logger.error(f"Ошибка обработки события: {e}")
    finally:
        await consumer.stop()
        pool.close()
        await pool.wait_closed()
        logger.info("Bridge service остановлен.")

if __name__ == "__main__":
    asyncio.run(main())
