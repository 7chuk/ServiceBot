# services/nlp/main.py
from __future__ import annotations

import asyncio
import json
import logging
import os
import signal
from datetime import datetime, timezone
from functools import partial
from typing import Any, Optional, Dict, List

import openai
import dateparser
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaError
from httpx import AsyncClient, HTTPError, TimeoutException
from pydantic import BaseModel, Field, ValidationError, ConfigDict
from sqlalchemy import text as sql
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from core.config import cfg
from core.constants import DATEPARSER_SETTINGS
from services.nlp.entities import extract_entities
from services.nlp.procurement import parse_positions
from services.nlp.ocr import fetch_file_bytes, ocr_image_bytes, pdf_bytes_to_text

conf = cfg()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [nlp] %(levelname)s: %(message)s")
log = logging.getLogger("nlp-svc")

openai_client = openai.AsyncOpenAI(api_key=conf.openai.key, http_client=AsyncClient(timeout=30.0))
ENGINE = create_async_engine(conf.db.async_url, pool_pre_ping=True)
Session = async_sessionmaker(ENGINE, expire_on_commit=False)

LLM_CONCURRENCY = int(os.getenv("NLP_LLM_CONCURRENCY", 4))
LLM_RETRIES     = int(os.getenv("NLP_LLM_RETRIES", 3))
LLM_BASE_DELAY  = float(os.getenv("NLP_LLM_BASE_DELAY", 2.0))
GROUP_ID        = os.getenv("NLP_GROUP_ID", "nlp-async")
COACH_MODE      = conf.features.coach_mode

# ======== Модели выдачи (строго под ТЗ) ========

class TaskOut(BaseModel):
    title: str
    assignee: Optional[str] = None
    due: Optional[str] = None
    type: Optional[str] = None         # generic|procurement|logistics|approval|access|incident|docflow
    meta: Dict[str, Any] = Field(default_factory=dict)

class ProcurementOut(BaseModel):
    supplier: Optional[str] = None
    due: Optional[str] = None
    status: Optional[str] = None
    positions: List[Dict[str, Any]] = Field(default_factory=list)

class ApprovalOut(BaseModel):
    kind: str
    status: Optional[str] = None
    due: Optional[str] = None
    ext_ref: Optional[str] = None

class LogisticsOut(BaseModel):
    type: str
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    contact: Optional[str] = None
    note: Optional[str] = None
    status: Optional[str] = None

class AccessOut(BaseModel):
    location: Optional[str] = None
    window_from: Optional[str] = None
    window_to: Optional[str] = None
    authority: Optional[str] = None
    requires_itr: Optional[bool] = None
    status: Optional[str] = None

class IncidentOut(BaseModel):
    priority: Optional[str] = None
    address: Optional[str] = None
    note: Optional[str] = None

class Intents(BaseModel):
    create_task: bool = False
    decision: Optional[str] = None
    risk: Optional[str] = None
    status_update: Optional[str] = None
    question: Optional[str] = None
    availability: Optional[str] = None

class Classified(BaseModel):
    model_config = ConfigDict(extra="ignore")
    project_keys: list[str] = Field(default_factory=list)
    intents: Intents = Field(default_factory=Intents)
    tasks: list[TaskOut] = Field(default_factory=list)
    procurement: Optional[ProcurementOut] = None
    approvals: list[ApprovalOut] = Field(default_factory=list)
    logistics: list[LogisticsOut] = Field(default_factory=list)
    access_windows: list[AccessOut] = Field(default_factory=list)
    incident: Optional[IncidentOut] = None
    summary: Optional[str] = None
    next_steps: list[str] = Field(default_factory=list)
    advice: Optional[str] = None
    assignee_suggestions: list[str] = Field(default_factory=list)
    mentions: list[str] = Field(default_factory=list)
    facts: list[str] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)

# ======== Контекст проекта ========

