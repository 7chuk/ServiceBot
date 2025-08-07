# models/user.py

from sqlalchemy import Column, BigInteger, String, DateTime, func
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    user_id = Column(BigInteger, primary_key=True)
    username = Column(String)
    full_name = Column(String)
    registered_at = Column(DateTime(timezone=True), default=func.now())
