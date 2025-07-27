-- enum для сложности
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'complexity') THEN
    CREATE TYPE complexity AS ENUM ('trivial', 'normal', 'complex', 'critical');
  END IF;
END$$;

-- доп. колонки в events
ALTER TABLE events
  ADD COLUMN IF NOT EXISTS complexity complexity,
  ADD COLUMN IF NOT EXISTS auto_deadline_interval INTERVAL;  -- сколько ИИ «дал» на выполнение

-- таблица ролей/ответственностей
CREATE TABLE IF NOT EXISTS responsibilities (
  id          SERIAL PRIMARY KEY,
  user_id     BIGINT REFERENCES users(id),
  role_name   TEXT,             -- "бухгалтер", "логист"
  keywords    TEXT[],           -- ["счёт","оплата"]
  created_at  TIMESTAMPTZ DEFAULT now()
);
