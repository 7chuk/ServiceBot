FROM python:3.12-slim

# 1. Установи системные зависимости (особенно если нужен psycopg2, confluent-kafka и т.д.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 2. Копируем только requirements — чтобы кешировать deps при изменении кода
COPY requirements.txt /app/requirements.txt

WORKDIR /app
RUN pip install --no-cache-dir -r requirements.txt

# 3. Копируем весь проект
COPY . /app

# 4. Для корректного импорта
ENV PYTHONPATH=/app

# 5. Рабочая директория для сервиса
WORKDIR /app/services/init_chats

# 6. Запуск через python -m main (или другой стартовый модуль)
CMD ["python", "-m", "main"]
