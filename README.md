# MOSCOS service bot 🐙

Версия: **1.3** *(2025-07-27)*

## Описание проекта

MOSCOS service bot — это микросервисная платформа для автоматического выделения, фиксации и контроля задач в корпоративных Telegram-чатах.
Бот интегрируется с Kafka, PostgreSQL и OpenAI GPT, превращая обычную переписку в управляемый поток задач, напоминаний, поручений и событий с прозрачным отслеживанием исполнения.

Особенности:
- Полный переход на PostgreSQL (никаких лишних зависимостей).
- Микросервисная архитектура с раздельными сервисами для Telegram, LLM, управления задачами и уведомлений.
- Автоматическая интеграция нейросетевых функций (NLP) для парсинга поручений.
- Контроль статусов задач, напоминания и аналитика.
- Готовность к масштабированию и CI/CD.

## Основные компоненты

* Python 3.12
* Docker Compose
* Kafka 3.7 + Zookeeper 3.9
* PostgreSQL 16
* Aiogram 3
* OpenAI API

## Архитектура микросервисов

bot — Телеграм-бот: интерфейс общения, команды, обработка входящих и обратная связь.
nlp — Микросервис анализа текста (OpenAI): распознаёт задачи, дедлайны, исполнителей, превращает речь в структурированные события.
task_manager — Микросервис записи и обработки задач: сохраняет события в БД, фиксирует статус.
scheduler — Микросервис напоминаний: рассылает уведомления о дедлайнах, просрочках, завершении.
bridge — Сервис интеграции с MySQL-CRM: принимает события из Kafka и обновляет статусы задач (не запускается в `docker-compose` по умолчанию).

Взаимодействие между сервисами реализовано через Kafka.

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

3. Проверьте работоспособность через Telegram-бота:
/ping — проверка ответа бота
/health — статус Kafka, DB, OpenAI
/demo — полный сквозной тест пайплайна (bot → nlp → task_manager → DB)

## Переменные окружения

Перед запуском необходимо задать в файле `.env` следующие переменные:

* `TELEGRAM_TOKEN` — токен Telegram-бота;
* `KAFKA_BROKERS` — адреса брокеров Kafka;
* `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` — параметры доступа к PostgreSQL;
* `OPENAI_API_KEY` — ключ API для OpenAI.

Пример заполнения доступен в файле `.env.example`.

## Сервис bridge (интеграция с MySQL)

Сервис `bridge` передаёт события из Kafka в существующую MySQL‑CRM и синхронизирует статусы задач.
По умолчанию он **не включён** в `docker-compose` и запускается вручную.

Необходимые переменные окружения MySQL:

* `MYSQL_HOST`
* `MYSQL_PORT`
* `MYSQL_USER`
* `MYSQL_PASSWORD`
* `MYSQL_DB`

Запуск из корня проекта:

```bash
pip install -r services/bridge/requirements.txt
python services/bridge/main.py
```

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
