FROM python:3.12-slim

WORKDIR /app
COPY . .

ENV PYTHONPATH=/app

WORKDIR /app/services/task_manager
RUN pip install --no-cache-dir -r requirements.txt

CMD ["python", "-m", "main"]
