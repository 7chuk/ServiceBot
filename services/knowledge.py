# services/knowledge.py
from __future__ import annotations
from typing import Sequence

from sqlalchemy import select, or_, text
from sqlalchemy.ext.asyncio import AsyncSession
from models.knowledge_base import KnowledgeBase

async def add_knowledge(session: AsyncSession, question: str, solution: str, tags: list[str], author_id: int):
    kb = KnowledgeBase(question=question, solution=solution, tags=tags, author_id=author_id)
    session.add(kb)
    await session.commit()
    await session.refresh(kb)
    return kb

async def search_knowledge(session: AsyncSession, query: str, tags: list[str] | None = None, limit: int = 3) -> Sequence[KnowledgeBase]:
    try:
        rows = await session.execute(
            text("SELECT id, question, solution FROM kb_search(:q, :lim)"),
            {"q": query, "lim": limit},
        )
        ids = [r[0] for r in rows.fetchall()]
        if ids:
            res = await session.execute(select(KnowledgeBase).where(KnowledgeBase.id.in_(ids)))
            return list(res.scalars())
    except Exception:
        pass
    stmt = select(KnowledgeBase).where(
        or_(
            KnowledgeBase.question.ilike(f"%{query}%"),
            KnowledgeBase.solution.ilike(f"%{query}%"),
        )
    )
    if tags:
        stmt = stmt.where(KnowledgeBase.tags.op("&&")(tags))
    stmt = stmt.limit(limit)
    res = await session.execute(stmt)
    return list(res.scalars())
