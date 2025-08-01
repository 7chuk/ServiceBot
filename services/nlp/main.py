import json
import logging
from confluent_kafka import Consumer, Producer
import openai
from core.config import cfg
import datetime as dt

logging.basicConfig(level=logging.INFO)
conf = cfg()
openai.api_key = conf["openai"]["key"]

consumer = Consumer({
    "bootstrap.servers": conf["kafka"]["brokers"],
    "group.id": "nlp",
    "auto.offset.reset": "earliest",
})
consumer.subscribe([conf["kafka"]["topics"]["raw"]])
producer = Producer({"bootstrap.servers": conf["kafka"]["brokers"]})

def make_prompt():
    current_time = dt.datetime.now(dt.UTC).isoformat(timespec='seconds')
    return f"""
Ты — AI-ассистент MOSCOS.
Текущее время (UTC): {current_time}Z.

Для любого сообщения выдели событие и верни JSON:
{{
    "type": "task|reminder|note|meeting|deadline|discussion|followup",
    "description": str,
    "assignee_name": str|null,     // имя/ник исполнителя, если есть в сообщении
    "assignee_id": int|null,       // если есть точный Telegram ID
    "complexity": "trivial|normal|complex|critical"|null,  // оцени сложность задачи
    "auto_interval_h": int|null,   // если нет срока, предложи срок в часах исходя из сложности
    "event_time": str|null,
    "remind_at": str|null,
    "context": dict|null
}}

Если сообщение не содержит задачи/напоминания — верни **null**.

Примеры:
- "Вера, закажи материалы на проект до завтра":
{{
  "type":"task",
  "description":"Заказать материалы на проект",
  "assignee_name":"Вера",
  "assignee_id":null,
  "complexity":"normal",
  "auto_interval_h":24,
  "remind_at":"2025-07-27T15:00:00Z",
  "event_time":null,
  "context":{{"project":"Не указан"}}
}}

- "Нужно срочно оплатить счет!":
{{
  "type":"task",
  "description":"Оплатить счет",
  "assignee_name":null,
  "complexity":"critical",
  "auto_interval_h":4,
  "remind_at":null,
  "event_time":null,
  "context":null
}}

- "Через час встреча с подрядчиком":
{{
  "type":"meeting",
  "description":"Встреча с подрядчиком",
  "assignee_name":null,
  "complexity":null,
  "auto_interval_h":null,
  "event_time":"2025-07-26T20:00:00Z",
  "remind_at":null,
  "context":null
}}
"""

def parse_event(text: str) -> dict | None:
    try:
        prompt = make_prompt()
        rsp = openai.chat.completions.create(
            model=conf['openai']['model'],
            temperature=0.2,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user",   "content": text},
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

        # Заполняем новые поля по умолчанию
        for key in [
            "type", "description", "assignee_name", "assignee_id",
            "complexity", "auto_interval_h", "event_time", "remind_at", "context"
        ]:
            event.setdefault(key, None)

        return event

    except Exception as e:
        logging.error("LLM parse failed for text [%s]: %s", text, e)
        return None

def enrich_event(event, src):
    event["chat_id"] = src.get("chat_id")
    event["created_by"] = src.get("from_id")
    return event

def main():
    logging.info("Запуск NLP-сервиса...")
    while True:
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
            logging.error("Ошибка основного цикла NLP: %s", e)

if __name__ == "__main__":
    main()
