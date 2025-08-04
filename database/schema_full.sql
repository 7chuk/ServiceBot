-- ===================== ENUM =========================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'event_type') THEN
        CREATE TYPE event_type AS ENUM (
            'task', 'reminder', 'note', 'meeting', 'deadline', 'discussion', 'followup'
        );
    END IF;
END$$;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'complexity') THEN
    CREATE TYPE complexity AS ENUM ('trivial', 'normal', 'complex', 'critical');
  END IF;
END$$;

-- ===================== USERS =========================

CREATE TABLE IF NOT EXISTS users (
    id         BIGINT PRIMARY KEY,     -- Telegram user_id
    username   TEXT,
    first_name TEXT,
    last_name  TEXT,
    joined_at  TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- ===================== CHATS =========================

CREATE TABLE IF NOT EXISTS chats (
    id         BIGINT PRIMARY KEY,     -- Telegram chat_id
    title      TEXT,
    profile    TEXT,                   -- специализация/отдел/проект ('бухгалтерия', 'ВОЛС', 'ИТ', ...)
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_chats_profile ON chats(profile);

-- ===================== USERS — CHATS =========================

CREATE TABLE IF NOT EXISTS users_chats (
    user_id     BIGINT REFERENCES users(id) ON DELETE CASCADE,
    chat_id     BIGINT REFERENCES chats(id) ON DELETE CASCADE,
    last_active TIMESTAMPTZ DEFAULT now(),
    PRIMARY KEY (user_id, chat_id)
);

CREATE INDEX IF NOT EXISTS idx_users_chats_user ON users_chats(user_id);
CREATE INDEX IF NOT EXISTS idx_users_chats_chat ON users_chats(chat_id);

-- ===================== CONTEXTS (топики внутри чатов) =========================

CREATE TABLE IF NOT EXISTS context (
    context_id   SERIAL PRIMARY KEY,
    chat_id      BIGINT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    thread_id    BIGINT,                         -- id топика Telegram (message_thread_id), если есть
    topic        TEXT,                           -- Название топика ("папки")
    profile      TEXT,                           -- профиль топика, если отличается от общего чата
    last_message TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_context_thread ON context(chat_id, thread_id);

-- ===================== RESPONSIBILITIES =========================

CREATE TABLE IF NOT EXISTS responsibilities (
  id          SERIAL PRIMARY KEY,
  user_id     BIGINT REFERENCES users(id) ON DELETE CASCADE,
  role_name   TEXT,
  keywords    TEXT[],
  created_at  TIMESTAMPTZ DEFAULT now()
);

-- ===================== TASKS =========================

CREATE TABLE IF NOT EXISTS tasks (
    task_id      SERIAL PRIMARY KEY,
    author_id    BIGINT REFERENCES users(id) NOT NULL,
    executor_id  BIGINT REFERENCES users(id),
    message_id   BIGINT NOT NULL,
    chat_id      BIGINT NOT NULL REFERENCES chats(id),
    message_text TEXT NOT NULL,
    deadline     TIMESTAMPTZ,
    status       VARCHAR(20) DEFAULT 'pending',
    context_id   BIGINT REFERENCES context(context_id),
    created_at   TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);

-- ===================== EVENTS (универсальный поток событий) =========================

CREATE TABLE IF NOT EXISTS events (
    id          SERIAL PRIMARY KEY,
    type        event_type NOT NULL,
    created_by  BIGINT REFERENCES users(id),
    assignee_id BIGINT REFERENCES users(id),
    chat_id     BIGINT REFERENCES chats(id),
    context_id  BIGINT REFERENCES context(context_id), -- связь с топиком
    description TEXT NOT NULL,
    context     JSONB,
    event_time  TIMESTAMPTZ,
    remind_at   TIMESTAMPTZ,
    status      VARCHAR(32) DEFAULT 'active',
    comment     TEXT,
    complexity  complexity,
    auto_deadline_interval INTERVAL,
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_events_status ON events(status);
CREATE INDEX IF NOT EXISTS idx_events_assignee ON events(assignee_id);
CREATE INDEX IF NOT EXISTS idx_events_chat ON events(chat_id);
CREATE INDEX IF NOT EXISTS idx_events_type ON events(type);
CREATE INDEX IF NOT EXISTS idx_events_context ON events(context_id);

-- ===================== ПРИМЕР ДОБАВЛЕНИЯ ЧАТОВ =========================

INSERT INTO chats (id, title, profile) VALUES
  (1001661365884, 'Офис менеджеры', 'сервис'),
  (1001493878427, 'Руководство', 'управление'),
  (1001881293994, 'Менеджеры проектов', 'проекты'),
  (1001740989505, 'Проектировщики', 'разработка'),
  (1002349031389, 'Отчет по работам', 'отчеты'),
  (1001457326458, 'Общий чат болталка', 'говорим')
ON CONFLICT (id) DO NOTHING;

-- ===================== ПРИМЕР ДОБАВЛЕНИЯ ТОПИКОВ (папок) =========================
-- После первого запуска добавь вручную:
-- INSERT INTO context (chat_id, thread_id, topic, profile)
-- VALUES (1001661365884, 42, 'Входящие заявки', 'сервис');

-- ===================== END =========================
