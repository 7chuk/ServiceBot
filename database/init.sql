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
