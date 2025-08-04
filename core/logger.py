# core/logger.py

import logging
from logging.handlers import RotatingFileHandler
import sys

def setup_logger(name: str, log_file: str = "app.log", level=logging.INFO):
    """Настраивает логгер с выводом в файл и stdout."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Проверяем, не добавлены ли уже обработчики
    if not logger.handlers:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        file_handler = RotatingFileHandler(log_file, maxBytes=5 * 1024 * 1024, backupCount=5)
        file_handler.setFormatter(formatter)

        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(stream_handler)

    return logger
