# middlewares/db.py
from __future__ import annotations
from aiogram import BaseMiddleware
from typing import Callable, Any, Awaitable, Dict
from sqlalchemy.ext.asyncio import AsyncSession

class DbSessionMiddleware(BaseMiddleware):
    """
    Подкладывает AsyncSession в data['session'] для каждого апдейта.
    Важно: подключаем ЭТО middleware до AccessMiddleware, чтобы у того уже был session.
    """
    def __init__(self, session_factory):
        self.session_factory = session_factory

    async def __call__(
        self,
        handler: Callable[[Any, Dict[str, Any]], Awaitable[Any]],
        event: Any,
        data: Dict[str, Any],
    ) -> Any:
        async with self.session_factory() as session:  # type: AsyncSession
            data["session"] = session
            return await handler(event, data)
