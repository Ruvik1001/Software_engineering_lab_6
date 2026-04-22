# Лабораторная работа №3: PostgreSQL и подключение API (вариант 10)

Проект продолжает микросервисную архитектуру лабораторной №2 (описание API и структуры см. в [README_LAB_2.md](README_LAB_2.md)). Данные пользователей, целей и задач хранятся в **PostgreSQL**; пароли — **bcrypt-хеши** в таблице `app.users`.

## Зачем упрощена предметная модель

В полной модели «как в жизни» цепочка **пользователь → календарь → цель → задача**: календарь принадлежит пользователю, цели привязаны к календарю, задачи — к целям. Для выполнения требований лабораторной №2–3 и варианта 10 в учебной схеме используется цепочка **пользователь → цель → задача** без отдельной сущности календаря. Это сознательное упрощение: фокус — на реляционной схеме, ролях БД, индексах, SQL и подключении существующего API. Несоответствие с «календарём» зафиксировано здесь и не ломает контракт REST.

## Инициализация БД при `docker compose up`

При **первом** запуске (когда том `planner_pg_data` ещё пуст) образ PostgreSQL выполняет скрипты из `/docker-entrypoint-initdb.d` в лексикографическом порядке: сначала [schema.sql](schema.sql) как `01-schema.sql`, затем [data.sql](data.sql) как `02-data.sql`. Это настраивается в [docker-compose.yml](docker-compose.yml).

Если том уже существует, init **не** повторяется. Чтобы заново применить SQL «с нуля», удалите том и поднимите стек снова, например:

```bash
docker compose down
docker volume rm software_engineering_lab_3_planner_pg_data
docker compose up -d
```

(имя тома может отличаться — смотрите `docker volume ls`.) Либо без удаления тома используйте [scripts/init_db.ps1](scripts/init_db.ps1) / [scripts/init_db.sh](scripts/init_db.sh) вручную.

## Сеть Docker Compose

Все сервисы подключены к одной сети **`planner_net`** (`driver: bridge`). Внутри сети контейнеры обращаются друг к другу по **имени сервиса** из [docker-compose.yml](docker-compose.yml): `postgres`, `auth_service`, `user_service`, `goal_service`, `task_service`, `notification_service`, `calendar_service`, `proxy_service` — так же, как в `backend/*/.env_example` и в URL прокси (`http://auth_service:8000` и т.д.). Сервис `test_runner` тоже в этой сети, чтобы ходить к `postgres` по имени.

Порты на хост проброшены в формате **`127.0.0.1:<host>:<container>`** (например `127.0.0.1:8000:8000` для прокси, `127.0.0.1:15432:5432` для PostgreSQL: с хоста подключайтесь к **`localhost:15432`**, внутри Compose по-прежнему `postgres:5432`). Порт **15432** выбран вместо 5432, чтобы реже сталкиваться с занятым портом или зарезервированным диапазоном Windows (Hyper-V).

## Артефакты SQL и документация по оптимизации

| Файл | Назначение |
|------|------------|
| [schema.sql](schema.sql) | Схема `app`, таблицы, ограничения, индексы (в т.ч. `pg_trgm`), роли сервисов и `GRANT` |
| [data.sql](data.sql) | Тестовые данные (≥10 строк в каждой таблице) |
| [queries.sql](queries.sql) | SQL-аналоги операций варианта 10 |
| [optimization.md](optimization.md) | Индексы, примеры `EXPLAIN`, обоснование; раздел про **гипотетическое** партиционирование по месяцам для «полной» модели с календарём |

## Конфигурация PostgreSQL

- [config/postgres/.env_example](config/postgres/.env_example) — параметры **суперпользователя** и имени БД для контейнера (скопируйте в `.env` при необходимости).
- Учётные записи приложения (отдельные логины/пароли и права) задаются в [schema.sql](schema.sql) и совпадают с `DATABASE_URL` в `backend/*_service/.env_example`.

### Роли и доступ

| Роль | Сервис | Доступ |
|------|--------|--------|
| `planner_auth` | `auth_service` | Учётные данные: `INSERT/SELECT/UPDATE/DELETE` на `app.users` |
| `planner_user` | `user_service` | Профиль: `SELECT` без `password_hash`, `INSERT` профиля, `UPDATE` имён |
| `planner_goal` | `goal_service` | `app.goals`, чтение `id` пользователей для FK |
| `planner_task` | `task_service` | `app.tasks`, чтение `app.goals`/`app.users` по FK |