async def load_project_context(project_keys: list[str], limit_msgs: int = 30) -> dict[str, Any]:
    if not project_keys:
        return {}
    pk = project_keys[0]
    async with Session() as s:
        msgs = (await s.execute(sql("""
            SELECT sent_at, text, from_username
              FROM tg_messages
             WHERE :k = ANY(project_keys)
             ORDER BY sent_at DESC
             LIMIT :lim
        """), {"k": pk, "lim": limit_msgs})).fetchall()
        tasks = (await s.execute(sql("""
            SELECT title, status, assignee_id, due_date
              FROM tasks WHERE project_key=:k
              ORDER BY COALESCE(due_date, created_at) ASC
              LIMIT 20
        """), {"k": pk})).fetchall()
        people = (await s.execute(sql("""
            SELECT from_username, COUNT(*) c
              FROM tg_messages WHERE :k = ANY(project_keys)
             GROUP BY from_username ORDER BY c DESC LIMIT 15
        """), {"k": pk})).fetchall()

    fmt_msgs = [f"{t:%Y-%m-%d %H:%M} {u or ''}: {(x or '')[:160].replace('\n',' ')}" for (t, x, u) in msgs]
    fmt_tasks = [f"[{st}] {(ti or '')[:80]} {('до '+du.strftime('%Y-%m-%d %H:%M')) if du else ''}"
                 for (ti, st, _a, du) in tasks]
    fmt_people = [f"{(u or '').strip() or '[id]'}: {c}" for (u, c) in people]
    return {"messages": fmt_msgs[::-1], "tasks": fmt_tasks, "people": fmt_people, "project": pk}

# ======== Prompt LLM ========

def build_prompt(ctx: dict[str, Any], entities: dict[str, Any]) -> str:
    now_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lines = [f"Сейчас (UTC): {now_utc}Z."]
    if ctx:
        lines += [
            f"Контекст проекта: {ctx.get('project')}",
            "Участники: " + ", ".join(ctx.get("people") or [])[:600],
            "Задачи: " + " | ".join(ctx.get("tasks") or [])[:800],
            "Последние сообщения (от старых к новым):\n" + "\n".join(ctx.get("messages") or [])[-12:],
        ]
    if entities:
        lines.append(f"Выделенные сущности: {json.dumps(entities, ensure_ascii=False)}")
    rules = [
        "Ты — MOSCOS ассистент. Классифицируй по ТЗ. Отвечай STRICT-JSON следующего вида:",
        "{"
        "\"project_keys\":[str],"
        "\"intents\":{\"create_task\":bool,\"decision\":str|null,\"risk\":str|null,"
        "\"status_update\":str|null,\"question\":str|null,\"availability\":str|null},"
        "\"tasks\":[{\"title\":str,\"assignee\":str|null,\"due\":str|null,\"type\":str|null,\"meta\":{}}],"
        "\"procurement\":{\"supplier\":str|null,\"due\":str|null,\"status\":str|null,\"positions\":[{\"name\":str,\"url\":str|null,\"qty\":number|null,\"unit\":str|null}]}|null,"
        "\"approvals\":[{\"kind\":str,\"status\":str|null,\"due\":str|null,\"ext_ref\":str|null}],"
        "\"logistics\":[{\"type\":str,\"date_from\":str|null,\"date_to\":str|null,\"contact\":str|null,\"note\":str|null,\"status\":str|null}],"
        "\"access_windows\":[{\"location\":str|null,\"window_from\":str|null,\"window_to\":str|null,\"authority\":str|null,\"requires_itr\":bool|null,\"status\":str|null}],"
        "\"incident\":{\"priority\":str|null,\"address\":str|null,\"note\":str|null}|null,"
        "\"summary\":str|null,"
        "\"next_steps\":[str],"
        "\"advice\":str|null,"
        "\"assignee_suggestions\":[str],"
        "\"mentions\":[str],"
        "\"facts\":[str]"
        "}",
        "Если нет уверенности — поля делай null/пустые массивы.",
        "Не придумывай ссылки/номера, используй распознанные из текста/вложений.",
        "Даты можно в ISO или как в сообщении («13–22.10», «завтра»).",
        "Ненавязчивость: advice — только если нужен due/assignee/окно доступа/риск/согласование.",
    ]
    return "\n".join(lines + ["", *rules])

