DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'event_type') THEN
        CREATE TYPE event_type AS ENUM (
            'task', 'reminder', 'note', 'meeting', 'deadline', 'discussion', 'followup'
        );
    END IF;
END$$;

CREATE TABLE IF NOT EXISTS events (
    id          SERIAL PRIMARY KEY,
    type        event_type NOT NULL,
    created_by  BIGINT REFERENCES users(id),
    assignee_id BIGINT REFERENCES users(id),
    chat_id     BIGINT,
    description TEXT NOT NULL,
    context     JSONB,
    event_time  TIMESTAMP WITH TIME ZONE,
    remind_at   TIMESTAMP WITH TIME ZONE,
    status      TEXT DEFAULT 'active',
    created_at  TIMESTAMP WITH TIME ZONE DEFAULT now()
);
