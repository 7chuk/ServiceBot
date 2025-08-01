import asyncio
import json
import logging
import re
import time
import traceback

from aiogram import Bot, Dispatcher, types, F
from aiogram.exceptions import TelegramBadRequest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from confluent_kafka import Producer, Consumer
from core.config import cfg
import openai

logging.basicConfig(level=logging.INFO)
conf = cfg()

openai.api_key = conf["openai"]["key"]

bot = Bot(token=conf["telegram"]["token"])
dp = Dispatcher()

engine = create_engine(conf["db_url"], future=True)
Session = sessionmaker(engine, expire_on_commit=False)
producer = Producer({"bootstrap.servers": conf["kafka"]["brokers"]})

MENTION_RE = re.compile(r"\bбот\b|@MoscosAlertBot", re.I)

# ---------------------------
# СЛУЖЕБНЫЕ / ТЕСТОВЫЕ КОМАНДЫ
# ---------------------------

@dp.message(F.text.in_({"/ping"}))
async def cmd_ping(m: types.Message):
    """Быстрая проверка отклика бота."""
    await m.reply("pong")


@dp.message(F.text.in_({"/health"}))
async def cmd_health(m: types.Message):
    """Проверка всех основных сервисов: DB, Kafka, OpenAI."""
    results = []

    # Проверка PostgreSQL
    try:
        with Session() as s:
            s.execute(text("SELECT 1"))
        results.append("✅ DB")
    except Exception as e:
        results.append(f"❌ DB ({e})")

    # Проверка Kafka
    try:
        topic = conf["kafka"]["topics"]["tasks"]
        test_payload = json.dumps({"test": time.time()}).encode()
        producer.produce(topic, test_payload)
        producer.flush()
        results.append("✅ Kafka")
    except Exception as e:
        results.append(f"❌ Kafka ({e})")

    # Проверка OpenAI
    try:
        openai.chat.completions.create(
            model=conf["openai"]["model"],
            max_tokens=1,
            messages=[{"role": "user", "content": ""}],
        )
        results.append("✅ OpenAI")
    except Exception as e:
        results.append(f"❌ OpenAI ({e})")

    status_msg = " | ".join(results)
    await m.reply(f"📊 *Health‑check*\n{status_msg}", parse_mode="Markdown")


@dp.message(F.text.in_({"/demo"}))
async def cmd_demo(m: types.Message):
    """Полный сквозной тест: bot → Kafka → nlp → Kafka → task_manager → DB."""
    demo_text = "Вера, закажи материалы до завтра"
    payload = {
        "message_id": -1,
        "chat_id":    m.chat.id,
        "from_id":    m.from_user.id,
        "text":       demo_text,
        "date":       m.date.isoformat()
    }
    producer.produce(conf["kafka"]["topics"]["raw"], json.dumps(payload).encode())
    producer.flush()

    await m.reply(
        "🚀 Демозадача отправлена в Kafka.\n"
        "Через пару секунд проверю, что она дошла до БД…"
    )

    await asyncio.sleep(2)

    with Session() as s:
        row = s.execute(
            text("SELECT id, description FROM events "
                 "WHERE description ILIKE '%закажи материалы%' "
                 "ORDER BY id DESC LIMIT 1")
        ).first()

    if row:
        await m.reply(f"✅ Всё ок! Вставлена строка #{row.id}: *{row.description}*",
                      parse_mode="Markdown")
    else:
        await m.reply("❌ Задача не найдена в БД ‑ проверьте логи.")

# ---------------------------
# ОСНОВНЫЕ КОМАНДЫ
# ---------------------------

@dp.message(F.text.in_({"/about", "/help"}))
async def cmd_about(m: types.Message):
    """Краткая справка и список команд."""
    await m.reply(
        "🤖 Я — *AI‑ассистент MOSCOS*!\n"
        "Работаю в микросервисном стеке (*bot · nlp · task_manager · scheduler*).\n\n"
        "🔹 Автоматически фиксирую задачи, встречи, дедлайны\n"
        "🔹 Напоминаю и отмечаю просрочки\n"
        "🔹 Поддерживаю роли и ключевые слова\n\n"
        "*Тестовые команды*\n"
        "• /ping — быстрый отклик\n"
        "• /health — статус DB/Kafka/OpenAI\n"
        "• /demo — полный сквозной тест\n\n"
        "*Рабочие команды*\n"
        "• /mytasks — ваши активные задачи\n"
        "• /roles — список ролей\n"
        "• /done <id> — завершить задачу"
    , parse_mode="Markdown")


