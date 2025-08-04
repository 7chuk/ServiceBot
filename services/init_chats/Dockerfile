FROM python:3.12-slim

# 1. Установи системные зависимости (особенно если нужен psycopg2, confluent-kafka и т.д.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . .

ENV PYTHONPATH=/app

WORKDIR /app/services/scheduler
RUN pip install --no-cache-dir -r requirements.txt

CMD ["python", "-m", "main"]
