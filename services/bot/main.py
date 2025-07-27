import asyncio
import json
import logging
import re
import traceback

from aiogram import Bot, Dispatcher, types, F
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from confluent_kafka import Producer
from config import cfg
import openai

logging.basicConfig(level=logging.INFO)
conf = cfg()

openai.api_key = conf["openai"]["key"]

bot = Bot(token=conf["telegram"]["token"])
dp = Dispatcher()

engine = create_async_engine(conf["db_url"]) 
Session = async_sessionmaker(engine, expire_on_commit=False)
producer = Producer({"bootstrap.servers": conf["kafka"]["brokers"]})

MENTION_RE = re.compile(r"\bбот\b|@MoscosAlertBot", re.I)


@dp.message(F.text.in_({"/about", "/help"}))
async def cmd_about(m: types.Message):
    await m.reply(
        "🤖 Я — AI‑ассистент MOSCOS!\n"
        "• Автоматически фиксирую задачи, напоминания, обсуждения\n"
        "• Контролирую статусы через кнопки или команды\n"
        "• Слежу за ответственными (назначение по имени или роли)\n"
        "• Умею отвечать на вопросы: «бот, что умеешь?», «бот, как…?»\n"
        "• /mytasks — ваши задачи\n"
        "• /roles — показать роли и ключевые слова\n"
        "• /done <id> — завершить задачу"
    )


@dp.message(F.text.startswith("/mytasks"))
async def cmd_mytasks(m: types.Message):
    async with Session() as s:
        res = await s.execute(
            text(
                "SELECT id, type, description, remind_at, status FROM events "
                "WHERE (assignee_id=:u OR created_by=:u) AND status IN ('active','notified') ORDER BY remind_at"
            ),
            {"u": m.from_user.id},
        )
        rows = res.all()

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
    async with Session() as s:
        await s.execute(text("UPDATE events SET status='done' WHERE id=:id"), {"id": task_id})
        await s.commit()

    await m.reply(f"✅ Задача #{task_id} завершена!")


@dp.message(F.text.startswith("/roles"))
async def cmd_roles(m: types.Message):
    async with Session() as s:
        res = await s.execute(
            text("SELECT u.first_name, role_name, keywords FROM responsibilities r JOIN users u ON u.id=r.user_id")
        )
        rows = res.all()

    msg = "\n".join(f"{n} — {r} ({', '.join(kws)})" for n, r, kws in rows) or "Роли и ключевые слова не заданы."
    await m.reply(msg)


@dp.callback_query(F.data.startswith("done:"))
async def cb_done(c: types.CallbackQuery):
    task_id = int(c.data.split(":")[1])
    async with Session() as s:
        await s.execute(text("UPDATE events SET status='done' WHERE id=:id"), {"id": task_id})
        await s.commit()

    await c.message.edit_text(f"✅ Задача #{task_id} выполнена!")


@dp.callback_query(F.data.startswith("fail:"))
async def cb_fail(c: types.CallbackQuery):
    task_id = int(c.data.split(":")[1])
    async with Session() as s:
        await s.execute(text("UPDATE events SET status='failed' WHERE id=:id"), {"id": task_id})
        await s.commit()

    await c.message.edit_text(f"❌ Задача #{task_id} отмечена как НЕ выполнена!")


@dp.message()
async def on_message(m: types.Message):
    text_clean = m.text or ""

    if text_clean.strip().endswith("?") or MENTION_RE.search(text_clean):
        answer = await asyncio.to_thread(ask_llm, text_clean)
        await m.reply(answer, parse_mode="Markdown")
        return

    async with Session() as s:
        await s.execute(
            text(
                "INSERT INTO users (id, username, first_name, last_name) "
                "VALUES (:id, :un, :fn, :ln) ON CONFLICT DO NOTHING"
            ),
            {
                "id": m.from_user.id,
                "un": m.from_user.username,
                "fn": m.from_user.first_name,
                "ln": m.from_user.last_name,
            },
        )
        await s.commit()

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