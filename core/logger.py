# core/logger.py
"""
Мини‑обёртка над стандартным logging.

• Функция `setup_logger(name)` возвращает именованный логгер и настраивает
  формат только при первом вызове.
• Также оставляем алиас `get_logger` — чтобы старый код не падал.
"""

import logging
import sys
from typing import Final, Optional

_LOG_FORMAT: Final = (
    "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d — %(message)s"
)
_DEFAULT_LEVEL: Final = logging.INFO
_CONFIGURED = False


def _configure_root() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT))
    logging.basicConfig(
        level=_DEFAULT_LEVEL,
        handlers=[handler],
        force=True,          # переопределяем предыдущее (если было)
    )
    _CONFIGURED = True


def setup_logger(name: Optional[str] = None) -> logging.Logger:
    _configure_root()
    return logging.getLogger(name or "MOSCOS")


# устаревший алиас — но пусть будет, чтобы ничего не ломалось
get_logger = setup_logger  # type: ignore