# ======== Утилиты ========

def normalize_day_month_range(rud: List[dict]) -> List[dict]:
    out = []
    for r in rud:
        out.append({"from": f"{r['month']:02d}-{r['from_day']:02d}", "to": f"{r['month']:02d}-{r['to_day']:02d}"})
    return out

async def get_telegram_file_url(file_id: str) -> Optional[str]:
    token = conf.telegram.token
    async with AsyncClient(timeout=15.0) as http:
        meta = await http.get(f"https://api.telegram.org/bot{token}/getFile", params={"file_id": file_id})
        if meta.status_code != 200:
            return None
        fp = meta.json().get("result", {}).get("file_path")
        if not fp:
            return None
        return f"https://api.telegram.org/file/bot{token}/{fp}"

async def ocr_for_attachments(attachments: List[dict]) -> str:
    if not conf.features.ocr_enabled or not attachments:
        return ""
    texts: List[str] = []
    for a in attachments[:3]:  # чтобы не захлебнуться
        url = await get_telegram_file_url(a["file_id"])
        if not url:
            continue
        data = await fetch_file_bytes(url)
        if not data:
            continue
        mime = (a.get("mime") or "").lower()
        typ = a.get("type")
        try:
            if typ == "photo" or mime.startswith("image/"):
                txt = ocr_image_bytes(data)
                if txt: texts.append(txt)
            elif mime in {"application/pdf", "pdf"} or (a.get("file_name") or "").lower().endswith(".pdf"):
                txt = pdf_bytes_to_text(data)
                if txt: texts.append(txt)
        except Exception as e:
            log.warning("OCR error: %s", e)
    joined = "\n".join(texts).strip()
    return joined[:10000]  # срез чтобы не раздувать

async def parse_dates_human(s: str) -> Optional[str]:
    if not s:
        return None
    dt = dateparser.parse(s, settings=DATEPARSER_SETTINGS)
    return dt.isoformat() if dt else None

# ======== LLM вызов ========

async def _ask_llm(prompt: str, text: str) -> Optional[str]:
    delay = LLM_BASE_DELAY
    use_json_mode = True
    for attempt in range(1, LLM_RETRIES+1):
        try:
            kwargs = dict(
                model=conf.openai.model,
                temperature=0.0,
                messages=[{"role":"system","content":prompt},{"role":"user","content":text}],
            )
            if use_json_mode:
                kwargs["response_format"] = {"type":"json_object"}
            resp = await openai_client.chat.completions.create(**kwargs)
            content = resp.choices[0].message.content
            return content.strip() if content else None
        except openai.BadRequestError as e:
            if "response_format" in str(e):
                use_json_mode = False
                continue
        except (openai.RateLimitError, openai.APIError, TimeoutException, HTTPError):
            ...
        if attempt < LLM_RETRIES:
            await asyncio.sleep(delay); delay *= 2
    return None

# ======== Главная обработка ========

