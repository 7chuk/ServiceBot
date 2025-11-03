# middlewares/access.py
from __future__ import annotations
from aiogram import BaseMiddleware
from aiogram.types import Update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text as sql
from core.constants import BOT_ADMIN_ID
from core.config import cfg

CONF = cfg()

class AccessMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: Update, data: dict):
        u = getattr(event, "from_user", None)
        chat = getattr(event, "chat", None)
        if not u:
            return await handler(event, data)

        if u.id == BOT_ADMIN_ID:
            return await handler(event, data)

        allowed_chats = set(CONF.telegram.inbound_chats + [CONF.telegram.hub_chat_id])
        if chat and chat.id not in allowed_chats:
            msg = getattr(event, "message", None)
            if msg:
                await msg.answer("⛔️ Этот чат не подключён к боту. Добавьте через /addchat.")
            return

        session: AsyncSession | None = data.get("session")
        if not isinstance(session, AsyncSession):
            msg = getattr(event, "message", None)
            if msg:
                await msg.answer("⛔️ Нет соединения с БД. Повторите позже.")
            return

        exists = (await session.execute(sql("SELECT 1 FROM users WHERE id=:uid"), {"uid": u.id})).scalar()
        if not exists:
            msg = getattr(event, "message", None)
            if msg:
                await msg.answer("⛔️ Доступ только для зарегистрированных пользователей. Админ: /adduser <id>.")
            return

        return await handler(event, data)
