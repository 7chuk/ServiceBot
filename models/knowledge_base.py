# models/knowledge_base.py

from sqlalchemy import Column, Integer, BigInteger, Text, ARRAY, TIMESTAMP, func
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class KnowledgeBase(Base):
    __tablename__ = "knowledge_base"

    id = Column(Integer, primary_key=True)
    question = Column(Text, nullable=False)
    solution = Column(Text, nullable=False)
    tags = Column(ARRAY(Text))
    author_id = Column(BigInteger)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
