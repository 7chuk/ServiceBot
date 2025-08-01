import json
import logging
from confluent_kafka import Consumer
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from core.config import cfg

logging.basicConfig(level=logging.INFO)
conf = cfg()
engine = create_engine(conf["db_url"], future=True)
Session = sessionmaker(engine, expire_on_commit=False)

consumer = Consumer({
    "bootstrap.servers": conf["kafka"]["brokers"],
    "group.id": "task_manager",
    "auto.offset.reset": "earliest",
})
consumer.subscribe([conf["kafka"]["topics"]["tasks"]])

def save_event(event):
    with Session() as s:
        # Заполним все поля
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

def main() -> None:
    while True:
        msg = consumer.poll(1.0)
        if not msg or msg.error():
            continue
        event = json.loads(msg.value())
        try:
            save_event(event)
            logging.info("Event saved to DB")
        except Exception as e:
            logging.error("DB error: %s", e)


if __name__ == "__main__":
    main()
