#middlewares/access.py

from aiogram import BaseMiddleware
from aiogram.types import Update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text as sql
from core.constants import BOT_ADMIN_ID

class AccessMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: Update, data: dict):
        u = getattr(event, "from_user", None)
        if not u:
            # сервисные апдейты пропускаем
            return await handler(event, data)

        # всегда пропускать админа
        if u.id == BOT_ADMIN_ID:
            return await handler(event, data)

        session: AsyncSession | None = data.get("session")
        if not isinstance(session, AsyncSession):
            if hasattr(event, "message"):
                await event.message.answer("⛔️ Доступ запрещён (нет соединения с БД).")
            return

        exists = (await session.execute(
            sql("SELECT 1 FROM users WHERE id=:uid"), {"uid": u.id}
        )).scalar()

        if not exists:
            if hasattr(event, "message"):
                await event.message.answer("⛔️ Доступ только для зарегистрированных пользователей.")
            return

        return await handler(event, data)
