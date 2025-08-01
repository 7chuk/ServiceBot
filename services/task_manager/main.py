import json
import logging
import re
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from confluent_kafka import Consumer
from core.config import cfg

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
conf = cfg()
engine = create_engine(conf["db_url"], future=True)
Session = sessionmaker(engine, expire_on_commit=False)

consumer = Consumer({
    "bootstrap.servers": conf["kafka"]["brokers"],
    "group.id": "task_manager",
    "auto.offset.reset": "earliest",
})
consumer.subscribe([conf["kafka"]["topics"]["tasks"]])

RUNNING = True

def parse_datetime(dt_str):
    if not dt_str:
        return None
    if dt_str.endswith("Z"):
        dt_str = dt_str[:-1]
        if not re.search(r"[+-]\d{2}:\d{2}$", dt_str):
            dt_str += "+00:00"
    return datetime.fromisoformat(dt_str)


def save_event(event: dict):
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
                "event_time": parse_datetime(event.get("event_time")),
                "remind_at": parse_datetime(event.get("remind_at")),
                "status": event.get("status", "active")
            })
            s.commit()
            logging.info("Событие сохранено: %s | %s", event.get("type"), event.get("description"))
        except Exception as e:
            logging.error("Ошибка при сохранении события: %s", e)

def main():
    logging.info("Task Manager запущен. Ожидание событий...")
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
    consumer.close()
    logging.info("Task Manager завершил работу.")

if __name__ == "__main__":
    main()
