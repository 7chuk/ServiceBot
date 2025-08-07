"""
services/nlp/main.py  ·  v2.1.2
────────────────────────────────
 • async Kafka → OpenAI (JSON-mode с фоллбэком) → Kafka
 • Pydantic-2.x (pattern вместо regex)
 • Проброс Kafka key, аккуратные коммиты, расширенные логи
 • Убран неподдерживаемый параметр AIOKafkaProducer(batch_size)
 • Гарантированное закрытие producer/consumer при любых падениях
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import signal
import sys
from datetime import datetime, timezone
from functools import partial
from typing import Any, Optional

import openai
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaError
from httpx import AsyncClient, HTTPError, TimeoutException
from pydantic import BaseModel, Field, ValidationError, ConfigDict

from core.config import cfg

# ───────────────────── 1) Конфиг и логирование ───────────────────── #

conf = cfg()

# Управление параллелизмом и ретраями через ENV
LLM_CONCURRENCY = int(os.getenv("NLP_LLM_CONCURRENCY", 4))
LLM_RETRIES     = int(os.getenv("NLP_LLM_RETRIES", 3))
LLM_BASE_DELAY  = float(os.getenv("NLP_LLM_BASE_DELAY", 2.0))
GROUP_ID        = os.getenv("NLP_GROUP_ID", "nlp-async")  # удобно переопределять

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s.%(msecs)03d [nlp-svc] %(levelname)8s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("nlp-svc")

# OpenAI async-клиент. httpx закроем через openai_client.aclose()
openai_client = openai.AsyncOpenAI(
    api_key=conf.openai.key,
    http_client=AsyncClient(timeout=30.0),
)

# ───────────────────── 2) Pydantic-модель результата ─────────────── #

class Event(BaseModel):
    model_config = ConfigDict(extra="ignore")  # лишние поля игнорим

    type: str = Field(pattern="^(task|reminder|note|meeting|deadline|discussion|followup)$")
    description: str
    assignee_name: Optional[str] = None
    assignee_id:   Optional[int] = None
    complexity:    Optional[str] = Field(default=None, pattern="^(trivial|normal|complex|critical)$")
    auto_interval_h: Optional[int] = None
    event_time:      Optional[str] = None
    remind_at:       Optional[str] = None
    context:         Optional[dict[str, Any]] = None

    # Метаданные, которые добавляет сервис:
    chat_id:    Optional[int] = None
    created_by: Optional[int] = None

# ───────────────────── 3) Prompt-хелперы ──────────────────────────── #

def build_prompt() -> str:
    """System-prompt с актуальным временем в UTC."""
    now_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return (
        "Ты — AI-ассистент MOSCOS.\n"
        f"Текущее время (UTC): {now_utc}Z.\n\n"
        "Для любого входного сообщения выдели событие и верни STRICT-JSON:\n"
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
        "Если сообщение не содержит задачи/напоминания — верни **null**."
    )

# ───────────────────── 4) OpenAI: JSON-mode с фоллбэком ───────────── #

async def _ask_llm(prompt: str, text: str) -> Optional[str]:
    """
    Делаем вызов в JSON-режиме (response_format={'type':'json_object'}).
    Если модель не поддерживает JSON-mode или вернула ошибку → мягко
    откатываемся на «обычный» ответ и парсим далее.
    Встроен экспоненциальный backoff.
    """
    delay = LLM_BASE_DELAY
    use_json_mode = True  # сперва пробуем JSON-mode

    for attempt in range(1, LLM_RETRIES + 1):
        try:
            kwargs = dict(
                model=conf.openai.model,
                temperature=0.0,
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user",   "content": text},
                ],
            )
            if use_json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            resp = await openai_client.chat.completions.create(**kwargs)
            return resp.choices[0].message.content.strip()

        except openai.BadRequestError as e:
            # Частый случай: модель не поддерживает JSON-mode
            if "response_format" in str(e):
                log.warning("JSON-mode unsupported by model → fallback to plain text")
                use_json_mode = False
                continue
            log.warning("OpenAI 400 attempt %s/%s: %s → wait %.1fs",
                        attempt, LLM_RETRIES, e.__class__.__name__, delay)

        except (openai.RateLimitError, openai.APIError, TimeoutException, HTTPError) as e:
            log.warning("OpenAI attempt %s/%s: %s → wait %.1fs",
                        attempt, LLM_RETRIES, e.__class__.__name__, delay)

        except Exception as fatal:
            log.error("OpenAI fatal: %s", fatal)
            break

        if attempt == LLM_RETRIES:
            break
        await asyncio.sleep(delay)
        delay *= 2

    return None


async def extract_event(text: str) -> Optional[dict[str, Any]]:
    """Обёртка LLM: собираем prompt, зовём модель, парсим JSON/None."""
    resp = await _ask_llm(build_prompt(), text)
    if not resp or resp.lower() in {"null", "none", ""}:
        return None
    try:
        return json.loads(resp)
    except json.JSONDecodeError:
        log.warning("LLM returned non-JSON (first 160 chars): %s", resp[:160])
        return None

# ───────────────────── 5) Обработка одного сообщения ──────────────── #

async def handle_message(
    src: dict[str, Any],
    producer: AIOKafkaProducer,
    sem: asyncio.Semaphore,
    out_topic: str,
    out_key: Optional[bytes],
) -> bool:
    """
    Возвращает True → offset можно коммитить.
    Возвращает False → не коммитим, чтобы переобработать.
    """
    async with sem:
        text: str = src.get("text", "")
        if not text:
            return True

        # Немного контекста в логах для отладки
        cid = src.get("chat_id")
        fid = src.get("from_id")
        log.info("📥 chat=%s from=%s  %s", cid, fid, text)

        raw = await extract_event(text)
        if raw is None:
            log.info("… событий не найдено")
            return True

        raw.update(chat_id=cid, created_by=fid)

        try:
            event = Event.model_validate(raw)
        except ValidationError as ve:
            log.error("Event validation failed: %s", ve)
            return True  # не циклимся на плохом ответе

        payload = event.model_dump(mode="json")

        try:
            await producer.send_and_wait(
                topic=out_topic,
                key=out_key,  # пробрасываем ключ, если был
                value=json.dumps(payload).encode("utf-8"),
            )
            log.info("📤 → Kafka '%s'  chat=%s from=%s  %s", out_topic, cid, fid, payload)
            return True
        except (KafkaError, Exception) as err:
            log.error("Kafka send failed: %s", err)
            return False

# ───────────────────── 6) Основная петля ──────────────────────────── #

async def run():
    in_topic  = conf.kafka.topics.raw
    out_topic = conf.kafka.topics.tasks

    consumer: Optional[AIOKafkaConsumer] = None
    producer: Optional[AIOKafkaProducer] = None
    sem = asyncio.Semaphore(LLM_CONCURRENCY)
    stop_evt = asyncio.Event()

    def _stop(sig: signal.Signals, *_):
        log.warning("Signal %s → shutdown", sig.name)
        stop_evt.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, partial(_stop, sig))
        except NotImplementedError:
            # На случай нестандартных рантаймов
            pass

    try:
        # Создаём объекты в try, чтобы при любом эксепшене попасть в finally
        consumer = AIOKafkaConsumer(
            in_topic,
            bootstrap_servers=conf.kafka.brokers,
            group_id=GROUP_ID,
            enable_auto_commit=False,     # сами решаем, когда коммитить
            auto_offset_reset="earliest",
        )
        producer = AIOKafkaProducer(
            bootstrap_servers=conf.kafka.brokers,
            acks="all",                   # надёжнее
            linger_ms=20,
            compression_type="gzip",      # меньше трафика
        )

        # Запуск
        await consumer.start()
        await producer.start()

        log.info(
            "NLP-svc started. group=%s, in=%s, out=%s, concurrency=%d, retries=%d",
            GROUP_ID, in_topic, out_topic, LLM_CONCURRENCY, LLM_RETRIES
        )

        # Основной цикл обработки
        while not stop_evt.is_set():
            # Читаем батчами для эффективности
            batches = await consumer.getmany(timeout_ms=1000, max_records=100)
            if not batches:
                continue

            tasks: list[asyncio.Task[bool]] = []

            # Важно: помним key каждого исходного сообщения (если он есть),
            # чтобы сохранить партиционирование/идемпотентность downstream.
            for _tp, recs in batches.items():
                for rec in recs:
                    try:
                        src = json.loads(rec.value.decode("utf-8"))
                    except Exception as e:
                        log.error("Bad JSON from Kafka: %s", e)
                        # пропускаем «битое» сообщение
                        continue

                    tasks.append(asyncio.create_task(
                        handle_message(
                            src=src,
                            producer=producer,
                            sem=sem,
                            out_topic=out_topic,
                            out_key=rec.key  # может быть None
                        )
                    ))

            if not tasks:
                # все сообщения в батче были «битые»
                await consumer.commit()
                continue

            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Коммитим, только если все обработались успешно (True)
            all_ok = True
            for r in results:
                if isinstance(r, Exception):
                    log.error("Task raised: %s", r)
                    all_ok = False
                elif not (isinstance(r, bool) and r):
                    all_ok = False

            if all_ok:
                await consumer.commit()
            # иначе не коммитим — «плохие» сообщения будут перечитаны

    except Exception as err:
        # Ловим всё, чтобы гарантировать очистку ресурсов
        log.exception("Fatal error in run(): %s", err)
        raise
    finally:
        log.info("Closing clients…")
        # Останавливаем producer/consumer, если они были созданы
        if producer is not None:
            try:
                await producer.stop()
            except Exception:
                pass
        if consumer is not None:
            try:
                await consumer.stop()
            except Exception:
                pass
        # Закрываем httpx клиент OpenAI
        try:
            await openai_client.aclose()
        except Exception:
            pass
        log.info("Shutdown complete.")

# ───────────────────── 7) Entry point ─────────────────────────── #

if __name__ == "__main__":
    try:
        asyncio.run(run())
    except Exception as err:
        # Финальный лог, если что-то упало до входа в цикл
        log.error("Service terminated: %s", err)