@dp.message(F.text.startswith("/mytasks"))
async def cmd_mytasks(m: types.Message):
    with Session() as s:
        rows = s.execute(
            text("SELECT id, type, description, remind_at, status FROM events "
                 "WHERE (assignee_id=:u OR created_by=:u) AND status IN ('active','notified') ORDER BY remind_at"),
            {"u": m.from_user.id}
        ).all()

    if not rows:
        return await m.reply("✅ Нет активных задач.")

    txt = "\n".join(
        f"#{r.id} [{r.type}] {r.description[:60]} (до {r.remind_at:%d.%m}) [{r.status}]"
        if r.remind_at else f"#{r.id} [{r.type}] {r.description[:60]} [{r.status}]"
        for r in rows
    )
    await m.reply(txt)


@dp.message(F.text.startswith("/done"))
async def cmd_done(m: types.Message):
    parts = m.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await m.reply("Используй: /done <id>")

    task_id = int(parts[1])
    with Session() as s:
        s.execute(text("UPDATE events SET status='done' WHERE id=:id"), {"id": task_id})
        s.commit()

    await m.reply(f"✅ Задача #{task_id} завершена!")


@dp.message(F.text.startswith("/roles"))
async def cmd_roles(m: types.Message):
    with Session() as s:
        rows = s.execute(
            text("SELECT u.first_name, role_name, keywords FROM responsibilities r JOIN users u ON u.id=r.user_id")
        ).all()

    msg = "\n".join(f"{n} — {r} ({', '.join(kws)})" for n, r, kws in rows) or "Роли и ключевые слова не заданы."
    await m.reply(msg)

# ---------------------------
# CALLBACK-и для статуса задач
# ---------------------------

@dp.callback_query(F.data.startswith("done:"))
async def cb_done(c: types.CallbackQuery):
    task_id = int(c.data.split(":")[1])
    with Session() as s:
        s.execute(text("UPDATE events SET status='done' WHERE id=:id"), {"id": task_id})
        s.commit()
    await c.message.edit_text(f"✅ Задача #{task_id} выполнена!")

@dp.callback_query(F.data.startswith("fail:"))
async def cb_fail(c: types.CallbackQuery):
    task_id = int(c.data.split(":")[1])
    with Session() as s:
        s.execute(text("UPDATE events SET status='failed' WHERE id=:id"), {"id": task_id})
        s.commit()
    await c.message.edit_text(f"❌ Задача #{task_id} отмечена как НЕ выполнена!")

# ---------------------------
# ОСНОВНОЙ ХЕНДЛЕР СООБЩЕНИЙ
# ---------------------------

@dp.message()
async def on_message(m: types.Message):
    text_clean = m.text or ""

    # Q&A: если есть вопрос или явно адресовано боту
    if text_clean.strip().endswith("?") or MENTION_RE.search(text_clean):
        answer = await asyncio.to_thread(ask_llm, text_clean)
        await m.reply(answer, parse_mode="Markdown")
        return

    # Вставка/обновление пользователя
    with Session() as s:
        s.execute(
            text("INSERT INTO users (id, username, first_name, last_name) "
                 "VALUES (:id, :un, :fn, :ln) ON CONFLICT DO NOTHING"),
            {"id": m.from_user.id, "un": m.from_user.username,
             "fn": m.from_user.first_name, "ln": m.from_user.last_name}
        )
        s.commit()

    # Прокидываем сообщение в Kafka (raw) — это подхватит nlp
    payload = {
        "message_id": m.message_id,
        "chat_id": m.chat.id,
        "from_id": m.from_user.id,
        "text": text_clean,
        "date": m.date.isoformat()
    }
    producer.produce(conf["kafka"]["topics"]["raw"], json.dumps(payload).encode())
    producer.flush()


def ask_llm(user_text: str) -> str:
    try:
        resp = openai.chat.completions.create(
            model=conf["openai"]["model"],
            temperature=0.3,
            messages=[
                {"role": "system", "content":
                    "Ты корпоративный ассистент и координатор команды. "
                    "Отвечай понятно, с примерами, по делу. "
                    "Не придумывай фактов, не гадай про людей. "
                    "Если вопрос о логистике, управлении задачами, автоматизации — подскажи на опыте."},
                {"role": "user", "content": user_text}
            ]
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        traceback.print_exc()
        logging.error(f"Q&A LLM error: {e}")
        return "🤖 Не могу сейчас ответить, попробуйте позже."


def main():
    asyncio.run(dp.start_polling(bot))


if __name__ == "__main__":
    main()
