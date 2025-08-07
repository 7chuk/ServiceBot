FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app

WORKDIR /app

# Сначала зависимости — лучше кэшируется
COPY services/bot/requirements.txt services/bot/requirements.txt
RUN pip install --upgrade pip setuptools wheel \
 && pip install --no-cache-dir -r services/bot/requirements.txt

# Копируем код (минимально нужное)
COPY core/ /app/core/
COPY services/bot/ /app/services/bot/

WORKDIR /app/services/bot
CMD ["python", "-m", "main"]
