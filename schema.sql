-- Схема БД для варианта 10 (планирование задач), лабораторная работа №3.
-- Идемпотентное пересоздание объектов приложения (схема app и роли сервисов).
-- Пароли ролей совпадают с backend/*_service/.env_example (учебные значения).

BEGIN;

CREATE EXTENSION IF NOT EXISTS pg_trgm;

DROP SCHEMA IF EXISTS app CASCADE;

DROP ROLE IF EXISTS planner_task;
DROP ROLE IF EXISTS planner_goal;
DROP ROLE IF EXISTS planner_user;
DROP ROLE IF EXISTS planner_auth;

CREATE ROLE planner_auth LOGIN PASSWORD 'planner_auth_dev';
CREATE ROLE planner_user LOGIN PASSWORD 'planner_user_dev';
CREATE ROLE planner_goal LOGIN PASSWORD 'planner_goal_dev';
CREATE ROLE planner_task LOGIN PASSWORD 'planner_task_dev';

CREATE SCHEMA app AUTHORIZATION postgres;

-- Исполнитель: единая таблица для auth (учётные данные) и user_service (профиль без доступа к хешу в SELECT).
CREATE TABLE app.users (
    id BIGSERIAL PRIMARY KEY,
    login VARCHAR(320) NOT NULL,
    password_hash TEXT NOT NULL,
    first_name VARCHAR(64) NOT NULL,
    last_name VARCHAR(64) NOT NULL,
    CONSTRAINT users_login_unique UNIQUE (login),
    CONSTRAINT users_login_nonempty_chk CHECK (char_length(trim(login)) >= 3),
    CONSTRAINT users_names_nonempty_chk CHECK (
        length(trim(first_name)) > 0 AND length(trim(last_name)) > 0
    )
);

CREATE INDEX idx_users_login_lower ON app.users (lower(login));
CREATE INDEX idx_users_fullname_trgm ON app.users USING gin ((first_name || ' ' || last_name) gin_trgm_ops);

COMMENT ON TABLE app.users IS 'Исполнители: учётная запись и профиль (упрощённо без отдельного календаря).';

CREATE TABLE app.goals (
    id BIGSERIAL PRIMARY KEY,
    owner_id BIGINT NOT NULL REFERENCES app.users (id) ON DELETE CASCADE,
    title VARCHAR(512) NOT NULL,
    CONSTRAINT goals_title_nonempty_chk CHECK (length(trim(title)) > 0)
);

CREATE INDEX idx_goals_owner_id ON app.goals (owner_id);

COMMENT ON TABLE app.goals IS 'Цели исполнителя (в полной модели принадлежали бы календарю).';

CREATE TABLE app.tasks (
    id BIGSERIAL PRIMARY KEY,
    goal_id BIGINT NOT NULL REFERENCES app.goals (id) ON DELETE CASCADE,
    owner_id BIGINT NOT NULL REFERENCES app.users (id) ON DELETE CASCADE,
    title VARCHAR(512) NOT NULL,
    status VARCHAR(32) NOT NULL,
    CONSTRAINT tasks_status_chk CHECK (status IN ('new', 'in_progress', 'done')),
    CONSTRAINT tasks_title_nonempty_chk CHECK (length(trim(title)) > 0)
);

CREATE INDEX idx_tasks_goal_id ON app.tasks (goal_id);
CREATE INDEX idx_tasks_owner_id ON app.tasks (owner_id);
CREATE INDEX idx_tasks_goal_owner ON app.tasks (goal_id, owner_id);

COMMENT ON TABLE app.tasks IS 'Задачи в рамках цели.';

-- Права: отдельные роли на сервис (минимально необходимые привилегии).
GRANT USAGE ON SCHEMA app TO planner_auth, planner_user, planner_goal, planner_task;

GRANT SELECT, INSERT, UPDATE, DELETE ON app.users TO planner_auth;

GRANT SELECT (id, login, first_name, last_name) ON app.users TO planner_user;
GRANT INSERT (login, password_hash, first_name, last_name) ON app.users TO planner_user;
GRANT UPDATE (first_name, last_name) ON app.users TO planner_user;

GRANT SELECT (id) ON app.users TO planner_goal, planner_task;

GRANT SELECT, INSERT, UPDATE, DELETE ON app.goals TO planner_goal;

GRANT SELECT, INSERT, UPDATE, DELETE ON app.tasks TO planner_task;
GRANT SELECT (id, owner_id) ON app.goals TO planner_task;

GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA app TO planner_auth, planner_user, planner_goal, planner_task;
ALTER DEFAULT PRIVILEGES IN SCHEMA app GRANT USAGE, SELECT ON SEQUENCES TO planner_auth, planner_user,
    planner_goal, planner_task;

COMMIT;
