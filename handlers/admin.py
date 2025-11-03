# handlers/admin.py
from __future__ import annotations

import re
from functools import wraps
import html as _html

from aiogram import Router, types
from aiogram.filters import Command
from sqlalchemy import text as sql
from sqlalchemy.ext.asyncio import AsyncSession
from core.constants import BOT_ADMIN_ID
from core.config import cfg

router = Router(name="admin")
CONF = cfg()

def admin_only(func):
    @wraps(func)
    async def wrapper(m: types.Message, *args, **kwargs):
        if not m.from_user or m.from_user.id != BOT_ADMIN_ID:
            return await m.reply("⛔️ Только админ может выполнять эту команду.")
        return await func(m, *args, **kwargs)
    return wrapper

# ───────────────────────────── Справка ───────────────────────────── #

@router.message(Command("adminhelp"))
@admin_only
async def cmd_adminhelp(m: types.Message):
    cmds = [
        "Пользователи:",
        "/adduser <id>",
        "/deluser <id>",
        "/listusers",
        "",
        "Чаты:",
        "/addchat <id> \"<title>\" <profile> \"<description?>\"",
        "/setchatdesc <id> \"<description>\"",
        "/delchat <id>",
        "/listchats",
        "",
        "Форум-темы (topics):",
        "/topic_map",
        "/topic_link <category> <thread_id>",
        "/topic_rescan    — привязать текущий тред",
        "/topic_desc \"<description>\"   — для текущего треда",
        "/topic_desc <thread_id> \"<description>\"",
        "",
        "/algo — алгоритм работы бота",
    ]
    await m.reply("Админ-команды:\n" + "\n".join(cmds))

BOT_ALGO = (
    "<b>MOSCOS AI bot</b> — ассистент:\n"
    "1️⃣ Извлекает поручения/риски/решения из сообщений и вложений (OCR).\n"
    "2️⃣ Формирует задачи, закупки, согласования, окна доступа и логистику.\n"
    "3️⃣ Ведёт диалоги по обращениям, хранит сессии по сотруднику/треду.\n"
    "4️⃣ Назначает исполнителей/дедлайны (подсказывает, если не указаны).\n"
    "5️⃣ Публикует короткие сводки и план-факт в треде проекта.\n"
)

@router.message(Command("algo"))
@admin_only
async def cmd_algo(m: types.Message):
    await m.reply(BOT_ALGO, parse_mode="HTML")

# ───────────────────────────── Пользователи ───────────────────────────── #

@router.message(Command("adduser"))
@admin_only
async def cmd_adduser(m: types.Message, session: AsyncSession):
    args = (m.text or "").split()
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
    args = (m.text or "").split()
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

# ───────────────────────────── Чаты ───────────────────────────── #

_ADDCHAT_RE = re.compile(r'^/addchat\s+(-?\d+)\s+"([^"]+)"\s+(\S+)(?:\s+"([^"]+)")?\s*$', re.S)

@router.message(Command("addchat"))
@admin_only
async def cmd_addchat(m: types.Message, session: AsyncSession):
    """
    /addchat <id> "<title>" <profile> "<description?>"
    Совместимость: /addchat <id> <title> <profile>
    """
    txt = (m.text or "").strip()
    mo = _ADDCHAT_RE.match(txt)
    if mo:
        chat_id = int(mo.group(1))
        title = mo.group(2).strip()
        profile = mo.group(3).strip()
        description = (mo.group(4) or "").strip()
    else:
        # Fallback совместимости
        parts = txt.split(maxsplit=3)
        if len(parts) < 4:
            return await m.reply('Пример: /addchat -1001234567890 "Название" profile "Обсуждаем проектирование"')
        try:
            chat_id = int(parts[1]); title = parts[2]; profile = parts[3]; description = ""
        except Exception:
            return await m.reply('Пример: /addchat -1001234567890 "Название" profile "Обсуждаем проектирование"')

    await session.execute(sql(
        "INSERT INTO chats (id, title, profile, description) VALUES (:id,:t,:p,:d) "
        "ON CONFLICT (id) DO UPDATE SET title=EXCLUDED.title, profile=EXCLUDED.profile, "
        "description=COALESCE(NULLIF(EXCLUDED.description,''), chats.description)"
    ), {"id": chat_id, "t": title, "p": profile, "d": description})
    await session.commit()
    desc = f' — <i>{_html.escape(description)}</i>' if description else ""
    await m.reply(f"✅ Чат {chat_id} добавлен/обновлён: <b>{_html.escape(title)}</b> [{_html.escape(profile)}]{desc}", parse_mode="HTML")

@router.message(Command("setchatdesc"))
@admin_only
async def cmd_setchatdesc(m: types.Message, session: AsyncSession):
    """
    /setchatdesc <id> "<description>"
    """
    txt = (m.text or "").strip()
    mo = re.match(r'^/setchatdesc\s+(-?\d+)\s+"([^"]+)"\s*$', txt, re.S)
    if mo:
        chat_id = int(mo.group(1))
        description = mo.group(2).strip()
    else:
        parts = txt.split(maxsplit=2)
        if len(parts) < 3:
            return await m.reply('Пример: /setchatdesc -1001234567890 "Обсуждаем проектирование"')
        try:
            chat_id = int(parts[1]); description = parts[2].strip('" ')
        except ValueError:
            return await m.reply("chat_id должен быть числом.")
    await session.execute(sql("UPDATE chats SET description=:d WHERE id=:id"), {"d": description, "id": chat_id})
    await session.commit()
    await m.reply(f"✅ Описание для чата <code>{chat_id}</code> обновлено.", parse_mode="HTML")

