# MOSCOS service bot 🐙

Версия: **1.3** *(2025-07-27)*

## Описание проекта

Микросервисный стек на основе Telegram, Kafka и PostgreSQL для автоматического выделения и контроля задач в корпоративном чате с интеграцией OpenAI LLM.
Проект полностью перешёл на PostgreSQL, что упростило развёртывание и сопровождение.

## Основные компоненты

* Python 3.12
* Docker Compose
* Kafka 3.7 + Zookeeper 3.9
* PostgreSQL 16
* Aiogram 3
* OpenAI API

## Архитектура микросервисов

* **bot** — Telegram-бот, интерфейс взаимодействия с пользователями.
* **nlp** — нейросетевой сервис для обработки текстов и запросов к OpenAI.
* **task\_manager** — управление статусами и обработка задач.
* **scheduler** — сервис напоминаний и периодических задач.

## Структура проекта

```text
MOSCOS service bot
├── database
│   ├── init.sql
│   ├── init_events.sql
│   ├── upgrade_events.sql
│   ├── upgrade_personal.sql
│   └── dump.sql
│
├── services
│   ├── bot
│   │   ├── config.py
│   │   ├── Dockerfile
│   │   ├── main.py
│   │   └── requirements.txt
│   ├── nlp
│   │   ├── config.py
│   │   ├── Dockerfile
│   │   ├── main.py
│   │   └── requirements.txt
│   ├── scheduler
│   │   ├── config.py
│   │   ├── Dockerfile
│   │   ├── main.py
│   │   └── requirements.txt
│   └── task_manager
│       ├── config.py
│       ├── Dockerfile
│       ├── main.py
│       └── requirements.txt
│
├── docker-compose.yml
└── .env
```

## Быстрый старт

1. Создайте и заполните файл переменных окружения:

```bash
cp .env.example .env   # Укажите свои токены и пароли
```

2. Запуск микросервисов:

```bash
docker compose up --build -d
```

## Переменные окружения

Перед запуском необходимо задать в файле `.env` следующие переменные:

* `TELEGRAM_TOKEN` — токен Telegram-бота;
* `KAFKA_BROKERS` — адреса брокеров Kafka;
* `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` — параметры доступа к PostgreSQL;
* `OPENAI_API_KEY` — ключ API для OpenAI.

Пример заполнения доступен в файле `.env.example`.

## Running tests

Install development dependencies and execute the test suite with `pytest`:

```bash
pip install -r services/bot/requirements.txt \
    -r services/nlp/requirements.txt \
    -r services/scheduler/requirements.txt \
    -r services/task_manager/requirements.txt \
    pytest
pytest
```
## Лог изменений

### Версия 1.3 (текущая)

* Удалена поддержка MySQL, сервис schema_service удалён.
* Обновлена структура БД: добавлены таблицы `context` и новая таблица `tasks`.
* Docker Compose упрощён.

### Версия 1.2

* Добавлен новый сервис `schema_service` для работы с AI и описаниями полей БД.
* Добавлена поддержка MySQL-базы данных с возможностью интеграции существующих дампов.
* Исправления и улучшения в Docker Compose.


### Версия 1.1

* Добавлен Kafka для межсервисного взаимодействия.
* Улучшены healthcheck'и сервисов.

### Версия 1.0

* Первая стабильная версия Telegram-бота.
* PostgreSQL интеграция.

---

© 2025 MOSCOS | [MIT License](LICENSE)
