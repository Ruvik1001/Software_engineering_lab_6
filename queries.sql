-- SQL-аналоги операций API варианта 10 (планирование задач).
-- Параметры обозначены как :name (стиль ORM) или $1..$n (psql); для EXPLAIN подставьте конкретные значения.

-- 1) Регистрация (auth_service): вставить исполнителя с bcrypt-хешем пароля.
-- INSERT INTO app.users (login, password_hash, first_name, last_name)
-- VALUES (:login, :password_hash, :first_name, :last_name)
-- RETURNING id, login, first_name, last_name;

-- 2) Логин: найти пользователя по логину (пароль проверяется в приложении через bcrypt).
-- SELECT id, login, password_hash, first_name, last_name FROM app.users WHERE login = :login;

-- 3) Поиск по логину (user_service).
-- SELECT id, login, first_name, last_name FROM app.users WHERE login = :login;

-- 4) Поиск по маске имени/фамилии (как в API — подстрока без учёта регистра).
-- SELECT id, login, first_name, last_name
-- FROM app.users
-- WHERE lower(first_name || ' ' || last_name) LIKE '%' || lower(:mask) || '%';

-- Альтернатива с оператором pg_trgm (использует idx_users_fullname_trgm при типичных шаблонах):
-- SELECT id, login, first_name, last_name
-- FROM app.users
-- WHERE (first_name || ' ' || last_name) ILIKE '%' || :mask || '%';

-- 5) Создание цели.
-- INSERT INTO app.goals (owner_id, title) VALUES (:owner_id, :title) RETURNING id, owner_id, title;

-- 6) Список целей исполнителя.
-- SELECT id, title, owner_id FROM app.goals WHERE owner_id = :owner_id ORDER BY id;

-- 7) Создание задачи (после проверки в приложении, что цель принадлежит исполнителю).
-- INSERT INTO app.tasks (goal_id, owner_id, title, status)
-- VALUES (:goal_id, :owner_id, :title, COALESCE(:status, 'new'))
-- RETURNING id, goal_id, owner_id, title, status;

-- 8) Список задач цели для исполнителя.
-- SELECT id, goal_id, owner_id, title, status
-- FROM app.tasks
-- WHERE goal_id = :goal_id AND owner_id = :owner_id
-- ORDER BY id;

-- 9) Обновление статуса задачи (только «своя» задача — фильтр owner_id в WHERE).
-- UPDATE app.tasks
-- SET status = :status
-- WHERE id = :task_id AND owner_id = :owner_id
-- RETURNING id, goal_id, owner_id, title, status;
