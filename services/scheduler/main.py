import asyncio
import logging
import signal
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import datetime as dt
from core.config import cfg

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
conf = cfg()

engine = create_engine(conf["db_url"], future=True)
Session = sessionmaker(engine, expire_on_commit=False)
bot = Bot(token=conf["telegram"]["token"])

def build_keyboard(task_id):
    """Формирует инлайн-клавиатуру для статуса задачи."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Выполнено", callback_data=f"done:{task_id}"),
            InlineKeyboardButton(text="❌ Не выполнено", callback_data=f"fail:{task_id}")
        ]
    ])

def build_mention(assignee_id):
    """Генерирует упоминание исполнителя."""
    return f"<a href='tg://user?id={assignee_id}'>исполнитель</a>" if assignee_id else ""

async def remind_events():
    now = dt.datetime.now(dt.UTC)
    logging.info("Проверка задач для напоминаний: %s", now.isoformat())

    with Session() as s:
        rows = s.execute(text("""
            SELECT id, description, assignee_id, chat_id, remind_at
            FROM events
            WHERE status = 'active'
              AND remind_at IS NOT NULL
              AND remind_at <= :now
        """), {"now": now}).all()

        logging.info("Найдено напоминаний: %d", len(rows))

        for r in rows:
            try:
                kb = build_keyboard(r.id)
                mention = build_mention(r.assignee_id)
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

                # Помечаем задачу как "notified"
                s.execute(text("UPDATE events SET status='notified' WHERE id=:id"), {"id": r.id})

            except Exception as e:
                logging.error(f"Ошибка отправки напоминания #{r.id}: {e}")

        s.commit()

async def auto_remind_overdue_tasks():
    now = dt.datetime.now(dt.UTC)
    logging.info("Проверка просроченных задач: %s", now.isoformat())

    with Session() as s:
        rows = s.execute(text("""
            SELECT id, description, assignee_id, chat_id, remind_at
            FROM events
            WHERE status = 'active'
              AND remind_at IS NOT NULL
              AND remind_at < :now - interval '1 hour'
        """), {"now": now}).all()

        for r in rows:
            try:
                kb = build_keyboard(r.id)
                mention = build_mention(r.assignee_id)
                text_msg = (
                    f"⚠️ Задача просрочена более часа: <b>{r.description}</b>\n"
                    f"{mention}\n"
                    f"Дедлайн был: {r.remind_at.strftime('%d.%m %H:%M UTC')}"
                )

                await bot.send_message(
                    chat_id=r.chat_id,
                    text=text_msg,
                    parse_mode="HTML",
                    reply_markup=kb
                )
                logging.info(f"Отправлено напоминание о просрочке #{r.id}")

                # Статус не меняем — только напоминание!

            except Exception as e:
                logging.error(f"Ошибка отправки просроченного напоминания #{r.id}: {e}")

async def shutdown(scheduler):
    """Очищает ресурсы и завершает работу при SIGTERM/SIGINT."""
    logging.info("Остановка планировщика и закрытие бота...")
    scheduler.shutdown(wait=False)
    await bot.session.close()
    logging.info("Scheduler завершён. Bot session закрыта.")
    loop = asyncio.get_running_loop()
    loop.stop()

def main():
    loop = asyncio.get_event_loop()
    scheduler = AsyncIOScheduler(event_loop=loop)
    scheduler.add_job(remind_events, "interval", minutes=1)
    scheduler.add_job(auto_remind_overdue_tasks, "interval", minutes=30)
    scheduler.start()
    logging.info("Scheduler успешно запущен. Готов к работе!")

    # Graceful shutdown
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(shutdown(scheduler)))

    try:
        loop.run_forever()
    finally:
        loop.close()
        logging.info("Event loop закрыт.")

if __name__ == "__main__":
    main()
