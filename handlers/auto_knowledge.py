# handlers/auto_knowledge.py

from aiogram import Router, types, F
from services.knowledge import search_knowledge
from sqlalchemy.ext.asyncio import AsyncSession

router = Router()

@router.message()
async def suggest_knowledge(m: types.Message, session: AsyncSession):
    text = m.text.lower()
    # Примитивный поиск — ищем по части текста
    found = await search_knowledge(session, text)
    if found:
        solutions = "\n\n".join(
            f"💡 <b>{kb.question}</b>\n{kb.solution}" for kb in found
        )
        await m.reply(f"Найдено решение из базы знаний:\n\n{solutions}", parse_mode="HTML")
