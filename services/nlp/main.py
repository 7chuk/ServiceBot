"""
services/nlp/main.py  ·  v2.0.1
────────────────────────────────
 • async Kafka → OpenAI → Kafka
 • pydantic‑2.x compatible   (regex → pattern)
"""

from __future__ import annotations

import asyncio, json, logging, os, signal, sys
from datetime import datetime, timezone
from functools import partial
from typing import Any, Optional

import openai
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaError
from httpx import AsyncClient, HTTPError, TimeoutException
from pydantic import BaseModel, Field, ValidationError

from core.config import cfg

# ───────────────────── 1.  Config & logging ───────────────────── #

conf = cfg()
LLM_CONCURRENCY = int(os.getenv("NLP_LLM_CONCURRENCY", 4))
LLM_RETRIES     = int(os.getenv("NLP_LLM_RETRIES", 3))
LLM_BASE_DELAY  = float(os.getenv("NLP_LLM_BASE_DELAY", 2.0))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s.%(msecs)03d [nlp‑svc] %(levelname)8s — %(message)s",
    datefmt="%Y‑%m‑%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("nlp‑svc")

openai_client = openai.AsyncOpenAI(
    api_key=conf.openai.key,
    http_client=AsyncClient(timeout=30.0),
)

# ───────────────────── 2.  Pydantic model ────────────────────── #

class Event(BaseModel):
    type: str = Field(
        pattern="^(task|reminder|note|meeting|deadline|discussion|followup)$"
    )
    description: str
    assignee_name: Optional[str] = None
    assignee_id:   Optional[int] = None
    complexity:    Optional[str] = Field(
        default=None,
        pattern="^(trivial|normal|complex|critical)$"
    )
    auto_interval_h: Optional[int] = None
    event_time:      Optional[str] = None
    remind_at:       Optional[str] = None
    context:         Optional[dict[str, Any]] = None

    # метаданные, добавляемые сервисом
    chat_id:   Optional[int] = None
    created_by: Optional[int] = None

# ───────────────────── 3.  Prompt helpers ────────────────────── #

def build_prompt() -> str:
    now_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return (
        "Ты — AI‑ассистент MOSCOS.\n"
        f"Текущее время (UTC): {now_utc}Z.\n\n"
        "Для любого входного сообщения выдели событие и верни STRICT‑JSON:\n"
        "{\n"
        '  "type": "task|reminder|note|meeting|deadline|discussion|followup",\n'
        '  "description": str,\n'
        '  "assignee_name": str|null,\n'
        '  "assignee_id": int|null,\n'
        '  "complexity": "trivial|normal|complex|critical"|null,\n'
        '  "auto_interval_h": int|null,\n'
        '  "event_time": str|null,\n'
        '  "remind_at": str|null,\n'
        '  "context": dict|null\n'
        "}\n\n"
        "Если сообщение не содержит задачи/напоминания — верни **null**."
    )

# ───────────────────── 4.  OpenAI wrapper (retry) ────────────── #

async def _ask_llm(prompt: str, text: str) -> Optional[str]:
    delay = LLM_BASE_DELAY
    for attempt in range(1, LLM_RETRIES + 1):
        try:
            resp = await openai_client.chat.completions.create(
                model=conf.openai.model,
                temperature=0.2,
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user",   "content": text},
                ],
            )
            return resp.choices[0].message.content.strip()
        except (openai.RateLimitError, TimeoutException, HTTPError) as e:
            log.warning("OpenAI %s/%s: %s → wait %.1fs",
                        attempt, LLM_RETRIES, e.__class__.__name__, delay)
            if attempt == LLM_RETRIES:
                break
            await asyncio.sleep(delay)
            delay *= 2
        except Exception as fatal:
            log.error("OpenAI fatal: %s", fatal)
            break
    return None

async def extract_event(text: str) -> Optional[dict[str, Any]]:
    resp = await _ask_llm(build_prompt(), text)
    if not resp or resp.lower() in {"null", "none", ""}:
        return None
    try:
        return json.loads(resp)
    except json.JSONDecodeError:
        log.warning("LLM returned non‑JSON: %s…", resp[:120])
        return None

# ───────────────────── 5.  Message processing ────────────────── #

async def handle_message(src: dict[str, Any],
                         producer: AIOKafkaProducer,
                         sem: asyncio.Semaphore) -> bool:
    async with sem:
        text: str = src.get("text", "")
        if not text:
            return True

        log.info("📥 %s", text)
        raw = await extract_event(text)
        if raw is None:
            log.info("… событий не найдено")
            return True

        raw.update(chat_id=src.get("chat_id"),
                   created_by=src.get("from_id"))
        try:
            event = Event.model_validate(raw)
        except ValidationError as ve:
            log.error("Event validation failed: %s", ve)
            return True

        payload = event.model_dump(mode="json")
        try:
            await producer.send_and_wait(
                topic=conf.kafka.topics.tasks,
                value=json.dumps(payload).encode(),
            )
            log.info("📤 → Kafka tasks: %s", payload)
            return True
        except (KafkaError, Exception) as err:
            log.error("Kafka send failed: %s", err)
            return False

# ───────────────────── 6.  Main loop ─────────────────────────── #

async def run():
    consumer = AIOKafkaConsumer(
        conf.kafka.topics.raw,
        bootstrap_servers=conf.kafka.brokers,
        group_id="nlp‑async",
        enable_auto_commit=False,
        auto_offset_reset="earliest",
    )
    producer = AIOKafkaProducer(bootstrap_servers=conf.kafka.brokers)

    sem = asyncio.Semaphore(LLM_CONCURRENCY)
    stop_evt = asyncio.Event()

    def _stop(sig: signal.Signals, *_):
        log.warning("Signal %s → shutdown", sig.name)
        stop_evt.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, partial(_stop, sig))

    await consumer.start()
    await producer.start()
    log.info("NLP‑svc started. Concurrency=%d", LLM_CONCURRENCY)

    try:
        while not stop_evt.is_set():
            batches = await consumer.getmany(timeout_ms=1_000, max_records=100)
            if not batches:
                continue

            tasks: list[asyncio.Task[bool]] = []
            for _tp, recs in batches.items():
                for rec in recs:
                    try:
                        src = json.loads(rec.value.decode())
                    except Exception as e:
                        log.error("Bad JSON from Kafka: %s", e)
                        continue
                    tasks.append(asyncio.create_task(handle_message(src, producer, sem)))

            if not tasks:
                continue

            results = await asyncio.gather(*tasks, return_exceptions=True)
            if all(isinstance(r, bool) and r for r in results):
                await consumer.commit()
    finally:
        log.info("Closing clients…")
        await producer.stop()
        await consumer.stop()
        await openai_client.aclose()
        log.info("Shutdown complete.")

# ───────────────────── 7.  Entry point ───────────────────────── #

if __name__ == "__main__":
    try:
        asyncio.run(run())
    except RuntimeError as err:
        log.error(err)
