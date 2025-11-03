#!/usr/bin/env python3
"""
Bootstrap MOSCOS service bot **in‑place**

Запускайте из корня существующего проекта (где уже лежит этот файл).
Создаёт/дополняет подпапки:  services/, database/, README.md, .env.example,
docker‑compose.yml и т.д.  Существующие файлы не трогает без --force.

Пример:
    python bootstrap_moscos_service_bot.py           # заполняет текущий каталог
    python bootstrap_moscos_service_bot.py .. --force  # перезаписывает в ../
"""
from __future__ import annotations

import argparse
import json  # noqa: F401  # используется в шаблонах кода при генерации
import datetime as dt
import logging  # noqa: F401  # используется в шаблонах кода при генерации
import textwrap
from pathlib import Path

YEAR = dt.date.today().year
FORCE_FLAG = "--force (overwrite)"


def write(path: Path, content: str, force: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not force:
        return                           # пропускаем, чтобы не затирать труд
    path.write_text(content, encoding="utf‑8")


def scaffold(root: Path, force: bool) -> None:
    # ── корневые файлы ────────────────────────────────────────────────────
    write(
        root / "README.md",
        textwrap.dedent(f"""\
            # MOSCOS service bot 🐙

            Микросервисный стек (Telegram → Kafka → PostgreSQL) для
            автоматического выделения и контроля задач в чате.

            * Python 3.12
            * Docker Compose
            * Kafka 3.7 + Zookeeper
            * PostgreSQL 16
            * aiogram 3 (+ OpenAI LLM)

            ## Быстрый старт
            ```bash
            cp .env.example .env   # вставьте токены/пароли
            docker compose up --build -d
            ```
            © {YEAR} MOSCOS | MIT License
        """),
        force,
    )

    write(
        root / ".gitignore",
        textwrap.dedent("""\
            __pycache__/
            *.pyc
            .env
            .idea/
            .vscode/
            db-data/
            .venv/
        """),
        force,
    )

    write(
        root / ".env.example",
        textwrap.dedent("""\
            # ── Telegram ────────────────────────────
            TELEGRAM_TOKEN=123456:ABC-DEF...
            TELEGRAM_MAIN_CHAT_ID=-1001234567890

            # ── Kafka ───────────────────────────────
            KAFKA_BROKERS=kafka:9092
            KAFKA_TOPICS_RAW=raw_messages
            KAFKA_TOPICS_TASKS=tasks
            KAFKA_TOPICS_EVENTS=events

            # ── PostgreSQL ──────────────────────────
            POSTGRES_DB=taskbot
            POSTGRES_USER=taskbot
            POSTGRES_PASSWORD=SuperSecret

            # ── LLM / OpenAI ────────────────────────
            OPENAI_API_KEY=sk-...
            OPENAI_MODEL=gpt-4o-mini
        """),
        force,
    )

    write(
        root / "docker-compose.yml",
        textwrap.dedent("""\
            version: "3.9"

            services:
              postgres:
                image: postgres:16-alpine
                environment:
                  POSTGRES_DB:       ${POSTGRES_DB}
                  POSTGRES_USER:     ${POSTGRES_USER}
                  POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
                volumes:
                  - db-data:/var/lib/postgresql/data
                  - ./database/init.sql:/docker-entrypoint-initdb.d/init.sql
                healthcheck:
                  test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER}"]
                  interval: 10s
                  retries: 5

              zookeeper:
                image: bitnami/zookeeper:3.9
                environment:
                  ALLOW_ANONYMOUS_LOGIN: "yes"

              kafka:
                image: bitnami/kafka:3.7
                environment:
                  KAFKA_CFG_ZOOKEEPER_CONNECT: zookeeper:2181
                  KAFKA_CFG_LISTENER_SECURITY_PROTOCOL_MAP: PLAINTEXT:PLAINTEXT
                  KAFKA_CFG_ADVERTISED_LISTENERS: PLAINTEXT://kafka:9092
                  ALLOW_PLAINTEXT_LISTENER: "yes"
                depends_on: [zookeeper]

              bot:
                build: ./services/bot
                env_file: .env
                depends_on: [kafka, postgres]

              nlp:
                build: ./services/nlp
                env_file: .env
                depends_on: [kafka]

              task_manager:
                build: ./services/task_manager
                env_file: .env
                depends_on: [kafka, postgres]

              scheduler:
                build: ./services/scheduler
                env_file: .env
                depends_on: [kafka, postgres]

            volumes:
              db-data:
        """),
        force,
    )

    # ── database/init.sql ────────────────────────────────────────────────
    db_dir = root / "database"
    write(
        db_dir / "init.sql",
        textwrap.dedent("""\
            CREATE TABLE IF NOT EXISTS users (
                id         BIGINT PRIMARY KEY,
                username   TEXT,
                first_name TEXT,
                last_name  TEXT,
                joined_at  TIMESTAMP WITH TIME ZONE DEFAULT now()
            );

            CREATE TYPE IF NOT EXISTS task_status
              AS ENUM ('new','in_progress','done','cancelled');

            CREATE TABLE IF NOT EXISTS tasks (
                id          SERIAL PRIMARY KEY,
                creator_id  BIGINT REFERENCES users(id),
                assignee_id BIGINT REFERENCES users(id),
                description TEXT NOT NULL,
                created_at  TIMESTAMP WITH TIME ZONE DEFAULT now(),
                due_at      TIMESTAMP WITH TIME ZONE,
                status      task_status DEFAULT 'new',
                closed_at   TIMESTAMP WITH TIME ZONE
            );

            CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
        """),
        force,
    )

    # ── shared config.py шаблон ──────────────────────────────────────────
    config_py = textwrap.dedent("""\
        import os
        from functools import lru_cache

        @lru_cache
        def cfg():
            return {
                "kafka": {
                    "brokers": os.getenv("KAFKA_BROKERS"),
                    "topics": {
                        "raw":    os.getenv("KAFKA_TOPICS_RAW"),
                        "tasks":  os.getenv("KAFKA_TOPICS_TASKS"),
                        "events": os.getenv("KAFKA_TOPICS_EVENTS"),
                    },
                },
                "db_url": (
                    f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:"
                    f"{os.getenv('POSTGRES_PASSWORD')}@postgres:5432/{os.getenv('POSTGRES_DB')}"
                ),
                "telegram": {
                    "token":     os.getenv("TELEGRAM_TOKEN"),
                    "main_chat": int(os.getenv("TELEGRAM_MAIN_CHAT_ID", "0")),
                },
                "openai": {
                    "key":   os.getenv("OPENAI_API_KEY"),
                    "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                },
            }
    """)

    # ── сервисные пакеты ─────────────────────────────────────────────────
    services = {
        "bot": {
            "requirements.txt": """\
                aiogram==3.5.0
                asyncio
                confluent-kafka==2.4.0
                SQLAlchemy==2.0.30
                psycopg2-binary==2.9.9
            """,
            "main.py": """\
                import asyncio, json, logging
                from aiogram import Bot, Dispatcher, types
                from confluent_kafka import Producer
                from sqlalchemy import create_engine
                from sqlalchemy.orm import sessionmaker
                from core.config import cfg

                logging.basicConfig(level=logging.INFO)
                conf = cfg()

                bot = Bot(token=conf["telegram"]["token"])
                dp  = Dispatcher()

                producer = Producer({"bootstrap.servers": conf["kafka"]["brokers"]})

                engine  = create_engine(conf["db_url"], future=True)
                Session = sessionmaker(engine, expire_on_commit=False)

                async def forward_to_kafka(m: types.Message):
                    producer.produce(
                        conf["kafka"]["topics"]["raw"],
                        json.dumps({
                            "message_id": m.message_id,
                            "chat_id":    m.chat.id,
                            "from_id":    m.from_user.id,
                            "text":       m.text,
                            "date":       m.date.isoformat(),
                        }).encode(),
                    )
                    producer.flush()

                @dp.message()
                async def on_msg(m: types.Message):
                    # кэшируем пользователей
                    with Session() as s:
                        if not s.execute("select 1 from users where id=:i", {"i": m.from_user.id}).first():
                            s.execute(
                                "insert into users (id,username,first_name,last_name)"
                                " values (:i,:u,:f,:l)",
                                {"i": m.from_user.id,
                                 "u": m.from_user.username,
                                 "f": m.from_user.first_name,
                                 "l": m.from_user.last_name},
                            )
                            s.commit()
                    await forward_to_kafka(m)

                def main():
                    asyncio.run(dp.start_polling(bot))

                if __name__ == "__main__":
                    main()
            """,
        },
        "nlp": {
            "requirements.txt": """\
                confluent-kafka==2.4.0
                openai==1.23.0
                python-dateutil
            """,
            "main.py": """\
                import json, logging
                from confluent_kafka import Consumer, Producer
                import openai
                from core.config import cfg

                logging.basicConfig(level=logging.INFO)
                conf = cfg()
                openai.api_key = conf["openai"]["key"]

                consumer = Consumer({
                    "bootstrap.servers": conf["kafka"]["brokers"],
                    "group.id": "nlp",
                    "auto.offset.reset": "earliest",
                })
                consumer.subscribe([conf["kafka"]["topics"]["raw"]])
                producer = Producer({"bootstrap.servers": conf["kafka"]["brokers"]})

                SYSTEM_PROMPT = (
                    "Ты — ассистент‑координатор. "
                    "Из реплики выдели задачу и верни JSON: "
                    "{description:str, assignees:[int], due_iso?:str}"
                )

                def extract(text: str) -> dict | None:
                    try:
                        rsp = openai.chat.completions.create(
                            model=conf['openai']['model'],
                            temperature=0.2,
                            messages=[
                                {"role": "system", "content": SYSTEM_PROMPT},
                                {"role": "user",   "content": text},
                            ],
                        )
                        return json.loads(rsp.choices[0].message.content)
                    except Exception as e:
                        logging.error("LLM error: %s", e)
                        return None

                while True:
                    msg = consumer.poll(1.0)
                    if not msg or msg.error(): continue
                    src = json.loads(msg.value())
                    draft = extract(src["text"])
                    if draft:
                        producer.produce(
                            conf["kafka"]["topics"]["tasks"],
                            json.dumps({"draft": draft, "source": src}).encode(),
                        )
                        producer.flush()
            """,
        },
        "task_manager": {
            "requirements.txt": """\
                confluent-kafka==2.4.0
                SQLAlchemy==2.0.30
                psycopg2-binary==2.9.9
            """,
            "main.py": """\
                import json, logging, datetime as dt
                from confluent_kafka import Consumer
                from sqlalchemy import create_engine, text
                from sqlalchemy.orm import sessionmaker
                from core.config import cfg

                logging.basicConfig(level=logging.INFO)
                conf = cfg()

                engine  = create_engine(conf["db_url"], future=True)
                Session = sessionmaker(engine, expire_on_commit=False)

                consumer = Consumer({
                    "bootstrap.servers": conf["kafka"]["brokers"],
                    "group.id": "task_manager",
                    "auto.offset.reset": "earliest",
                })
                consumer.subscribe([conf["kafka"]["topics"]["tasks"]])

                def save(draft, src):
                    with Session() as s:
                        creator  = src["from_id"]
                        assignee = (draft.get("assignees") or [creator])[0]
                        due      = draft.get("due_iso")
                        due_at   = dt.datetime.fromisoformat(due) if due else None
                        tid = s.execute(text(
                            "insert into tasks (creator_id,assignee_id,description,due_at)"
                            " values (:c,:a,:d,:due) returning id"
                        ), {"c": creator, "a": assignee, "d": draft["description"], "due": due_at}).scalar_one()
                        s.commit()
                        return tid

                def main():
                    while True:
                        m = consumer.poll(1.0)
                        if not m or m.error():
                            continue
                        data = json.loads(m.value())
                        try:
                            tid = save(data["draft"], data["source"])
                            logging.info("Task %s saved", tid)
                        except Exception as e:
                            logging.error("DB error: %s", e)

                if __name__ == "__main__":
                    main()
            """,
        },
        "scheduler": {
            "requirements.txt": """\
                confluent-kafka==2.4.0
                SQLAlchemy==2.0.30
                psycopg2-binary==2.9.9
                aiogram==3.5.0
                APScheduler==3.10.4
            """,
            "main.py": """\
                import asyncio, logging, datetime as dt
                from sqlalchemy import create_engine, text
                from sqlalchemy.orm import sessionmaker
                from aiogram import Bot
                from apscheduler.schedulers.asyncio import AsyncIOScheduler
                from core.config import cfg

                logging.basicConfig(level=logging.INFO)
                conf = cfg()
                engine  = create_engine(conf["db_url"], future=True)
                Session = sessionmaker(engine, expire_on_commit=False)
                bot = Bot(token=conf["telegram"]["token"])

                async def remind():
                    now, soon = dt.datetime.utcnow(), dt.datetime.utcnow() + dt.timedelta(hours=1)
                    with Session() as s:
                        q = text(
                            "select t.id,u.username,t.description,t.due_at "
                            "from tasks t join users u on u.id=t.assignee_id "
                            "where t.status='new' and t.due_at between :n and :s"
                        )
                        for t_id, uname, descr, due in s.execute(q, {"n": now, "s": soon}):
                            mention = f'@{uname}' if uname else ''
                            await bot.send_message(
                                conf['telegram']['main_chat'],
                                f'🔔 Напоминание #{t_id} {mention}\\n{descr}\\nСрок: {due:%d.%m %H:%M UTC}',
                            )

                async def summary():
                    with Session() as s:
                        total = s.execute(text("select count(*) from tasks")).scalar_one()
                    await bot.send_message(conf['telegram']['main_chat'], f'📊 Всего задач: {total}')

                def main():
                    sch = AsyncIOScheduler()
                    sch.add_job(remind,  "interval", minutes=15)
                    sch.add_job(summary, "cron", hour=17, minute=0)
                    sch.start()
                    asyncio.get_event_loop().run_forever()

                if __name__ == "__main__":
                    main()
            """,
        },
    }

    # ── общий Dockerfile для сервисов ────────────────────────────────────
    dockerfile = textwrap.dedent("""\
        FROM python:3.12-slim
        WORKDIR /app
        COPY requirements.txt .
        RUN pip install --no-cache-dir -r requirements.txt
        COPY . .
        CMD ["python", "-m", "main"]
    """)

    # ── запись общих и сервисных файлов ─────────────────────────────────-
    core_dir = root / "core"
    write(core_dir / "__init__.py", "from .config import cfg\n", force)
    write(core_dir / "config.py", config_py, force)

    for name, files in services.items():
        svc_dir = root / "services" / name
        write(svc_dir / "Dockerfile", dockerfile, force)
        for fname, cnt in files.items():
            write(svc_dir / fname, textwrap.dedent(cnt), force)

    print("✅  MOSCOS service bot scaffolding complete.")
    print("   └─ Используйте:")
    print("      cp .env.example .env   # заполните токены")
    print("      docker compose up --build -d")
    if not force:
        print(f"   (Чтобы перезаписать существующие файлы — добавьте {FORCE_FLAG})")


def main() -> None:
    p = argparse.ArgumentParser(description="Scaffold MOSCOS service bot in‑place")
    p.add_argument("target", nargs="?", default=".", help="Каталог (по умолчанию текущий)")
    p.add_argument("--force", action="store_true", help="Перезаписать существующие файлы")
    args = p.parse_args()

    root_path = Path(args.target).expanduser().resolve()
    scaffold(root_path, args.force)


if __name__ == "__main__":
    main()
