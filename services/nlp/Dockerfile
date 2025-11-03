FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libc6-dev libpq-dev tesseract-ocr libtesseract-dev \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY services/nlp/requirements.txt ./services/nlp/requirements.txt
RUN pip install --no-cache-dir -r services/nlp/requirements.txt

COPY . .
WORKDIR /app/services/nlp
CMD ["python", "main.py"]
