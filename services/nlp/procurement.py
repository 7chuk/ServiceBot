# services/nlp/procurement.py
from __future__ import annotations
import re
from typing import List, Dict, Any

URL_RE = re.compile(r"https?://[^\s<>]+", re.IGNORECASE)
QTY_RE = re.compile(r"(?i)\b(\d+(?:[.,]\d+)?)\s*(шт|упак|уп|м3|м²|м|кг|т|л)\b")

def parse_positions(text: str) -> List[Dict[str, Any]]:
    if not text:
        return []
    urls = URL_RE.findall(text)
    positions: List[Dict[str, Any]] = []
    # Простая эвристика: каждая строка/URL + ближайшее количество
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for line in lines:
        url = None
        for u in urls:
            if u in line:
                url = u; break
        m = QTY_RE.search(line)
        qty, unit = (float(m.group(1).replace(",", ".")), m.group(2)) if m else (None, None)
        if url or m:
            positions.append({"name": line[:120], "url": url, "qty": qty, "unit": unit})
    # Если вообще нет строк — генерим позиции по URL
    if not positions and urls:
        for u in urls:
            positions.append({"name": "позиция по ссылке", "url": u, "qty": None, "unit": None})
    return positions
