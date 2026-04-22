-- Тестовые данные (>=10 строк в каждой таблице). Пароль для всех демо-пользователей: demo123 (bcrypt ниже).
-- Выполнять после schema.sql от имени суперпользователя (владельца объектов).

BEGIN;

SET search_path TO app;

TRUNCATE app.tasks, app.goals, app.users RESTART IDENTITY CASCADE;

-- Один и тот же bcrypt-хеш для пароля demo123 (см. приложение при регистрации).
INSERT INTO app.users (login, password_hash, first_name, last_name)
VALUES
    (
        'user01@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Alice',
        'One'
    ),
    (
        'user02@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Bob',
        'Two'
    ),
    (
        'user03@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Carol',
        'Three'
    ),
    (
        'user04@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Dan',
        'Four'
    ),
    (
        'user05@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Eve',
        'Five'
    ),
    (
        'user06@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Frank',
        'Six'
    ),
    (
        'user07@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Grace',
        'Seven'
    ),
    (
        'user08@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Henry',
        'Eight'
    ),
    (
        'user09@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Ivy',
        'Nine'
    ),
    (
        'user10@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Jack',
        'Ten'
    ),
    (
        'user11@demo.lc',
        '$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG',
        'Karen',
        'Eleven'
    );

INSERT INTO app.goals (owner_id, title)
SELECT id, v.title
FROM (VALUES
    (1, 'Цель A1'),
    (1, 'Цель A2'),
    (2, 'Цель B1'),
    (2, 'Цель B2'),
    (3, 'Цель C1'),
    (3, 'Цель C2'),
    (4, 'Цель D1'),
    (5, 'Цель E1'),
    (6, 'Цель F1'),
    (7, 'Цель G1'),
    (8, 'Цель H1')
) AS v (owner_id, title)
JOIN app.users u ON u.id = v.owner_id;

INSERT INTO app.tasks (goal_id, owner_id, title, status)
SELECT g.id, g.owner_id, v.title, v.status::text
FROM (VALUES
    (1, 'Задача 1', 'new'),
    (2, 'Задача 2', 'in_progress'),
    (3, 'Задача 3', 'done'),
    (4, 'Задача 4', 'new'),
    (5, 'Задача 5', 'in_progress'),
    (6, 'Задача 6', 'done'),
    (7, 'Задача 7', 'new'),
    (8, 'Задача 8', 'new'),
    (9, 'Задача 9', 'in_progress'),
    (10, 'Задача 10', 'done'),
    (11, 'Задача 11', 'new')
) AS v (goal_id, title, status)
JOIN app.goals g ON g.id = v.goal_id;

COMMIT;
