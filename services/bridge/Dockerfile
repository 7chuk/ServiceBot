FROM python:3.12-slim

# Переменные окружения: отключаем буферизацию вывода и создание .pyc,
# а также задаём PYTHONPATH для всего проекта
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

# Устанавливаем системные зависимости, необходимые для сборки
# некоторых Python‑библиотек (psycopg2, confluent-kafka и т. п.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libc6-dev \
    libpq-dev \
    librdkafka-dev \
    && rm -rf /var/lib/apt/lists/*

# Создаем рабочую директорию проекта
WORKDIR /app

# Копируем файл зависимостей бота отдельно, чтобы слои Docker кешировались
COPY services/bridge/requirements.txt ./services/bridge/requirements.txt

# Устанавливаем зависимости Python без кэша
RUN pip install --no-cache-dir -r services/bridge/requirements.txt

# Копируем исходный код проекта в контейнер
COPY . .

# Переключаемся в директорию сервиса бота
WORKDIR /app/services/bridge

# Команда по умолчанию: запуск бота
CMD ["python", "-m", "main"]
