# services/nlp/entities.py
from __future__ import annotations
import re
from typing import Iterable, Dict, Any

MUFTA_RE = re.compile(r"(?i)\bM(\d{1,3})\b")
DOC_RE = re.compile(r"(?i)\b(ИД|РД|ЛКС|КГС|МГГТ|ТУ|ОДН|ВК|ТК)\b")
DATE_RANGE_RE = re.compile(r"(?:(\d{1,2})\s*[–-]\s*(\d{1,2})\.(\d{1,2}))")  # 13–22.10
URL_RE = re.compile(r"https?://[^\s<>]+", re.IGNORECASE)

ADDR_RE = re.compile(r"(?i)\b(ул\.|улица|пр-кт|проспект|шоссе|ш\.)\s+[А-ЯA-Z0-9][^,;\n]*")
AVR_RE = re.compile(r"(?i)\b(АВР|авария|обрыв)\b")

def extract_entities(text: str) -> Dict[str, Any]:
    if not text:
        return {}
    muftas = [m.group(0).upper() for m in MUFTA_RE.finditer(text)]
    docs = [m.group(1).upper() for m in DOC_RE.finditer(text)]
    urls = list(URL_RE.findall(text))
    addrs = [m.group(0).strip() for m in ADDR_RE.finditer(text)]
    avr = bool(AVR_RE.search(text))
    ranges = []
    for m in DATE_RANGE_RE.finditer(text):
        d1, d2, mm = m.groups()
        ranges.append({"from_day": int(d1), "to_day": int(d2), "month": int(mm)})
    return {
        "muftas": muftas,
        "docs": docs,
        "urls": urls,
        "addresses": addrs,
        "date_ranges_rud": ranges,
        "avr": avr,
    }
