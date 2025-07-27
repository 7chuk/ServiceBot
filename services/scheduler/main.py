import asyncio
import logging
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import datetime as dt
from config import cfg

logging.basicConfig(level=logging.INFO)
conf = cfg()

engine = create_async_engine(conf["db_url"])
Session = async_sessionmaker(engine, expire_on_commit=False)
bot = Bot(token=conf["telegram"]["token"])

async def remind_events():
    now = dt.datetime.now(dt.UTC)
    logging.info("Проверка задач для напоминаний: %s", now.isoformat())

    async with Session() as s:
        res = await s.execute(text("""
            SELECT id, description, assignee_id, chat_id, remind_at
            FROM events
            WHERE status = 'active'
              AND remind_at IS NOT NULL
              AND remind_at <= :now
        """), {"now": now})

        rows = res.all()

        logging.info("Найдено напоминаний: %d", len(rows))

        for r in rows:
            try:
                kb = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="✅ Выполнено", callback_data=f"done:{r.id}"),
                     InlineKeyboardButton(text="❌ Не выполнено", callback_data=f"fail:{r.id}")]
                ])

                mention = (f"<a href='tg://user?id={r.assignee_id}'>исполнитель</a>"
                           if r.assignee_id else "")
                text_msg = (
                    f"⏰ Напоминание: <b>{r.description}</b>\n"
                    f"{mention}\n"
                    f"Срок: {r.remind_at.strftime('%d.%m %H:%M UTC')}"
                )

                await bot.send_message(
                    chat_id=r.chat_id,
                    text=text_msg,
                    parse_mode="HTML",
                    reply_markup=kb
                )

                logging.info(f"Отправлено напоминание #{r.id}")

                await s.execute(text("UPDATE events SET status='notified' WHERE id=:id"), {"id": r.id})

            except Exception as e:
                logging.error(f"Ошибка отправки напоминания #{r.id}: {e}")

        await s.commit()

async def auto_remind_overdue_tasks():
    now = dt.datetime.now(dt.UTC)
    logging.info("Проверка просроченных задач: %s", now.isoformat())

    async with Session() as s:
        res = await s.execute(text("""
            SELECT id, description, assignee_id, chat_id, remind_at
            FROM events
            WHERE status = 'active'
              AND remind_at IS NOT NULL
              AND remind_at < :now - interval '1 hour'
        """), {"now": now})
        rows = res.all()

        for r in rows:
            try:
                kb = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton("✅ Выполнено", callback_data=f"done:{r.id}"),
                     InlineKeyboardButton("❌ Не выполнено", callback_data=f"fail:{r.id}")]
                ])

                mention = (f"<a href='tg://user?id={r.assignee_id}'>исполнитель</a>"
                           if r.assignee_id else "")
                text_msg = (
                    f"⚠️ Задача просрочена более часа: <b>{r.description}</b>\n"
                    f"{mention}\n"
                    f"Дедлайн был: {r.remind_at.strftime('%d.%m %H:%M UTC')}"
                )

                await bot.send_message(
                    r.chat_id, text_msg,
                    parse_mode="HTML",
                    reply_markup=kb
                )

                logging.info(f"Отправлено напоминание о просрочке #{r.id}")

                # помечаем, что уведомили о просрочке, но статус не меняем
            except Exception as e:
                logging.error(f"Ошибка отправки просроченного напоминания #{r.id}: {e}")

def main():
    sched = AsyncIOScheduler()
    sched.add_job(remind_events, "interval", minutes=1)
    sched.add_job(auto_remind_overdue_tasks, "interval", minutes=30)  # раз в 30 минут просроченные задачи
    sched.start()
    logging.info("Scheduler успешно запущен.")
    asyncio.get_event_loop().run_forever()

if __name__ == "__main__":
    main()
