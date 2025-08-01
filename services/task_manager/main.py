import json
import logging
import signal
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from confluent_kafka import Consumer
from core.config import cfg

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)
conf = cfg()
engine = create_engine(conf["db_url"], future=True)
Session = sessionmaker(engine, expire_on_commit=False)

consumer = Consumer({
    "bootstrap.servers": conf["kafka"]["brokers"],
    "group.id": "task_manager",
    "auto.offset.reset": "earliest",
})
consumer.subscribe([conf["kafka"]["topics"]["tasks"]])

RUNNING = True  # Для graceful shutdown

def save_event(event: dict):
    """Сохраняет событие в таблицу events (id создаётся БД)."""
    with Session() as s:
        try:
            q = text("""
            INSERT INTO events (
                type, created_by, assignee_id, chat_id, description,
                context, event_time, remind_at, status
            )
            VALUES (
                :type, :created_by, :assignee_id, :chat_id, :description,
                :context, :event_time, :remind_at, :status
            )
            """)
            s.execute(q, {
                "type": event.get("type", "note"),
                "created_by": event.get("created_by"),
                "assignee_id": event.get("assignee_id"),
                "chat_id": event.get("chat_id"),
                "description": event.get("description"),
                "context": json.dumps(event.get("context")) if event.get("context") else None,
                "event_time": event.get("event_time"),
                "remind_at": event.get("remind_at"),
                "status": event.get("status", "active")
            })
            s.commit()
            logging.info("Событие сохранено: %s | %s", event.get("type"), event.get("description"))
        except Exception as e:
            logging.error("Ошибка при сохранении события: %s", e)
            raise

def graceful_shutdown(*_):
    """Корректное завершение: закрывает consumer, завершает цикл."""
    global RUNNING
    logging.info("Получен сигнал остановки. Завершаем работу...")
    RUNNING = False

def main():
    # Регистрация shutdown-сигналов
    signal.signal(signal.SIGTERM, graceful_shutdown)
    signal.signal(signal.SIGINT, graceful_shutdown)

    logging.info("Task Manager запущен. Ожидание событий...")
    try:
        while RUNNING:
            msg = consumer.poll(1.0)
            if not msg or msg.error():
                continue
            try:
                event = json.loads(msg.value())
                logging.info("Получено событие из Kafka: %s", event)
                save_event(event)
            except Exception as e:
                logging.error("Ошибка при обработке события: %s", e)
    finally:
        try:
            consumer.close()
        except Exception as e:
            logging.error("Ошибка при закрытии consumer: %s", e)
        logging.info("Task Manager завершил работу.")

if __name__ == "__main__":
    main()
