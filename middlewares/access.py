from aiogram import BaseMiddleware
from sqlalchemy import select
from core.constants import BOT_ADMIN_ID
from models.user import User
import logging

log = logging.getLogger("moscos.bot")

class AccessMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)
        if not user:
            return  # Не обрабатываем сервисные события

        # Пропускать только админа
        if user.id == BOT_ADMIN_ID:
            return await handler(event, data)

        session = data.get("session")
        if session is None:
            log.error("[AccessMiddleware] Нет сессии для проверки доступа!")
            if hasattr(event, "message"):
                await event.message.answer("⛔️ Доступ запрещён (ошибка проверки).")
            elif hasattr(event, "answer"):
                await event.answer("⛔️ Доступ запрещён (ошибка проверки).", show_alert=True)
            return

        # Проверяем пользователя по id
        q = await session.execute(select(User).where(User.user_id == user.id))
        user_row = q.scalar_one_or_none()
        if not user_row:
            if hasattr(event, "message"):
                await event.message.answer("⛔️ Доступ только для зарегистрированных пользователей.")
            elif hasattr(event, "answer"):
                await event.answer("⛔️ Доступ только для зарегистрированных пользователей.", show_alert=True)
            return

        # (Если понадобится проверка роли)
        # if user_row.role not in ("admin", "user"):
        #     if hasattr(event, "message"):
        #         await event.message.answer("⛔️ Недостаточно прав.")
        #     elif hasattr(event, "answer"):
        #         await event.answer("⛔️ Недостаточно прав.", show_alert=True)
        #     return

        return await handler(event, data)
