-- Example data dump for initial Postgres content
INSERT INTO users (id, username, first_name, last_name)
VALUES (1, 'demo', 'Demo', 'User')
ON CONFLICT DO NOTHING;
