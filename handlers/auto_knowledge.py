# handlers/auto_knowledge.py
from __future__ import annotations
from aiogram import Router, types
from sqlalchemy.ext.asyncio import AsyncSession
from services.knowledge import search_knowledge

router = Router()

@router.message()
async def suggest_knowledge(m: types.Message, session: AsyncSession):
    text = (m.text or m.caption or "").strip()
    if len(text) < 12:
        return
    found = await search_knowledge(session, text)
    if not found:
        return
    parts = []
    for kb in found[:3]:
        parts.append(f"💡 <b>{kb.question}</b>\n{kb.solution}")
    await m.reply(
        "Нашлось в базе знаний:\n\n" + "\n\n".join(parts),
        parse_mode="HTML",
        disable_web_page_preview=True,
    )
