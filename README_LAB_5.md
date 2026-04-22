## Software engineering labs — variant 10 (task planning)

Проект — микросервисная REST API система (FastAPI) по варианту 10: **планирование задач**.
Единая точка входа — `proxy_service`.

### Сервисы
- **`proxy_service`**: единый вход, проксирование, кеширование, rate limiting
- **`auth_service`**: регистрация, логин, JWT (access/refresh), валидация токена
- **`user_service`**: исполнители (пользователи)
- **`goal_service`**: цели
- **`task_service`**: задачи
- **`notification_service`** и **`calendar_service`**: mock‑сервисы

### Запуск

Поднять весь стек:

```bash
docker compose up --build
```

Точка входа: `http://127.0.0.1:8000`  
Swagger UI: `http://127.0.0.1:8000/docs`

### ЛР‑5: кеширование и rate limiting

Оптимизации реализованы в `proxy_service` с использованием Redis.

#### Кеширование (Lazy / Cache‑Aside)
- **Цели**: `GET /api/v1/goals`
  - **TTL**: 30s
  - **key**: `goals:user:{user_id}`
  - **инвалидация**: при `POST /api/v1/goals`, а также при `POST /api/v1/tasks` (т.к. UI целей меняется)
- **Задачи**: `GET /api/v1/tasks/by-goal/{goal_id}`
  - **TTL**: 10s
  - **key**: `tasks:user:{user_id}:goal:{goal_id}`
  - **инвалидация**: при `POST /api/v1/tasks` и `PATCH /api/v1/tasks/{task_id}/status`
- **Поиск пользователя по логину**: `GET /api/v1/users/by-login/{login}`
  - **TTL**: 60s
  - **key**: `users:by_login:{login}`
- **Поиск пользователей по маске**: `GET /api/v1/users/search?mask=...`
  - **TTL**: 10s
  - **key**: `users:search_mask:{mask_lower}`

Для полноты (в текущем API эндпоинты отсутствуют):
- инвалидация кеша целей при удалении/изменении цели,
- инвалидация кеша задач при удалении задачи или удалении цели.

#### Кеширование access token (60s)
`proxy_service` кеширует соответствие `access_token -> user_id` на 60 секунд:
- кладёт в кеш при `POST /api/v1/auth/login` (через `auth/validate`),
- при последующих `auth/validate` на защищённых эндпоинтах сначала читает кеш и асинхронно продлевает TTL.
Refresh token не кешируется.

#### Rate limiting
Ограничение включено для `POST /api/v1/auth/login`:
- ключ: **IP + login**
- лимит: **10 запросов / мин**
- при превышении: **429 Too Many Requests**
- заголовки: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`

Подробное обоснование и метрики: `performance_design.md`.

### Обновление `openapi.yaml` (в корне репозитория)
После изменений API можно пересобрать файл `openapi.yaml` из приложения `proxy_service`.

### Тесты

Рекомендуемый запуск в Docker (профиль `test`):

```bash
docker compose --profile test run --rm test_runner
```

