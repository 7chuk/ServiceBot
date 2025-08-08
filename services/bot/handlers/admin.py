# services/bot/handlers/admin.py

from __future__ import annotations
from functools import wraps
import html as _html

from aiogram import Router, types
from aiogram.filters import Command
from sqlalchemy import text as sql
from sqlalchemy.ext.asyncio import AsyncSession
from core.constants import BOT_ADMIN_ID

router = Router(name="admin")

def admin_only(func):
    @wraps(func)
    async def wrapper(m: types.Message, *args, **kwargs):
        if m.from_user.id != BOT_ADMIN_ID:
            return await m.reply("⛔️ Только админ может выполнять эту команду.")
        return await func(m, *args, **kwargs)
    return wrapper

@router.message(Command("adminhelp"))
@admin_only
async def cmd_adminhelp(m: types.Message):
    cmds = [
        "/adduser <id> — добавить пользователя",
        "/deluser <id> — удалить пользователя",
        "/listusers — все пользователи",
        "/addchat <id> <title> <profile> — добавить чат",
        "/delchat <id> — удалить чат",
        "/listchats — все чаты",
        "/algo — алгоритм работы бота",
    ]
    await m.reply("Админ-команды:\n" + "\n".join(cmds))

BOT_ALGO = (
    "<b>StalnoyKodBot</b> — AI-помощник, который:\n"
    "1️⃣ Анализирует обычную речь, автоматически фиксирует поручения и задачи.\n"
    "2️⃣ Назначает исполнителей и дедлайны (если не найдено — спрашивает).\n"
    "3️⃣ Контролирует статусы задач (готово/не сделано).\n"
    "4️⃣ Сам напоминает про дедлайны.\n"
    "5️⃣ Показывает актуальные и завершённые задачи по команде.\n"
    "6️⃣ Даёт аналитику по загрузке, исполнителям и просрочкам.\n"
    "7️⃣ Позволяет админам управлять чатами и пользователями через команды.\n"
)

@router.message(Command("algo"))
@admin_only
async def cmd_algo(m: types.Message):
    await m.reply(BOT_ALGO, parse_mode="HTML")

# ---------- USERS ----------
@router.message(Command("adduser"))
@admin_only
async def cmd_adduser(m: types.Message, session: AsyncSession):
    args = m.text.split()
    if len(args) != 2 or not args[1].isdigit():
        return await m.reply("Пример: /adduser 123456789")
    user_id = int(args[1])
    exists = (await session.execute(sql("SELECT 1 FROM users WHERE id=:uid"), {"uid": user_id})).scalar()
    if exists:
        return await m.reply("Пользователь уже есть в базе.")
    await session.execute(sql("INSERT INTO users (id) VALUES (:uid) ON CONFLICT DO NOTHING"), {"uid": user_id})
    await session.commit()
    await m.reply(f"✅ Пользователь {user_id} добавлен.")

@router.message(Command("deluser"))
@admin_only
async def cmd_deluser(m: types.Message, session: AsyncSession):
    args = m.text.split()
    if len(args) != 2 or not args[1].isdigit():
        return await m.reply("Пример: /deluser 123456789")
    user_id = int(args[1])
    res = await session.execute(sql("DELETE FROM users WHERE id=:uid RETURNING id"), {"uid": user_id})
    await session.commit()
    if res.rowcount:
        await m.reply(f"✅ Пользователь {user_id} удалён.")
    else:
        await m.reply("Пользователь не найден.")

@router.message(Command("listusers"))
@admin_only
async def cmd_listusers(m: types.Message, session: AsyncSession):
    rows = (await session.execute(sql("SELECT id FROM users ORDER BY id"))).fetchall()
    if not rows:
        return await m.reply("Нет пользователей в базе.")
    txt = "Пользователи:\n" + "\n".join(f"<code>{uid}</code>" for (uid,) in rows)
    await m.reply(txt, parse_mode="HTML")

# ---------- CHATS ----------
@router.message(Command("addchat"))
@admin_only
async def cmd_addchat(m: types.Message, session: AsyncSession):
    # Пример: /addchat -1001234567890 "Название чата" profile
    try:
        _, chat_id_s, title_raw, profile = m.text.split(maxsplit=3)
        chat_id = int(chat_id_s)
        title = title_raw.strip("'").strip('"')
    except Exception:
        return await m.reply("Пример: /addchat -1001234567890 \"Название чата\" profile")

    await session.execute(sql(
        "INSERT INTO chats (id, title, profile) VALUES (:id, :t, :p) "
        "ON CONFLICT (id) DO UPDATE SET title=EXCLUDED.title, profile=EXCLUDED.profile"
    ), {"id": chat_id, "t": title, "p": profile})
    await session.commit()
    await m.reply(f"✅ Чат {chat_id} добавлен/обновлён: {_html.escape(title)} [{_html.escape(profile)}]")

@router.message(Command("delchat"))
@admin_only
async def cmd_delchat(m: types.Message, session: AsyncSession):
    args = m.text.split()
    if len(args) != 2:
        return await m.reply("Пример: /delchat -1001234567890")
    try:
        chat_id = int(args[1])
    except ValueError:
        return await m.reply("chat_id должен быть числом.")
    res = await session.execute(sql("DELETE FROM chats WHERE id=:cid RETURNING id"), {"cid": chat_id})
    await session.commit()
    if res.rowcount:
        await m.reply(f"✅ Чат {chat_id} удалён.")
    else:
        await m.reply("Чат не найден.")

@router.message(Command("listchats"))
@admin_only
async def cmd_listchats(m: types.Message, session: AsyncSession):
    rows = (await session.execute(sql("SELECT id, title, profile FROM chats ORDER BY id"))).fetchall()
    if not rows:
        return await m.reply("Нет чатов в базе.")
    lines = [f"<code>{cid}</code> | <b>{_html.escape(title or '')}</b> [{_html.escape(profile or '')}]" for cid, title, profile in rows]
    await m.reply("Список чатов:\n" + "\n".join(lines), parse_mode="HTML")
