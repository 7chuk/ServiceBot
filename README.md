# MOSCOS service bot 🐙

Версия: **1.6.2** *(2025-08-08)*

## Описание проекта

MOSCOS service bot — это микросервисная платформа для автоматического выделения, фиксации и контроля задач в корпоративных Telegram-чатах.
Бот интегрируется с Kafka, PostgreSQL и OpenAI GPT, превращая обычную переписку в управляемый поток задач, напоминаний, поручений и событий с прозрачным отслеживанием исполнения.

Особенности:
- Полный переход на PostgreSQL (никаких лишних зависимостей).
- Микросервисная архитектура с раздельными сервисами для Telegram, LLM, управления задачами и уведомлений.
- Автоматическая интеграция нейросетевых функций (NLP) для парсинга поручений.
- Контроль статусов задач, напоминания и аналитика.
- Готовность к масштабированию и CI/CD.
- Единая конфигурация приложения (`core/config.py`) с валидацией переменных окружения.
- Ротация логов и единый формат сообщений через `core/logger.py`.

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
├── core
│   ├── __init__.py
│   ├── config.py
│   ├── constants.py
│   ├── logger.py
│   └── topics.py
│
├── database
│   └── schema_full.sql
│
├── handlers
│   ├── admin.py
│   └── auto_knowledge.py
│   
├── middlewares
│   └── aaccess.py
│   
├── models
│   ├── knowledge_base.py
│   └── user.py
│  
├── services
│   ├── bot
│   │   ├── handlers
│   │   │    └── help.py
│   │   ├── Dockerfile
│   │   ├── main.py
│   │   └── requirements.txt
│   ├── nlp
│   │   ├── Dockerfile
│   │   ├── main.py
│   │   └── requirements.txt
│   ├── scheduler
│   │   ├── Dockerfile
│   │   ├── main.py
│   │   └── requirements.txt
│   ├── task_manager
│   │   ├── Dockerfile
│   │   ├── main.py
│   │   └── requirements.txt
│   └── bridge
│       ├── Dockerfile
│       ├── main.py
│       └── requirements.txt
│
├── tests
│   ├── test_bot_commands.py
│   ├── test_functions.py
│   └── test_kafka_integration.py
│
├── bootstrap_moscos_service_bot.py
├── docker-compose.yml
├── requirements-dev.txt
└── .env.example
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

Перед запуском создайте файл `.env` и заполните необходимые параметры.
Ниже перечислены переменные и указано, обязательны ли они:

### Telegram
* `TELEGRAM_TOKEN` — токен бота (**обязательная**);
* `TELEGRAM_MAIN_CHAT_ID` — ID чата для системных сообщений (опционально).

### Kafka
* `KAFKA_BROKERS` — адреса брокеров (**обязательная**);
* `KAFKA_TOPICS_RAW` — топик сырых сообщений (опционально, по умолчанию `moscos.raw`);
* `KAFKA_TOPICS_TASKS` — топик задач (опционально, по умолчанию `moscos.tasks`);
* `KAFKA_TOPICS_EVENTS` — устаревший топик событий, используется для обратной совместимости;
* `KAFKA_TOPICS_NOTIFICATIONS` — топик уведомлений бота (опционально, по умолчанию `moscos.notifications`);
* `KAFKA_TOPICS_DLQ` — топик невалидных сообщений (опционально, по умолчанию `moscos.dlq`);
* `KAFKA_TOPICS_SCHEMA` — топик обмена схемами (опционально).

### PostgreSQL
* `POSTGRES_DB` — имя базы данных (**обязательная**);
* `POSTGRES_USER` — пользователь БД (**обязательная**);
* `POSTGRES_PASSWORD` — пароль пользователя (**обязательная**).

### LLM / OpenAI
* `OPENAI_API_KEY` — ключ API (**обязательная**);
* `OPENAI_MODEL` — используемая модель (опционально, по умолчанию `gpt-4o-mini`);
* `BOT_MEMORY_LENGTH` — глубина памяти бота, количество сообщений для контекста (опционально, по умолчанию `150`).

### MySQL мост (опционально)
Переменные нужны только при использовании мостового сервиса с MySQL:

* `SEMCHUK_MYSQL_ROOT_PASSWORD` — пароль суперпользователя;
* `SEMCHUK_MYSQL_DATABASE` — имя базы данных;
* `SEMCHUK_MYSQL_USER` — пользователь базы;
* `SEMCHUK_MYSQL_PASSWORD` — пароль пользователя.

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

Install development dependencies and run the test suite:

```bash
pip install -r requirements-dev.txt && pytest
```
## Лог изменений

### Версия 1.6.2

* Исправлены ошибки, мелкие улучшения

### Версия 1.6

* Все параметры окружения вынесены в `core/config.py` с валидацией через `ConfigError`.
* Добавлены стандартные Kafka‑топики `notifications` и `dlq`, `KAFKA_TOPICS_EVENTS` отмечен как устаревший.
* Базовый объём памяти бота увеличен до 150 сообщений.
* Добавлен модуль `core/logger.py` с ротацией логов.

### Версия 1.5

* Переименован файл модели пользователя и обновлены импорты.
* Middleware работы с БД переведён на `AsyncSession`.
* Добавлена функция `save_event` в сервис `task_manager`.
* В зависимости сервисов `bot` и `scheduler` добавлен пакет `pytz`.
* Добавлен скрипт `bootstrap_moscos_service_bot.py` для быстрой инициализации проекта.

### Версия 1.4

* Добавлены новые функции бота и команды.
* Обновлён модуль NLP до версии v2.0.1.
* Улучшена глубокая память и логирование запуска сервисов.

### Версия 1.3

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
