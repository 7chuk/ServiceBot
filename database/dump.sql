INSERT INTO users (id, username, first_name, last_name)
VALUES (1, 'demo_user', 'Demo', 'User')
ON CONFLICT (id) DO NOTHING;
