FROM python:3.12-slim

WORKDIR /app

# Копируем и устанавливаем зависимости
COPY services/nlp/requirements.txt ./services/nlp/requirements.txt
RUN pip install --no-cache-dir -r services/nlp/requirements.txt

# Копируем исходники
COPY . .

# Устанавливаем PYTHONPATH
ENV PYTHONPATH=/app

# Устанавливаем рабочую директорию для запуска
WORKDIR /app/services/nlp

# Запускаем сервис
CMD ["python", "main.py"]
