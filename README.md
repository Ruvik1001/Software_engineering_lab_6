## Software engineering labs — variant 10 (task planning)

Проект — микросервисная REST API система (FastAPI) по варианту 10: **планирование задач**.
Единая точка входа — `proxy_service`.

### Сервисы

- **`proxy_service`**: единый вход, проксирование, кеширование, rate limiting, **producer событий (ЛР‑6)**
- **`auth_service`**: регистрация, логин, JWT (access/refresh), валидация токена
- **`user_service`**: исполнители (пользователи)
- **`goal_service`**: цели
- **`task_service`**: задачи
- **`notification_service`**: mock‑сервис, **consumer событий (ЛР‑6)**
- **`calendar_service`**: mock‑сервис

### Запуск

Поднять весь стек:

```bash
docker compose up --build
```

Точка входа: `http://127.0.0.1:8000`  
Swagger UI: `http://127.0.0.1:8000/docs`

### ЛР‑6: Event‑Driven (RabbitMQ)

В `docker-compose.yml` добавлен RabbitMQ:
- AMQP: `127.0.0.1:5672`
- UI (management): `http://127.0.0.1:15672` (логин/пароль по умолчанию `guest/guest`)

#### Какие события публикуются

Producer — `proxy_service`. События публикуются **асинхронно** и **best‑effort** (если RabbitMQ недоступен — HTTP продолжает работать).

Публикуются:
- `user.registered` (после `POST /api/v1/auth/register`)
- `user.logged_in` (после `POST /api/v1/auth/login`)
- `goal.created` (после `POST /api/v1/goals`)
- `task.created` (после `POST /api/v1/tasks`)
- `task.status_changed` (после `PATCH /api/v1/tasks/{task_id}/status`)

Формат — JSON envelope, описание и каталог:
- `event_driven_design.md`
- `event_catalog.md`

#### Consumer (notification_service)

`notification_service` запускает воркер, который читает очередь и имитирует обработку 5 секунд, затем пишет в stdout:

`отправлено уведомление пользователю user_id: xxx, user_email: xxx, payload:...`

### Тесты

Рекомендуемый запуск в Docker (профиль `test`):

```bash
docker compose --profile test run --rm test_runner
```