Одна таблица `app.users` обслуживает и вход, и профиль: **регистрация** создаёт одну строку (хеш пароля + ФИО). Прокси больше не дублирует `POST /users` после регистрации — профиль уже в БД.

## Структура репозитория (дополнения к ЛР2)

```text
Software_engineering_lab_3/
├─ backend/
│  ├─ postgres_pool.py          # общий пул psycopg2 (копируется в образы auth/user/goal/task)
│  ├─ auth_service/
│  ├─ user_service/
│  ├─ goal_service/
│  ├─ task_service/
│  ├─ ...
│  └─ conftest.py               # общие хуки pytest + TRUNCATE/seed для интеграционных тестов
├─ config/
│  ├─ postgres/.env_example
│  └─ test.env_example          # URL для pytest на хосте (127.0.0.1)
├─ schema.sql, data.sql, queries.sql, optimization.md
├─ scripts/
│  ├─ init_db.ps1               # ручной накат при уже существующем томе (+ data)
│  ├─ init_db.sh
│  ├─ lint.ps1
│  └─ sync_wheelhouse.*
├─ docker-compose.yml
├─ wheelhouse_linux/
└─ README_LAB_2.md
```

## Запуск

Полный стек (PostgreSQL применит `schema.sql` и `data.sql` при **первом** создании тома, см. выше):

```bash
docker compose up --build
```

Только БД:

```bash
docker compose up -d postgres
```

**Повторный накат SQL** на уже существующий том — с хоста (нужен `psql` в `PATH`). Скрипты по умолчанию подключаются к **`127.0.0.1:15432`** (как проброс в [docker-compose.yml](docker-compose.yml)); для отдельного PostgreSQL на стандартном порту задайте `POSTGRES_PORT=5432`.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\init_db.ps1
```

С перезаписью данных из `data.sql`:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\init_db.ps1 -WithData
```

Linux/macOS:

```bash
chmod +x scripts/init_db.sh
WITH_DATA=1 ./scripts/init_db.sh
```

Прокси: `http://localhost:8000`, Swagger: `http://localhost:8000/docs`.

Порты сервисов совпадают с [README_LAB_2.md](README_LAB_2.md) (8001–8006 и 8000).

## Офлайн-сборка образов

Зависимости синхронизируются с `wheelhouse_requirements.txt` и `backend/*/requirements.txt`. После изменения версий:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\sync_wheelhouse.ps1
```

## Тесты

Интеграционные тесты `auth`, `user`, `goal`, `task` ходят в PostgreSQL под **разными** ролями. Переменные по умолчанию — в [config/test.env_example](config/test.env_example) (`pytest_configure` подхватывает файл через `setdefault`, чтобы не затирать значения из окружения контейнера).

**Рекомендуемый способ (Linux-образ, те же `manylinux`-колёса, что и в образах сервисов):** поднимите `postgres` (схема подтянется при первом томе), затем:

```bash
docker compose --profile test run --rm test_runner
```

Сервис `test_runner` задаёт `TEST_POSTGRES_HOST=postgres` и URL-ы с хостом `postgres` внутри сети Compose.

**Локально на хосте:** после `schema.sql` можно вызывать `pytest`. На некоторых установках Windows встречаются сбои `psycopg2`/`libpq` при подключении к локальному PostgreSQL; в этом случае используйте команду с Docker выше или WSL/Linux.

Прокси- и mock-тесты не требуют успешного TCP к БД для своей логики; общий `conftest` выполняет `TRUNCATE` только для тестов сервисов с данными в `app.*`.

## Линтеры

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\lint.ps1
```

Цель по `pylint`: **9.9+** (конфиг `.pylintrc`).

## Кратко по партиционированию

Реальное партиционирование в этой версии **не** включено. В [optimization.md](optimization.md) описано, как при появлении календаря и временных рядов можно было бы партиционировать, например, по месяцам (`RANGE` по `date_trunc('month', ...)`), с примером чернового DDL.
