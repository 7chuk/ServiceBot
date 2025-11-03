-- =============================================================================
-- MOSCOS service bot — schema_full.sql (v1.7.0, idempotent)
-- =============================================================================

-- Расширения для поиска/сходства
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;

-- Удобные IMMUTABLE-обёртки вокруг unaccent
CREATE OR REPLACE FUNCTION public.unaccent_immutable(text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $$ SELECT unaccent('unaccent', $1) $$;

CREATE OR REPLACE FUNCTION public.unaccent_immutable(regdictionary, text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $$ SELECT unaccent($1, $2) $$;

-- =============================================================================
-- Пользователи / Чаты / Форум-темы
-- =============================================================================

-- Пользователи Telegram
CREATE TABLE IF NOT EXISTS users (
  id         BIGINT PRIMARY KEY,
  username   TEXT,
  first_name TEXT,
  last_name  TEXT,
  joined_at  TIMESTAMPTZ DEFAULT now()
);

-- Подключённые чаты
CREATE TABLE IF NOT EXISTS chats (
  id          BIGINT PRIMARY KEY,
  title       TEXT,
  profile     TEXT,
  added_at    TIMESTAMPTZ DEFAULT now(),
  description TEXT
);
-- Идемпотентное добавление нового столбца (для уже существующих БД)
ALTER TABLE IF EXISTS chats ADD COLUMN IF NOT EXISTS description TEXT;

-- Форум-темы (маппинг категорий → thread_id хаба)
CREATE TABLE IF NOT EXISTS tg_topics (
  id               BIGSERIAL PRIMARY KEY,
  target_chat_id   BIGINT NOT NULL,
  thread_id        BIGINT NOT NULL,
  name             TEXT   NOT NULL DEFAULT '',
  legacy_chat_id   BIGINT,
  category_key     TEXT,
  status           TEXT   NOT NULL DEFAULT 'active' CHECK (status IN ('active','closed')),
  description      TEXT   NOT NULL DEFAULT '',
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(target_chat_id, thread_id)
);
ALTER TABLE IF EXISTS tg_topics ADD COLUMN IF NOT EXISTS description TEXT NOT NULL DEFAULT '';

-- =============================================================================
-- Проекты / Участники / Память / Сообщения / Файлы
-- =============================================================================

-- Проекты
CREATE TABLE IF NOT EXISTS projects (
  project_key  TEXT PRIMARY KEY,
  title        TEXT,
  crm_ref      TEXT,
  meta         JSONB NOT NULL DEFAULT '{}',
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Связи «проект ↔ участник»
CREATE TABLE IF NOT EXISTS project_people (
  project_key TEXT REFERENCES projects(project_key),
  user_id     BIGINT REFERENCES users(id) ON DELETE CASCADE,
  role        TEXT,
  weight      NUMERIC DEFAULT 0,
  PRIMARY KEY (project_key, user_id)
);

-- Факты проекта
CREATE TABLE IF NOT EXISTS project_facts (
  id            BIGSERIAL PRIMARY KEY,
  project_key   TEXT REFERENCES projects(project_key),
  kind          TEXT NOT NULL,          -- goal|requirement|decision|risk|note
  text          TEXT NOT NULL,
  source_msg_id BIGINT,
  thread_id     BIGINT,
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- Сырые сообщения
CREATE TABLE IF NOT EXISTS tg_messages (
  id                   BIGSERIAL PRIMARY KEY,
  target_chat_id       BIGINT NOT NULL,
  thread_id            BIGINT,
  tg_message_id        BIGINT NOT NULL,
  from_user_id         BIGINT,
  from_username        TEXT,
  sent_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
  text                 TEXT,
  reply_to_message_id  BIGINT,
  project_keys         TEXT[] NOT NULL DEFAULT '{}',
  kind                 TEXT CHECK (kind IN ('message','task','decision','risk','requirement','deadline','note')),
  entities             JSONB NOT NULL DEFAULT '{}',
  UNIQUE(target_chat_id, tg_message_id)
);

-- Привязанные файлы (вложенные фото/документы)
CREATE TABLE IF NOT EXISTS tg_files (
  id            BIGSERIAL PRIMARY KEY,
  tg_message_pk BIGINT REFERENCES tg_messages(id) ON DELETE CASCADE,
  file_id       TEXT NOT NULL,
  file_unique   TEXT,
  type          TEXT NOT NULL,         -- photo|document|other
  file_name     TEXT,
  mime          TEXT,
  size          BIGINT,
  meta          JSONB NOT NULL DEFAULT '{}',
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- =============================================================================
-- Задачи / Решения / Риски / Срезы / CRM-привязки
-- =============================================================================

-- Задачи
CREATE TABLE IF NOT EXISTS tasks (
  id            BIGSERIAL PRIMARY KEY,
  project_key   TEXT REFERENCES projects(project_key),
  title         TEXT NOT NULL,
  description   TEXT,
  source_msg_id BIGINT REFERENCES tg_messages(id) ON DELETE SET NULL,
  thread_id     BIGINT,
  assignee_id   BIGINT,
  due_date      TIMESTAMPTZ,
  status        TEXT NOT NULL DEFAULT 'todo' CHECK (status IN ('todo','in_progress','blocked','done','cancelled')),
  type          TEXT,                 -- generic|procurement|logistics|approval|access|incident|docflow
  meta          JSONB NOT NULL DEFAULT '{}',
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Решения
CREATE TABLE IF NOT EXISTS decisions (
  id            BIGSERIAL PRIMARY KEY,
  project_key   TEXT REFERENCES projects(project_key),
  text          TEXT NOT NULL,
  decided_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  decided_by    BIGINT,
  source_msg_id BIGINT REFERENCES tg_messages(id) ON DELETE SET NULL,
  thread_id     BIGINT
);

-- Риски
CREATE TABLE IF NOT EXISTS risks (
  id            BIGSERIAL PRIMARY KEY,
  project_key   TEXT REFERENCES projects(project_key),
  text          TEXT NOT NULL,
  severity      TEXT CHECK (severity IN ('low','medium','high')) DEFAULT 'medium',
  source_msg_id BIGINT REFERENCES tg_messages(id) ON DELETE SET NULL,
  thread_id     BIGINT,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Сводки проекта (история)
CREATE TABLE IF NOT EXISTS project_snapshots (
  project_key TEXT REFERENCES projects(project_key),
  snapshot_at TIMESTAMPTZ NOT NULL,
  summary     TEXT,
  risks       JSONB NOT NULL DEFAULT '[]',
  next_steps  JSONB NOT NULL DEFAULT '[]',
  PRIMARY KEY (project_key, snapshot_at)
);

-- CRM-биндинги (опционально)
CREATE TABLE IF NOT EXISTS crm_bindings (
  project_key  TEXT REFERENCES projects(project_key),
  crm_system   TEXT NOT NULL,
  crm_project  TEXT NOT NULL,
  enabled      BOOLEAN NOT NULL DEFAULT FALSE,
  field_map    JSONB NOT NULL DEFAULT '{}',
  PRIMARY KEY (project_key, crm_system)
);

-- =============================================================================
-- База знаний / Хиты / Векторный скелет
-- =============================================================================

CREATE TABLE IF NOT EXISTS knowledge_base (
  id               SERIAL PRIMARY KEY,
  question         TEXT NOT NULL,
  solution         TEXT NOT NULL,
  tags             TEXT[] DEFAULT '{}',
  related_task_id  BIGINT REFERENCES tasks(id) ON DELETE SET NULL,
  author_id        BIGINT REFERENCES users(id) ON DELETE SET NULL,
  created_at       TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS knowledge_hits (
  id          SERIAL PRIMARY KEY,
  kb_id       INT REFERENCES knowledge_base(id) ON DELETE CASCADE,
  project_key TEXT REFERENCES projects(project_key),
  thread_id   BIGINT,
  user_id     BIGINT REFERENCES users(id) ON DELETE SET NULL,
  task_id     BIGINT REFERENCES tasks(id) ON DELETE SET NULL,
  accepted    BOOLEAN,
  created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS kb_embeddings (
  kb_id    INT PRIMARY KEY REFERENCES knowledge_base(id) ON DELETE CASCADE,
  model    TEXT NOT NULL,
  dim      INT NOT NULL,
  vector   BYTEA NOT NULL
);

-- =============================================================================
-- События (для /mytasks)
-- =============================================================================

CREATE TABLE IF NOT EXISTS events (
  id          BIGSERIAL PRIMARY KEY,
  type        TEXT NOT NULL,          -- task|reminder
  description TEXT,
  assignee_id BIGINT,
  created_by  BIGINT,
  remind_at   TIMESTAMPTZ,
  status      TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','notified','done','cancelled')),
  created_at  TIMESTAMPTZ DEFAULT now()
);

-- =============================================================================
-- Реестры согласований / закупок / логистики / окон доступа
-- =============================================================================

-- Согласования
CREATE TABLE IF NOT EXISTS approvals (
  id            BIGSERIAL PRIMARY KEY,
  project_key   TEXT REFERENCES projects(project_key),
  kind          TEXT NOT NULL,        -- МГГТ|КГС|ТУ|ВК|ОДН|Коллектор
  status        TEXT NOT NULL DEFAULT 'draft',
  due           TIMESTAMPTZ,
  ext_ref       TEXT,
  files         JSONB NOT NULL DEFAULT '[]',
  comments      TEXT,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);

-- Закупки
CREATE TABLE IF NOT EXISTS procurements (
  id            BIGSERIAL PRIMARY KEY,
  project_key   TEXT REFERENCES projects(project_key),
  supplier      TEXT,
  status        TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','in_system','approved','paid','shipped','delivered')),
  due           TIMESTAMPTZ,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS proc_positions (
  id             BIGSERIAL PRIMARY KEY,
  procurement_id BIGINT REFERENCES procurements(id) ON DELETE CASCADE,
  name           TEXT,
  url            TEXT,
  qty            NUMERIC,
  unit           TEXT,
  price          NUMERIC,
  meta           JSONB NOT NULL DEFAULT '{}'
);

-- Логистика
CREATE TABLE IF NOT EXISTS logistics (
  id            BIGSERIAL PRIMARY KEY,
  project_key   TEXT REFERENCES projects(project_key),
  type          TEXT NOT NULL,        -- вывоз|доставка|чернозем|ограждения|трубы
  date_from     TIMESTAMPTZ,
  date_to       TIMESTAMPTZ,
  contact       TEXT,
  note          TEXT,
  status        TEXT NOT NULL DEFAULT 'planned' CHECK (status IN ('planned','in_progress','done','cancelled')),
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- Окна доступа
CREATE TABLE IF NOT EXISTS access_windows (
  id            BIGSERIAL PRIMARY KEY,
  project_key   TEXT REFERENCES projects(project_key),
  location      TEXT,
  window_from   TIMESTAMPTZ,
  window_to     TIMESTAMPTZ,
  authority     TEXT,
  requires_itr  BOOLEAN NOT NULL DEFAULT FALSE,
  status        TEXT NOT NULL DEFAULT 'requested' CHECK (status IN ('requested','approved','expired','cancelled')),
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- =============================================================================
-- Диалоговые сессии (персональный контекст) / Сообщения / Память
-- =============================================================================

CREATE TABLE IF NOT EXISTS dm_sessions (
  id         BIGSERIAL PRIMARY KEY,
  chat_id    BIGINT NOT NULL,
  thread_id  BIGINT,
  user_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  is_active  BOOLEAN NOT NULL DEFAULT TRUE,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS dm_messages (
  id            BIGSERIAL PRIMARY KEY,
  session_id    BIGINT NOT NULL REFERENCES dm_sessions(id) ON DELETE CASCADE,
  role          TEXT    NOT NULL CHECK (role IN ('user','assistant')),
  text          TEXT    NOT NULL,
  tg_message_id BIGINT,
  ts            TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Память диалогов (простые заметки по сессиям/юзеру)
CREATE TABLE IF NOT EXISTS dm_memory (
  id        BIGSERIAL PRIMARY KEY,
  user_id   BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  chat_id   BIGINT NOT NULL,
  thread_id BIGINT,
  note      TEXT   NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- =============================================================================
-- Индексы
-- =============================================================================

CREATE INDEX IF NOT EXISTS idx_tg_messages_thread       ON tg_messages(thread_id);
CREATE INDEX IF NOT EXISTS idx_tg_messages_project_keys ON tg_messages USING GIN (project_keys);
CREATE INDEX IF NOT EXISTS idx_tg_messages_text_trgm    ON tg_messages USING GIN (text gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_tg_messages_text_fts     ON tg_messages USING GIN (to_tsvector('russian', public.unaccent_immutable(coalesce(text,''))));

CREATE INDEX IF NOT EXISTS idx_tg_files_msg             ON tg_files(tg_message_pk);
CREATE INDEX IF NOT EXISTS idx_tg_files_type            ON tg_files(type);

CREATE INDEX IF NOT EXISTS idx_tasks_project_key   ON tasks(project_key);
CREATE INDEX IF NOT EXISTS idx_tasks_status        ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_due_date      ON tasks(due_date);
CREATE INDEX IF NOT EXISTS idx_tasks_thread        ON tasks(thread_id);
CREATE INDEX IF NOT EXISTS idx_tasks_type          ON tasks(type);

CREATE INDEX IF NOT EXISTS idx_approvals_project   ON approvals(project_key);
CREATE INDEX IF NOT EXISTS idx_approvals_due       ON approvals(due);
CREATE INDEX IF NOT EXISTS idx_approvals_status    ON approvals(status);

CREATE INDEX IF NOT EXISTS idx_procurements_project ON procurements(project_key);
CREATE INDEX IF NOT EXISTS idx_procurements_status  ON procurements(status);
CREATE INDEX IF NOT EXISTS idx_procurements_due     ON procurements(due);

CREATE INDEX IF NOT EXISTS idx_proc_positions_proc  ON proc_positions(procurement_id);

CREATE INDEX IF NOT EXISTS idx_logistics_project    ON logistics(project_key);
CREATE INDEX IF NOT EXISTS idx_logistics_dates      ON logistics(date_from, date_to);

CREATE INDEX IF NOT EXISTS idx_access_project       ON access_windows(project_key);
CREATE INDEX IF NOT EXISTS idx_access_window        ON access_windows(window_from, window_to);

CREATE INDEX IF NOT EXISTS idx_dm_sessions_user_chat_thread
  ON dm_sessions(user_id, chat_id, thread_id);

CREATE INDEX IF NOT EXISTS idx_dm_messages_session_ts
  ON dm_messages(session_id, ts);

CREATE INDEX IF NOT EXISTS idx_dm_memory_user_chat_thread
  ON dm_memory(user_id, chat_id, thread_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_events_status_remind
  ON events(status, remind_at);

CREATE INDEX IF NOT EXISTS idx_tg_topics_category
  ON tg_topics(target_chat_id, category_key);

-- =============================================================================
-- Вьюхи
-- =============================================================================

CREATE OR REPLACE VIEW v_tasks_due_soon AS
SELECT id, project_key, title, status, due_date, thread_id
  FROM tasks
 WHERE status IN ('todo','in_progress')
   AND due_date IS NOT NULL
 ORDER BY due_date ASC;

CREATE OR REPLACE VIEW v_project_last_msgs AS
SELECT m.project_keys, m.thread_id, max(m.sent_at) AS last_at
  FROM tg_messages m
 WHERE array_length(m.project_keys, 1) > 0
 GROUP BY m.project_keys, m.thread_id;

-- =============================================================================
-- Функции БЗ
-- =============================================================================

CREATE OR REPLACE FUNCTION kb_search(q TEXT, lim INT DEFAULT 5)
RETURNS TABLE(id INT, question TEXT, solution TEXT, rank REAL)
LANGUAGE sql STABLE AS $$
  WITH qv AS (SELECT plainto_tsquery('russian', public.unaccent_immutable(q)) AS tsq)
  SELECT k.id, k.question, k.solution,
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

CREATE OR REPLACE FUNCTION kb_log_hit(p_kb_id INT, p_project TEXT, p_thread BIGINT, p_user BIGINT, p_task BIGINT, p_accepted BOOLEAN)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO knowledge_hits(kb_id, project_key, thread_id, user_id, task_id, accepted)
  VALUES (p_kb_id, p_project, p_thread, p_user, p_task, p_accepted);
END;
$$;

-- =============================================================================
-- Триггеры обновления updated_at и диалогов
-- =============================================================================

-- tasks.updated_at
CREATE OR REPLACE FUNCTION trg_tasks_touch_updated()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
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

DROP TRIGGER IF EXISTS trg_tasks_touch_updated_biu ON tasks;
CREATE TRIGGER trg_tasks_touch_updated_biu
BEFORE INSERT OR UPDATE ON tasks
FOR EACH ROW EXECUTE FUNCTION trg_tasks_touch_updated();

-- Универсальная функция для обновления поля updated_at
CREATE OR REPLACE FUNCTION trg_touch_updated_generic()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END;
$$;

-- approvals.updated_at
DROP TRIGGER IF EXISTS trg_approvals_touch ON approvals;
CREATE TRIGGER trg_approvals_touch BEFORE UPDATE ON approvals
FOR EACH ROW EXECUTE FUNCTION trg_touch_updated_generic();

-- procurements.updated_at
DROP TRIGGER IF EXISTS trg_procurements_touch ON procurements;
CREATE TRIGGER trg_procurements_touch BEFORE UPDATE ON procurements
FOR EACH ROW EXECUTE FUNCTION trg_touch_updated_generic();

-- dm_sessions.updated_at при UPDATE
DROP TRIGGER IF EXISTS trg_dm_sessions_touch_bu ON dm_sessions;
CREATE TRIGGER trg_dm_sessions_touch_bu
BEFORE UPDATE ON dm_sessions
FOR EACH ROW EXECUTE FUNCTION trg_touch_updated_generic();

-- Авто-обновление updated_at сессии при вставке сообщения в dm_messages
CREATE OR REPLACE FUNCTION trg_dm_sessions_touch()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  UPDATE dm_sessions SET updated_at = now() WHERE id = NEW.session_id;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_dm_messages_touch_session ON dm_messages;
CREATE TRIGGER trg_dm_messages_touch_session
AFTER INSERT ON dm_messages
FOR EACH ROW EXECUTE FUNCTION trg_dm_sessions_touch();

-- =============================================================================
-- Конец файла
-- =============================================================================
