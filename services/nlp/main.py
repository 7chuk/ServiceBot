import json
import logging
import signal
from typing import Optional

from confluent_kafka import Consumer, Producer
import datetime as dt
import openai
from httpx import Client as HttpxClient  # Исправлено здесь

from core.config import cfg

# --- Логирование ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)
conf = cfg()

# Корректная инициализация OpenAI клиента (фикс!)
client = openai.OpenAI(
    api_key=conf["openai"]["key"],
    http_client=HttpxClient(proxies=None)
)

# --- Kafka ---
consumer = Consumer({
    "bootstrap.servers": conf["kafka"]["brokers"],
    "group.id": "nlp",
    "auto.offset.reset": "earliest",
})
consumer.subscribe([conf["kafka"]["topics"]["raw"]])
producer = Producer({"bootstrap.servers": conf["kafka"]["brokers"]})

RUNNING = True


def make_prompt() -> str:
    current_time = dt.datetime.now(dt.UTC).replace(tzinfo=None).isoformat(timespec='seconds') + '+00:00'
    return f"""
Ты — AI-ассистент MOSCOS.
Текущее время (UTC): {current_time}Z.

Для любого сообщения выдели событие и верни JSON:
{{
    "type": "task|reminder|note|meeting|deadline|discussion|followup",
    "description": str,
    "assignee_name": str|null,
    "assignee_id": int|null,
    "complexity": "trivial|normal|complex|critical"|null,
    "auto_interval_h": int|null,
    "event_time": str|null,
    "remind_at": str|null,
    "context": dict|null
}}

Если сообщение не содержит задачи/напоминания — верни null.
"""


def parse_event(text: str) -> Optional[dict]:
    try:
        rsp = client.chat.completions.create(
            model=conf['openai']['model'],
            temperature=0.2,
            messages=[
                {"role": "system", "content": make_prompt()},
                {"role": "user", "content": text},
            ],
        )
        result = rsp.choices[0].message.content.strip()
        logging.info(f"LLM raw: {result}")

        if result.lower() in ["null", "none", ""]:
            return None

        event = json.loads(result)

        if not isinstance(event, dict):
            logging.warning("LLM вернул не dict, а: %s", type(event))
            return None

        for key in [
            "type", "description", "assignee_name", "assignee_id",
            "complexity", "auto_interval_h", "event_time", "remind_at", "context"
        ]:
            event.setdefault(key, None)

        logging.info("Parsed event: %s", event)
        return event

    except Exception as e:
        logging.error("LLM parse failed for text [%s]: %s", text, e, exc_info=True)
        return None


def enrich_event(event: dict, src: dict) -> dict:
    event["chat_id"] = src.get("chat_id")
    event["created_by"] = src.get("from_id")
    return event


def graceful_shutdown(*_):
    global RUNNING
    logging.info("Получен сигнал остановки. Завершаем работу...")
    RUNNING = False


def main():
    logging.info("Запуск NLP-сервиса...")

    signal.signal(signal.SIGTERM, graceful_shutdown)
    signal.signal(signal.SIGINT, graceful_shutdown)

    try:
        while RUNNING:
            msg = consumer.poll(1.0)
            if not msg or msg.error():
                continue
            try:
                src = json.loads(msg.value())
                text = src.get("text", "")
                logging.info(f"Received from chat: {text}")

                event = parse_event(text)
                if not event:
                    logging.info("Не найдено событий в тексте.")
                    continue

                event = enrich_event(event, src)
                producer.produce(
                    conf["kafka"]["topics"]["tasks"],
                    json.dumps(event, ensure_ascii=False).encode("utf-8"),
                )
                producer.flush()
                logging.info(f"Event отправлен в Kafka: {event}")

            except Exception as e:
                logging.error("Ошибка основного цикла NLP: %s", e, exc_info=True)

    finally:
        logging.info("NLP сервис завершает работу.")
        producer.flush()
        consumer.close()
        logging.info("Все соединения закрыты.")


if __name__ == "__main__":
    main()