@router.message(Command("delchat"))
@admin_only
async def cmd_delchat(m: types.Message, session: AsyncSession):
    args = (m.text or "").split()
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
    rows = (await session.execute(sql("SELECT id, title, profile, COALESCE(description,'') FROM chats ORDER BY id"))).fetchall()
    if not rows:
        return await m.reply("Нет чатов в базе.")
    lines = []
    for cid, title, profile, desc in rows:
        line = f"<code>{cid}</code> | <b>{_html.escape(title or '')}</b> [{_html.escape(profile or '')}]"
        if desc:
            line += f" — <i>{_html.escape(desc)}</i>"
        lines.append(line)
    await m.reply("Список чатов:\n" + "\n".join(lines), parse_mode="HTML")

# ───────────────────────────── Топики ───────────────────────────── #

@router.message(Command("topic_map"))
@admin_only
async def cmd_topic_map(m: types.Message, session: AsyncSession):
    rows = (await session.execute(sql("""
        SELECT category_key, thread_id, name, status, COALESCE(description,'')
          FROM tg_topics
         WHERE target_chat_id=:cid
         ORDER BY category_key NULLS FIRST, thread_id
    """), {"cid": CONF.telegram.hub_chat_id})).fetchall()
    if not rows:
        return await m.reply("Карта тем пуста.")
    lines = ["Карта тем:"]
    for (cat, tid, name, st, desc) in rows:
        extra = f" — <i>{_html.escape(desc)}</i>" if desc else ""
        lines.append(f"— <b>{_html.escape(cat or '-')}</b> → <code>{tid}</code> ({_html.escape(name or '')}) [{st}]{extra}")
    await m.reply("\n".join(lines), parse_mode="HTML")

@router.message(Command("topic_link"))
@admin_only
async def cmd_topic_link(m: types.Message, session: AsyncSession):
    parts = (m.text or "").split(maxsplit=2)
    if len(parts) != 3:
        return await m.reply("Пример: /topic_link approvals 12345")
    category, tid_s = parts[1], parts[2]
    try:
        tid = int(tid_s)
    except ValueError:
        return await m.reply("thread_id должен быть числом.")
    await session.execute(sql("""
        INSERT INTO tg_topics(target_chat_id, thread_id, name, category_key, status, description)
        VALUES (:cid,:tid,'',:cat,'active','')
        ON CONFLICT (target_chat_id, thread_id)
        DO UPDATE SET category_key=:cat, status='active'
    """), {"cid": CONF.telegram.hub_chat_id, "tid": tid, "cat": category})
    await session.commit()
    await m.reply(f"✅ Категория <b>{_html.escape(category)}</b> привязана к треду <code>{tid}</code>.", parse_mode="HTML")

@router.message(Command("topic_rescan"))
@admin_only
async def cmd_topic_rescan(m: types.Message, session: AsyncSession):
    tid = getattr(m, "message_thread_id", None)
    if not tid:
        return await m.reply("Команда должна запускаться в треде форума.")
    await session.execute(sql("""
        INSERT INTO tg_topics(target_chat_id, thread_id, name, status, description)
        VALUES (:cid,:tid,'','active','')
        ON CONFLICT (target_chat_id, thread_id) DO UPDATE SET status='active'
    """), {"cid": CONF.telegram.hub_chat_id, "tid": tid})
    await session.commit()
    await m.reply(f"✅ Тред <code>{tid}</code> принят.", parse_mode="HTML")

@router.message(Command("topic_desc"))
@admin_only
async def cmd_topic_desc(m: types.Message, session: AsyncSession):
    """
    /topic_desc "<description>"           — для текущего треда
    /topic_desc <thread_id> "<description>"
    """
    txt = (m.text or "").strip()
    mo = re.match(r'^/topic_desc\s+(-?\d+)\s+"([^"]+)"\s*$', txt, re.S)
    if mo:
        tid = int(mo.group(1)); description = mo.group(2).strip()
    else:
        mo2 = re.match(r'^/topic_desc\s+"([^"]+)"\s*$', txt, re.S)
        if not mo2:
            return await m.reply('Примеры:\n• /topic_desc "Обсуждаем проектирование"\n• /topic_desc 12345 "Обсуждаем СМР"')
        tid = getattr(m, "message_thread_id", None)
        if not tid:
            return await m.reply("Нужно либо указать thread_id, либо вызывать из треда форума.")
        description = mo2.group(1).strip()

    await session.execute(sql("""
        INSERT INTO tg_topics(target_chat_id, thread_id, name, status, description)
        VALUES (:cid,:tid,'','active',:d)
        ON CONFLICT (target_chat_id, thread_id)
        DO UPDATE SET description=:d
    """), {"cid": CONF.telegram.hub_chat_id, "tid": tid, "d": description})
    await session.commit()
    await m.reply(f"✅ Описание для треда <code>{tid}</code> обновлено: <i>{_html.escape(description)}</i>", parse_mode="HTML")
