# core/logger.py
import logging
from logging.handlers import RotatingFileHandler
import os
import sys
import json

def _json_formatter(record: logging.LogRecord) -> str:
    payload = {
        "ts": record.asctime if hasattr(record, "asctime") else None,
        "level": record.levelname,
        "name": record.name,
        "msg": record.getMessage(),
    }
    return json.dumps(payload, ensure_ascii=False)

def setup_logger(name: str, log_file: str = "app.log", level=logging.INFO):
    logger = logging.getLogger(name)
    logger.setLevel(level)
    if logger.handlers:
        return logger

    json_logs = os.getenv("JSON_LOGS", "false").lower() in {"1","true","yes"}

    if json_logs:
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setFormatter(fmt)
        logger.addHandler(stream_handler)
    else:
        fmt = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler = RotatingFileHandler(log_file, maxBytes=5*1024*1024, backupCount=5)
        file_handler.setFormatter(fmt)
        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setFormatter(fmt)
        logger.addHandler(file_handler)
        logger.addHandler(stream_handler)
    return logger
