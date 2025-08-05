from aiogram import BaseMiddleware
from aiogram.types import Update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from core.constants import BOT_ADMIN_ID
from models.user import User

class AccessMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: Update, data: dict):
        user = event.from_user
        if not user:
            return  # Не обрабатываем сервисные события

        # Всегда пропускать администратора
        if user.id == BOT_ADMIN_ID:
            return await handler(event, data)

        # Проверка доступа через БД
        session = data.get("session")  # ожидаем AsyncSession под ключом 'session'
        if not isinstance(session, AsyncSession):
            if hasattr(event, "message"):
                await event.message.answer("⛔️ Доступ запрещён (ошибка проверки).")
            return

        q = await session.execute(
            select(1).where(User.user_id == user.id)
        )
        exists = q.scalar()
        if not exists:
            if hasattr(event, "message"):
                await event.message.answer("⛔️ Доступ только для зарегистрированных пользователей.")
            return
        return await handler(event, data)
