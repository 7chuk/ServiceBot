-- =============================================================================
-- MOSCOS service bot — schema_full.sql (idempotent, fresh deploy)
-- =============================================================================

-- ───────────────────────────── Extensions ─────────────────────────────
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;

-- ─────────────────────── IMMUTABLE-обёртки для unaccent ───────────────
-- (Postgres требует IMMUTABLE для выражений в индексах)
CREATE OR REPLACE FUNCTION public.unaccent_immutable(text)
RETURNS text
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
AS $$ SELECT unaccent('unaccent', $1) $$;

CREATE OR REPLACE FUNCTION public.unaccent_immutable(regdictionary, text)
RETURNS text
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
AS $$ SELECT unaccent($1, $2) $$;

-- ───────────────────────────── Enums ──────────────────────────────────
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'event_type') THEN
    CREATE TYPE event_type AS ENUM ('task','reminder','note','meeting','deadline','discussion','followup');
  END IF;
END$$;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'complexity') THEN
    CREATE TYPE complexity AS ENUM ('trivial','normal','complex','critical');
  END IF;
END$$;

-- Основной статус событий (включая 'notified')
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'event_status') THEN
    CREATE TYPE event_status AS ENUM ('pending','active','notified','done','failed','canceled');
  END IF;
END$$;

-- На случай, если тип уже существовал без 'notified'
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_type WHERE typname = 'event_status')
     AND NOT EXISTS (
       SELECT 1
       FROM pg_enum e
       JOIN pg_type t ON t.oid = e.enumtypid
       WHERE t.typname = 'event_status' AND e.enumlabel = 'notified'
     )
  THEN
    ALTER TYPE event_status ADD VALUE 'notified' AFTER 'active';
  END IF;
END$$;

-- ───────────────────────────── Users ──────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
  id         BIGINT PRIMARY KEY,     -- Telegram user_id
  username   TEXT,
  first_name TEXT,
  last_name  TEXT,
  joined_at  TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- ───────────────────────────── Chats ──────────────────────────────────
