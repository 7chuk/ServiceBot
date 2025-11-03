# services/nlp/ocr.py
from __future__ import annotations
import io
from typing import Optional
import httpx
import pytesseract
from PIL import Image
from pdfminer.high_level import extract_text as pdf_extract_text

async def fetch_file_bytes(file_url: str) -> Optional[bytes]:
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(file_url)
        if r.status_code == 200:
            return r.content
        return None

def ocr_image_bytes(data: bytes) -> str:
    img = Image.open(io.BytesIO(data))
    return pytesseract.image_to_string(img, lang="rus+eng")

def pdf_bytes_to_text(data: bytes) -> str:
    # pdfminer умеет из байтового объекта
    with io.BytesIO(data) as fp:
        return pdf_extract_text(fp) or ""
