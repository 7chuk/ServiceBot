# services/knowledge.py

from sqlalchemy.ext.asyncio import AsyncSession
from models.knowledge_base import KnowledgeBase

async def add_knowledge(session: AsyncSession, question: str, solution: str, tags: list[str], author_id: int):
    kb = KnowledgeBase(
        question=question,
        solution=solution,
        tags=tags,
        author_id=author_id
    )
    session.add(kb)
    await session.commit()
    return kb

async def search_knowledge(session: AsyncSession, query: str, tags: list[str] = None, limit: int = 3):
    q = session.query(KnowledgeBase)
    if tags:
        q = q.filter(KnowledgeBase.tags.overlap(tags))
    q = q.filter(KnowledgeBase.question.ilike(f"%{query}%"))
    return (await session.execute(q.limit(limit))).scalars().all()