CREATE TABLE IF NOT EXISTS chats (
  id         BIGINT PRIMARY KEY,     -- Telegram chat_id
  title      TEXT,
  profile    TEXT,                   -- специализация/отдел/проект
  created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_chats_profile ON chats(profile);

-- ───────────────────────────── Users<->Chats ──────────────────────────
CREATE TABLE IF NOT EXISTS users_chats (
  user_id     BIGINT REFERENCES users(id) ON DELETE CASCADE,
  chat_id     BIGINT REFERENCES chats(id) ON DELETE CASCADE,
  last_active TIMESTAMPTZ DEFAULT now(),
  PRIMARY KEY (user_id, chat_id)
);
CREATE INDEX IF NOT EXISTS idx_users_chats_user ON users_chats(user_id);
CREATE INDEX IF NOT EXISTS idx_users_chats_chat ON users_chats(chat_id);

-- ───────────────────────────── Contexts (threads) ─────────────────────
CREATE TABLE IF NOT EXISTS context (
  context_id   SERIAL PRIMARY KEY,
  chat_id      BIGINT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
  thread_id    BIGINT,                         -- Telegram message_thread_id
  topic        TEXT,                           -- Название «папки»
  profile      TEXT,                           -- профиль топика
  last_message TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_context_thread ON context(chat_id, thread_id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_context_chat_thread
  ON context(chat_id, thread_id) WHERE thread_id IS NOT NULL;

-- ───────────────────────────── Responsibilities ───────────────────────
CREATE TABLE IF NOT EXISTS responsibilities (
  id          SERIAL PRIMARY KEY,
  user_id     BIGINT REFERENCES users(id) ON DELETE CASCADE,
  role_name   TEXT,
  keywords    TEXT[],
  created_at  TIMESTAMPTZ DEFAULT now()
);

-- ───────────────────────────── Tasks (optional legacy) ────────────────
CREATE TABLE IF NOT EXISTS tasks (
  task_id      SERIAL PRIMARY KEY,
  author_id    BIGINT REFERENCES users(id) NOT NULL,
  executor_id  BIGINT REFERENCES users(id),
  message_id   BIGINT NOT NULL,
  chat_id      BIGINT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
  message_text TEXT NOT NULL,
  deadline     TIMESTAMPTZ,
  status       event_status DEFAULT 'pending',
  context_id   BIGINT REFERENCES context(context_id) ON DELETE SET NULL,
  created_at   TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
  updated_at   TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_tasks_chat_message ON tasks(chat_id, message_id);
CREATE INDEX IF NOT EXISTS idx_tasks_status   ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_deadline ON tasks(deadline);

-- ───────────────────────────── Events (универсальный поток) ───────────
CREATE TABLE IF NOT EXISTS events (
  id          SERIAL PRIMARY KEY,
  type        event_type    NOT NULL,
  status      event_status  DEFAULT 'active',

  created_by  BIGINT REFERENCES users(id) ON DELETE SET NULL,
  assignee_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
  chat_id     BIGINT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
  context_id  BIGINT REFERENCES context(context_id) ON DELETE SET NULL,

  description TEXT NOT NULL,
  context     JSONB,

  -- Источник (для дедупликации и трассировки)
  src_bot_id     BIGINT,
  src_chat_id    BIGINT,
  src_thread_id  BIGINT,
  src_message_id BIGINT,

  event_time  TIMESTAMPTZ,               -- когда само событие
  remind_at   TIMESTAMPTZ,               -- когда напоминать
  auto_deadline_interval INTERVAL,       -- авто-дедлайн (если remind_at не указан)

  complexity  complexity,
  comment     TEXT,

  created_at   TIMESTAMPTZ DEFAULT now(),
  updated_at   TIMESTAMPTZ DEFAULT now(),
  completed_at TIMESTAMPTZ,              -- ставится при status='done'

  -- Инвариант источника: если src_chat_id задан — он должен совпадать с chat_id
  CONSTRAINT chk_events_src_chat CHECK (src_chat_id IS NULL OR src_chat_id = chat_id)
);

-- Если таблица уже была создана раньше без ограничения — добавим его условно
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_class WHERE relname = 'events')
     AND NOT EXISTS (
       SELECT 1
       FROM pg_constraint c
       JOIN pg_class t ON t.oid = c.conrelid
       JOIN pg_namespace n ON n.oid = t.relnamespace
       WHERE c.conname = 'chk_events_src_chat'
         AND t.relname = 'events'
         AND n.nspname = 'public'
     )
  THEN
    ALTER TABLE public.events
      ADD CONSTRAINT chk_events_src_chat
      CHECK (src_chat_id IS NULL OR src_chat_id = chat_id);
  END IF;
END$$;

-- Индексы по частым выборкам
CREATE INDEX IF NOT EXISTS idx_events_status        ON events(status);
CREATE INDEX IF NOT EXISTS idx_events_assignee      ON events(assignee_id);
CREATE INDEX IF NOT EXISTS idx_events_chat          ON events(chat_id);
CREATE INDEX IF NOT EXISTS idx_events_type          ON events(type);
CREATE INDEX IF NOT EXISTS idx_events_context       ON events(context_id);
CREATE INDEX IF NOT EXISTS idx_events_chat_type     ON events(chat_id, type);
CREATE INDEX IF NOT EXISTS idx_events_remind_at     ON events(remind_at);
CREATE INDEX IF NOT EXISTS idx_events_completed_at  ON events(completed_at);

-- Частые фильтры в бот-командах
CREATE INDEX IF NOT EXISTS idx_events_chat_type_status
  ON events(chat_id, type, status);
CREATE INDEX IF NOT EXISTS idx_events_chat_assignee_status
  ON events(chat_id, assignee_id, status);

-- Дедуп исходных сообщений: одно событие на один Telegram message в рамках чата/топика
CREATE UNIQUE INDEX IF NOT EXISTS ux_events_src_msg
  ON events(chat_id, src_thread_id, src_message_id)
  WHERE src_message_id IS NOT NULL;

-- Поиск по описанию (FTS + ILIKE ускорение)
CREATE INDEX IF NOT EXISTS idx_events_desc_fts
  ON events USING GIN (to_tsvector('russian', public.unaccent_immutable(coalesce(description, ''))));
CREATE INDEX IF NOT EXISTS idx_events_desc_trgm
  ON events USING GIN (description gin_trgm_ops);

-- ───────────────────────────── Notifications (лог напоминаний) ────────
CREATE TABLE IF NOT EXISTS notifications (
  id           SERIAL PRIMARY KEY,
  event_id     INT REFERENCES events(id) ON DELETE CASCADE,
  kind         TEXT NOT NULL DEFAULT 'due',          -- due | hour_before | custom
  channel      TEXT NOT NULL DEFAULT 'telegram',
  delivered    BOOLEAN NOT NULL DEFAULT FALSE,
  delivered_at TIMESTAMPTZ,
  payload      JSONB,
  created_at   TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_notif_event        ON notifications(event_id);
CREATE INDEX IF NOT EXISTS idx_notif_delivered    ON notifications(delivered);
CREATE INDEX IF NOT EXISTS idx_notif_delivered_at ON notifications(delivered_at);

-- ───────────────────────────── Knowledge Base ──────────────────────────
CREATE TABLE IF NOT EXISTS knowledge_base (
  id               SERIAL PRIMARY KEY,
  question         TEXT NOT NULL,                       -- условие/вопрос/ситуация
  solution         TEXT NOT NULL,                       -- готовое решение
  tags             TEXT[] DEFAULT '{}',                 -- ключевые слова
  related_event_id INT REFERENCES events(id) ON DELETE SET NULL,
  related_task_id  INT REFERENCES tasks(task_id) ON DELETE SET NULL,
  author_id        BIGINT REFERENCES users(id) ON DELETE SET NULL,
  created_at       TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_kb_tags
  ON knowledge_base USING GIN (tags);
CREATE INDEX IF NOT EXISTS idx_kb_question_fts
  ON knowledge_base USING GIN (to_tsvector('russian', public.unaccent_immutable(coalesce(question, ''))));
CREATE INDEX IF NOT EXISTS idx_kb_solution_fts
  ON knowledge_base USING GIN (to_tsvector('russian', public.unaccent_immutable(coalesce(solution, ''))));
CREATE INDEX IF NOT EXISTS idx_kb_solution_trgm
  ON knowledge_base USING GIN (solution gin_trgm_ops);

-- Лог использования подсказок БЗ для аналитики
CREATE TABLE IF NOT EXISTS knowledge_hits (
  id         SERIAL PRIMARY KEY,
  kb_id      INT REFERENCES knowledge_base(id) ON DELETE CASCADE,
  chat_id    BIGINT REFERENCES chats(id) ON DELETE CASCADE,
  user_id    BIGINT REFERENCES users(id) ON DELETE SET NULL,
  event_id   INT REFERENCES events(id) ON DELETE SET NULL,
  accepted   BOOLEAN,                          -- пользователь принял решение или нет
  created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_kh_kb   ON knowledge_hits(kb_id);
CREATE INDEX IF NOT EXISTS idx_kh_chat ON knowledge_hits(chat_id);
CREATE INDEX IF NOT EXISTS idx_kh_user ON knowledge_hits(user_id);

-- ───────────────────────────── Views (быстрые выборки) ─────────────────
CREATE OR REPLACE VIEW v_tasks_active AS
SELECT id, created_by, assignee_id, chat_id, context_id, description, remind_at, status, created_at, updated_at
FROM events
WHERE type = 'task' AND status IN ('active','pending');

CREATE OR REPLACE VIEW v_reminders_active AS
SELECT id, created_by, assignee_id, chat_id, context_id, description, remind_at, status, created_at, updated_at
FROM events
WHERE type = 'reminder' AND status = 'active';

-- ───────────────────────────── Helper functions ────────────────────────

-- Быстрый поиск по БЗ (FTS + trigram), с оценкой релевантности
CREATE OR REPLACE FUNCTION kb_search(q TEXT, lim INT DEFAULT 5)
RETURNS TABLE(id INT, question TEXT, solution TEXT, rank REAL)
LANGUAGE sql STABLE AS $$
  WITH qv AS (
    SELECT plainto_tsquery('russian', public.unaccent_immutable(q)) AS tsq
  )
  SELECT k.id,
         k.question,
         k.solution,
         (ts_rank_cd(to_tsvector('russian', public.unaccent_immutable(k.question)), qv.tsq) * 0.6 +
          ts_rank_cd(to_tsvector('russian', public.unaccent_immutable(k.solution)), qv.tsq) * 0.4 +
          GREATEST(similarity(k.question, q), similarity(k.solution, q)) * 0.5) AS rank
  FROM knowledge_base k, qv
  WHERE to_tsvector('russian', public.unaccent_immutable(k.question)) @@ qv.tsq
     OR to_tsvector('russian', public.unaccent_immutable(k.solution)) @@ qv.tsq
     OR k.question ILIKE '%'||q||'%' OR k.solution ILIKE '%'||q||'%'
  ORDER BY rank DESC
  LIMIT lim;
$$;

-- Логирование использования записи БЗ (для аналитики)
CREATE OR REPLACE FUNCTION kb_log_hit(p_kb_id INT, p_chat BIGINT, p_user BIGINT, p_event INT, p_accepted BOOLEAN)
RETURNS VOID
LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO knowledge_hits(kb_id, chat_id, user_id, event_id, accepted)
  VALUES (p_kb_id, p_chat, p_user, p_event, p_accepted);
END;
$$;

-- Upsert связи user<->chat при активности
CREATE OR REPLACE FUNCTION upsert_users_chats(p_user BIGINT, p_chat BIGINT)
RETURNS VOID
LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO users_chats(user_id, chat_id, last_active)
  VALUES (p_user, p_chat, now())
  ON CONFLICT (user_id, chat_id)
  DO UPDATE SET last_active = EXCLUDED.last_active;
END;
$$;

-- ───────────────────── Triggers (Events) — служебные ──────────────────

-- 0) BEFORE INSERT/UPDATE: валидация консистентности чата и контекста, нормализация src_*
CREATE OR REPLACE FUNCTION trg_events_validate()
RETURNS TRIGGER
LANGUAGE plpgsql AS $$
DECLARE
  ctx_chat BIGINT;
BEGIN
  -- если есть контекст, chat_id должен совпадать с chat_id контекста
  IF NEW.context_id IS NOT NULL THEN
    SELECT c.chat_id INTO ctx_chat FROM context c WHERE c.context_id = NEW.context_id;
    IF ctx_chat IS NULL THEN
      RAISE EXCEPTION 'Context % not found', NEW.context_id;
    END IF;
    IF NEW.chat_id IS DISTINCT FROM ctx_chat THEN
      RAISE EXCEPTION 'events.chat_id (%) must equal context.chat_id (%) for context_id=%',
        NEW.chat_id, ctx_chat, NEW.context_id;
    END IF;
    -- если не задан src_thread_id, возьмём из контекста
    IF NEW.src_thread_id IS NULL THEN
      SELECT c.thread_id INTO NEW.src_thread_id FROM context c WHERE c.context_id = NEW.context_id;
    END IF;
  END IF;

  -- нормализуем src_chat_id
  IF NEW.src_chat_id IS NULL THEN
    NEW.src_chat_id := NEW.chat_id;
  END IF;

  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_events_validate_biu ON events;
CREATE TRIGGER trg_events_validate_biu
BEFORE INSERT OR UPDATE ON events
FOR EACH ROW EXECUTE FUNCTION trg_events_validate();

-- 1) BEFORE INSERT/UPDATE: timestamps + completed_at при переходе в done
CREATE OR REPLACE FUNCTION trg_events_timestamps()
RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'INSERT' THEN
    NEW.created_at := COALESCE(NEW.created_at, now());
    NEW.updated_at := COALESCE(NEW.updated_at, NEW.created_at);
    IF NEW.status = 'done' AND NEW.completed_at IS NULL THEN
      NEW.completed_at := now();
    END IF;
  ELSIF TG_OP = 'UPDATE' THEN
    NEW.updated_at := now();
    IF NEW.status = 'done' AND (OLD.status IS DISTINCT FROM 'done') THEN
      NEW.completed_at := now();
    ELSIF NEW.status IS DISTINCT FROM 'done' AND OLD.status = 'done' THEN
      NEW.completed_at := NULL;
    END IF;
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_events_timestamps_biu ON events;
CREATE TRIGGER trg_events_timestamps_biu
BEFORE INSERT OR UPDATE ON events
FOR EACH ROW EXECUTE FUNCTION trg_events_timestamps();

-- 2) BEFORE INSERT: авто-расчёт remind_at по auto_deadline_interval (если не задан)
CREATE OR REPLACE FUNCTION trg_events_autodeadline()
RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.remind_at IS NULL AND NEW.auto_deadline_interval IS NOT NULL THEN
    NEW.remind_at := COALESCE(NEW.event_time, NEW.created_at, now()) + NEW.auto_deadline_interval;
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_events_autodeadline_bi ON events;
CREATE TRIGGER trg_events_autodeadline_bi
BEFORE INSERT ON events
FOR EACH ROW EXECUTE FUNCTION trg_events_autodeadline();

-- 3) AFTER INSERT: апдейт активности users_chats для created_by и assignee_id
CREATE OR REPLACE FUNCTION trg_events_touch_activity()
RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.created_by IS NOT NULL THEN
    PERFORM upsert_users_chats(NEW.created_by, NEW.chat_id);
  END IF;
  IF NEW.assignee_id IS NOT NULL THEN
    PERFORM upsert_users_chats(NEW.assignee_id, NEW.chat_id);
  END IF;
  RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS trg_events_touch_activity_ai ON events;
CREATE TRIGGER trg_events_touch_activity_ai
AFTER INSERT ON events
FOR EACH ROW EXECUTE FUNCTION trg_events_touch_activity();

-- 4) AFTER INSERT: обновление «последнего сообщения» в контексте
CREATE OR REPLACE FUNCTION trg_events_touch_context()
RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.context_id IS NOT NULL THEN
    UPDATE context SET last_message = now() WHERE context_id = NEW.context_id;
  END IF;
  RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS trg_events_touch_context_ai ON events;
CREATE TRIGGER trg_events_touch_context_ai
AFTER INSERT ON events
FOR EACH ROW EXECUTE FUNCTION trg_events_touch_context();

-- ────────────────────────── Triggers (Tasks legacy) ────────────────────
CREATE OR REPLACE FUNCTION trg_tasks_timestamps()
RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'INSERT' THEN
    NEW.created_at := COALESCE(NEW.created_at, now());
    NEW.updated_at := COALESCE(NEW.updated_at, NEW.created_at);
  ELSIF TG_OP = 'UPDATE' THEN
    NEW.updated_at := now();
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_tasks_timestamps_biu ON tasks;
CREATE TRIGGER trg_tasks_timestamps_biu
BEFORE INSERT OR UPDATE ON tasks
FOR EACH ROW EXECUTE FUNCTION trg_tasks_timestamps();

-- ─────────── AFTER INSERT/UPDATE notifications: пометить событие notified ───────
CREATE OR REPLACE FUNCTION trg_notifications_flag_event()
RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
  UPDATE events
     SET status = 'notified'
   WHERE id = NEW.event_id
     AND status = 'active';
  RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS trg_notifications_flag_event_aiu ON notifications;
CREATE TRIGGER trg_notifications_flag_event_aiu
AFTER INSERT OR UPDATE OF delivered ON notifications
FOR EACH ROW
WHEN (NEW.delivered IS TRUE AND COALESCE(NEW.kind,'due') = 'due')
EXECUTE FUNCTION trg_notifications_flag_event();

-- ───────────────────────────── Seed chats (пример) ─────────────────────
INSERT INTO chats (id, title, profile) VALUES
  (-1001661365884, 'Офис менеджеры',  'main'),
  (-1001493878427, 'Руководство',     'head'),
  (-1001881293994, 'Project Manager', 'pm'),
  (-1002349031389, 'Отчет по работам','bild'),
  (-1001740989505, 'Проектный отдел', 'project'),
  (-1001457326458, 'Общий чат',       'cowork')
ON CONFLICT (id) DO NOTHING;

-- Пример добавления топика:
-- INSERT INTO context (chat_id, thread_id, topic, profile)
-- VALUES (-1001661365884, 42, 'Входящие заявки', 'сервис');

-- =============================================================================
-- END
-- =============================================================================
