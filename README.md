# MOSCOS service bot 🐙

Версия: **1.2** *(2025-07-27)*

## Описание проекта

Микросервисный стек на основе Telegram, Kafka, PostgreSQL и MySQL для автоматического выделения и контроля задач в корпоративном чате с интеграцией OpenAI LLM. Предназначен для работы с большими объёмами данных (200+ таблиц, >1 Гб).

## Основные компоненты

* Python 3.12
* Docker Compose
* Kafka 3.7 + Zookeeper 3.9
* PostgreSQL 16
* MySQL 8
* Aiogram 3
* OpenAI API

## Архитектура микросервисов

* **bot** — Telegram-бот, интерфейс взаимодействия с пользователями.
* **nlp** — нейросетевой сервис для обработки текстов и запросов к OpenAI.
* **task\_manager** — управление статусами и обработка задач.
* **scheduler** — сервис напоминаний и периодических задач.
* **schema\_service** — сервис описания и анализа структуры базы данных для удобства интеграции AI.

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
├── migrations
│   └── mysql_ai_service
│       └── initdb
│           └── dump.sql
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
│   ├── schema_service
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

## Как добавить новую базу данных

1. Положите SQL-дамп в каталог:

```bash
migrations/mysql_ai_service/initdb/dump.sql
```

Файл `database/dump.sql` содержит пример дампа для PostgreSQL и также загружается
при старте контейнера.

2. Убедитесь, что в файле `.env` указаны корректные данные:

```env
SEMCHUK_MYSQL_ROOT_PASSWORD=ваш_root_пароль
SEMCHUK_MYSQL_DATABASE=semchuk_info2
SEMCHUK_MYSQL_USER=semchuk_info2
SEMCHUK_MYSQL_PASSWORD=ваш_пароль
```

## Обновление версии

При каждом обновлении версии изменяйте номер в README.md и ведите лог изменений.

## Лог изменений

### Версия 1.2 (текущая)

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
