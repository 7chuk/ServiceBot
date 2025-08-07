from aiogram import Router, types
from aiogram.filters import Command
from core.constants import BOT_ADMIN_ID
from sqlalchemy import text as sql
from services.bot.main import db  # если db() определена там

router = Router()

def admin_only(func):
    async def wrapper(m: types.Message, *args, **kwargs):
        if m.from_user.id != BOT_ADMIN_ID:
            return await m.reply("⛔️ Только админ может выполнять эту команду.")
        return await func(m, *args, **kwargs)
    return wrapper

# 1. Добавить пользователя
@router.message(Command("adduser"))
@admin_only
async def cmd_adduser(m: types.Message):
    args = m.text.split()
    if len(args) != 2 or not args[1].isdigit():
        return await m.reply("Пример: /adduser 123456789")
    user_id = int(args[1])
    async with db() as s:
        exists = (await s.execute(sql("SELECT 1 FROM users WHERE id=:uid"), {"uid": user_id})).scalar()
        if exists:
            return await m.reply("Пользователь уже есть в базе.")
        await s.execute(sql("INSERT INTO users (id) VALUES (:uid) ON CONFLICT DO NOTHING"), {"uid": user_id})
        await s.commit()
    await m.reply(f"✅ Пользователь {user_id} добавлен.")

# 2. Добавить чат
@router.message(Command("addchat"))
@admin_only
async def cmd_addchat(m: types.Message):
    args = m.text.split(maxsplit=3)
    if len(args) < 4:
        return await m.reply("Пример: /addchat -1001234567890 'Название чата' profile")
    try:
        chat_id = int(args[1])
        title = args[2].strip('"').strip("'")
        profile = args[3]
    except Exception:
        return await m.reply("Ошибка разбора аргументов.")
    async with db() as s:
        await s.execute(sql("INSERT INTO chats (id, title, profile) VALUES (:id, '', '') ON CONFLICT (id) DO NOTHING"), {"id": chat_id})
        await s.execute(sql("UPDATE chats SET title = :title WHERE id = :id"), {"title": title, "id": chat_id})
        await s.execute(sql("UPDATE chats SET profile = :profile WHERE id = :id"), {"profile": profile, "id": chat_id})
        await s.commit()
    await m.reply(f"✅ Чат {chat_id} добавлен/обновлен: {title} [{profile}]")

# 3. Показать все чаты
@router.message(Command("listchats"))
@admin_only
async def cmd_listchats(m: types.Message):
    async with db() as s:
        result = await s.execute(sql("SELECT id, title, profile FROM chats ORDER BY id"))
        chats = result.fetchall()
    if not chats:
        return await m.reply("Нет чатов в базе.")
    text = "Список чатов:\n" + "\n".join([f"<code>{c.id}</code> | <b>{c.title}</b> [{c.profile}]" for c in chats])
    await m.reply(text, parse_mode="HTML")

# 4. Показать всех пользователей
@router.message(Command("listusers"))
@admin_only
async def cmd_listusers(m: types.Message):
    async with db() as s:
        result = await s.execute(sql("SELECT id FROM users ORDER BY id"))
        users = result.fetchall()
    if not users:
        return await m.reply("Нет пользователей в базе.")
    text = "Пользователи:\n" + "\n".join([f"<code>{u.id}</code>" for u in users])
    await m.reply(text, parse_mode="HTML")

# 5. Удалить пользователя
@router.message(Command("deluser"))
@admin_only
async def cmd_deluser(m: types.Message):
    args = m.text.split()
    if len(args) != 2 or not args[1].isdigit():
        return await m.reply("Пример: /deluser 123456789")
    user_id = int(args[1])
    async with db() as s:
        result = await s.execute(sql("DELETE FROM users WHERE id = :uid RETURNING id"), {"uid": user_id})
        await s.commit()
        if not result.rowcount:
            return await m.reply("Пользователь не найден.")
    await m.reply(f"✅ Пользователь {user_id} удалён.")

# 6. Удалить чат
@router.message(Command("delchat"))
@admin_only
async def cmd_delchat(m: types.Message):
    args = m.text.split()
    if len(args) != 2:
        return await m.reply("Пример: /delchat -1001234567890")
    try:
        chat_id = int(args[1])
    except ValueError:
        return await m.reply("chat_id должен быть числом.")
    async with db() as s:
        result = await s.execute(sql("DELETE FROM chats WHERE id = :cid RETURNING id"), {"cid": chat_id})
        await s.commit()
        if not result.rowcount:
            return await m.reply("Чат не найден.")
    await m.reply(f"✅ Чат {chat_id} удалён.")

# 7. Показать алгоритм работы/описание бота (выводит инструкцию)
BOT_ALGO = """
<b>StalnoyKodBot</b> — AI‑помощник, который:
1️⃣ Анализирует обычную речь, автоматически фиксирует поручения и задачи.
2️⃣ Назначает исполнителей и дедлайны (если не найдено — спрашивает).
3️⃣ Контролирует статусы задач (готово/не сделано).
4️⃣ Сам напоминает про дедлайны.
5️⃣ Показывает актуальные и завершённые задачи по команде.
6️⃣ Даёт аналитику по загрузке, исполнителям и просрочкам.
7️⃣ Позволяет админам управлять чатами и пользователями через команды /addchat, /adduser, /listchats и др.
"""

@router.message(Command("algo"))
@admin_only
async def cmd_algo(m: types.Message):
    await m.reply(BOT_ALGO, parse_mode="HTML")

# 8. Вывести список всех доступных админ-команд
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
        "/adminhelp — список админ-команд"
    ]
    await m.reply("Админ‑команды:\n" + "\n".join(cmds))

