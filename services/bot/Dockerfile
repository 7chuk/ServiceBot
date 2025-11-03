FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libc6-dev libpq-dev librdkafka-dev \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY services/bot/requirements.txt ./services/bot/requirements.txt
RUN pip install --no-cache-dir -r services/bot/requirements.txt

COPY . .
WORKDIR /app/services/bot
CMD ["python", "-m", "main"]
