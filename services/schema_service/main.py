import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, String, Integer, Text, TIMESTAMP, func
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = (
    f"mysql+pymysql://{os.getenv('DB_USERNAME')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}/{os.getenv('DB_NAME')}"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()

class FieldDescription(Base):
    __tablename__ = 'field_descriptions'
    id = Column(Integer, primary_key=True, index=True)
    table_name = Column(String(255), nullable=False)
    field_name = Column(String(255), nullable=False)
    description = Column(Text)
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

Base.metadata.create_all(bind=engine)

app = FastAPI()

class FieldDescriptionSchema(BaseModel):
    table_name: str
    field_name: str
    description: str

@app.post("/describe-field/")
def describe_field(desc: FieldDescriptionSchema):
    db = SessionLocal()
    field_desc = db.query(FieldDescription).filter_by(
        table_name=desc.table_name,
        field_name=desc.field_name
    ).first()

    if field_desc:
        field_desc.description = desc.description
    else:
        field_desc = FieldDescription(**desc.dict())
        db.add(field_desc)

    db.commit()
    return {"status": "success", "description": desc.description}

@app.get("/describe-field/{table_name}/{field_name}")
def get_field_description(table_name: str, field_name: str):
    db = SessionLocal()
    desc = db.query(FieldDescription).filter_by(
        table_name=table_name,
        field_name=field_name
    ).first()
    if not desc:
        raise HTTPException(status_code=404, detail="Описание не найдено.")
    return desc