async def handle(src: dict[str, Any], producer: AIOKafkaProducer, out_topic: str) -> bool:
    text: str = src.get("text") or ""
    attachments: List[dict] = src.get("attachments") or []
    pkeys: List[str] = sorted(set(src.get("project_keys") or []))
    ocr_text = await ocr_for_attachments(attachments)
    combined_text = text.strip()
    if ocr_text:
        combined_text += "\n\n[OCR]\n" + ocr_text

    entities = extract_entities(combined_text)
    # Быстрый извлекатель позиций закупок (для LLM — подсказка)
    pre_positions = parse_positions(combined_text)

    ctx = await load_project_context(pkeys) if pkeys else {}
    prompt = build_prompt(ctx, entities)
    raw = await _ask_llm(prompt, combined_text) or "{}"

    try:
        llm_obj = json.loads(raw)
    except json.JSONDecodeError:
        llm_obj = {}

    # Если LLM не выделил закупки, но мы нашли позиции — подставим скелет
    if pre_positions and not llm_obj.get("procurement"):
        llm_obj["procurement"] = {"positions": pre_positions}

    payload = {
        "project_keys": pkeys,
        "intents": llm_obj.get("intents") or {},
        "tasks": llm_obj.get("tasks") or [],
        "procurement": llm_obj.get("procurement"),
        "approvals": llm_obj.get("approvals") or [],
        "logistics": llm_obj.get("logistics") or [],
        "access_windows": llm_obj.get("access_windows") or [],
        "incident": llm_obj.get("incident"),
        "summary": llm_obj.get("summary"),
        "next_steps": llm_obj.get("next_steps") or [],
        "advice": llm_obj.get("advice"),
        "assignee_suggestions": llm_obj.get("assignee_suggestions") or [],
        "mentions": llm_obj.get("mentions") or [],
        "facts": llm_obj.get("facts") or [],
        "meta": {
            "chat_id": src.get("chat_id"),
            "thread_id": src.get("thread_id"),
            "tg_message_id": src.get("tg_message_id"),
            "ts": src.get("ts"),
            "username": src.get("username"),
            "from_id": src.get("from_id"),
            "coach_mode": COACH_MODE,
            "entities": entities,
        }
    }

    try:
        Classified.model_validate(payload)  # валидация
    except ValidationError as ve:
        log.error("Classified validation failed: %s", ve)
        return True

    try:
        await producer.send_and_wait(
            topic=out_topic,
            value=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        )
        log.info("NLP → '%s' keys=%s", out_topic, pkeys)
        return True
    except (KafkaError, Exception) as err:
        log.error("Kafka send failed: %s", err)
        return False

# ======== main loop ========

async def run():
    in_topic  = conf.kafka.topics.raw
    out_topic = conf.kafka.topics.nlp_classified

    consumer: Optional[AIOKafkaConsumer] = None
    producer: Optional[AIOKafkaProducer] = None
    stop_evt = asyncio.Event()

    def _stop(sig, *_):
        log.warning("Signal %s → shutdown", sig)
        stop_evt.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, partial(_stop, sig))
        except NotImplementedError:
            pass

    consumer = AIOKafkaConsumer(
        in_topic, bootstrap_servers=conf.kafka.brokers,
        group_id=GROUP_ID, enable_auto_commit=False, auto_offset_reset="earliest",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")) if isinstance(m,(bytes,bytearray)) else m,
    )
    producer = AIOKafkaProducer(
        bootstrap_servers=conf.kafka.brokers,
        client_id=f"{conf.kafka.client_id}-nlp",
        acks="all", linger_ms=20, compression_type="gzip",
    )
    await consumer.start(); await producer.start()
    log.info("NLP started group=%s in=%s out=%s", GROUP_ID, in_topic, out_topic)

    try:
        while not stop_evt.is_set():
            batch = await consumer.getmany(timeout_ms=1000, max_records=50)
            if not batch: continue
            tasks = []
            for _tp, recs in batch.items():
                for rec in recs:
                    src = rec.value
                    tasks.append(asyncio.create_task(handle(src, producer, out_topic)))
            results = await asyncio.gather(*tasks, return_exceptions=True)
            if all((isinstance(r, bool) and r) for r in results):
                await consumer.commit()
    finally:
        with contextlib.suppress(Exception):
            await consumer.stop(); await producer.stop(); await openai_client.aclose(); await ENGINE.dispose()

if __name__ == "__main__":
    import contextlib
    asyncio.run(run())
