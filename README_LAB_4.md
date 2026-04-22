# Лабораторная работа №4: MongoDB и подключение API (вариант 10)

Это продолжение ЛР‑3 (см. `README_LAB_3.md`). В этой работе хранилище **заменено на MongoDB** при сохранении контрактов REST API и принципов чистой архитектуры.

## Вариант 10 — планирование задач

Сущности:
- пользователь (он же **исполнитель**)
- цель
- задача

API:
- создание нового пользователя
- поиск пользователя по логину
- поиск пользователя по маске имя+фамилия
- создание новой цели
- получение списка всех целей пользователя
- создание новой задачи на пути к цели
- получение всех задач цели
- изменение статуса задачи в цели

## Артефакты по заданию

- `schema_design.md` — документная модель + embedded/references
- `validation.js` — валидация `$jsonSchema` (коллекция `tasks`) + индексы
- `data.js` — тестовые данные (≥10 документов в каждой коллекции)
- `queries.js` — CRUD + примеры операторов + aggregation pipeline

## Запуск MongoDB + API (Docker Compose)

Поднять весь стек:

```bash
docker compose up --build
```

- MongoDB на хосте: `mongodb://127.0.0.1:27018`
- Прокси (точка входа): `http://127.0.0.1:8000`, Swagger: `http://127.0.0.1:8000/docs`

При **первом** запуске (когда том `planner_mongo_data` пуст) MongoDB выполнит:
- `validation.js` (создание коллекций, индексы, `$jsonSchema`)
- `data.js` (тестовые данные)

Если том уже существует, init-скрипты не запустятся. Чтобы переинициализировать “с нуля”:

```bash
docker compose down
docker volume rm software_engineering_lab_4_planner_mongo_data
docker compose up --build
```

(имя тома может отличаться — смотрите `docker volume ls`.)

## Примеры запросов в MongoDB

Запуск `queries.js`:

```bash
mongosh "mongodb://127.0.0.1:27018" < queries.js
```

## Переменные окружения сервисов

Сервисы `auth_service`, `user_service`, `goal_service`, `task_service` используют:
- `MONGODB_URI` (например `mongodb://mongo:27017` внутри compose)
- `MONGODB_DB` (по умолчанию `planner`)

## Тесты

Рекомендуемый способ (внутри compose, чтобы не зависеть от окружения хоста):

```bash
docker compose --profile test run --rm test_runner
```
