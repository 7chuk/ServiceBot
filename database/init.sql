CREATE TABLE IF NOT EXISTS users (
    id         BIGINT PRIMARY KEY,
    username   TEXT,
    first_name TEXT,
    last_name  TEXT,
    joined_at  TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS context (
    context_id  SERIAL PRIMARY KEY,
    chat_id     BIGINT NOT NULL,
    topic       TEXT,
    last_message TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tasks (
    task_id      SERIAL PRIMARY KEY,
    author_id    INTEGER NOT NULL,
    executor_id  INTEGER,
    message_id   BIGINT NOT NULL,
    chat_id      BIGINT NOT NULL,
    message_text TEXT NOT NULL,
    deadline     TIMESTAMPTZ,
    status       VARCHAR(20) DEFAULT 'pending',
    context_id   BIGINT REFERENCES context(context_id),
    created_at   TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
