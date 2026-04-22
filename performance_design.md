## ЛР‑5: оптимизация через кеширование и rate limiting (вариант 10)

### Контекст
Система — набор микросервисов FastAPI с единой точкой входа `proxy_service`.
Домен (вариант 10): **исполнители (users)**, **цели (goals)**, **задачи (tasks)**.
Хранилище в данной версии — MongoDB.

### 1) Анализ производительности (hot paths / медленные места)
- **Hot paths**:
  - `GET /api/v1/goals` — список целей пользователя (частое чтение для UI).
  - `GET /api/v1/tasks/by-goal/{goal_id}` — задачи по выбранной цели (частое чтение).
  - `GET /api/v1/users/by-login/{login}` и `GET /api/v1/users/search?mask=...` — потенциально частые при большом числе пользователей.
  - Валидация JWT: каждый защищённый запрос вызывает `auth_service /auth/validate`.
- **Потенциально медленные операции**:
  - сетевые вызовы из `proxy_service` в downstream-сервисы (latency + overhead),
  - обращения к MongoDB (особенно для списков и поиска).

### 2) Стратегия кеширования
Выбрана стратегия **Cache‑Aside (Lazy Loading)**: сначала читаем из кеша, при промахе — запрашиваем у downstream и записываем в кеш с TTL.

#### Что кешируется и параметры
- **Цели**: `GET /api/v1/goals`
  - **key**: `goals:user:{user_id}`
  - **TTL**: 30 секунд
  - **инвалидация**:
    - реализовано: при `POST /api/v1/goals`, а также при `POST /api/v1/tasks` (изменяется состояние целей в UI).
    - в полной модели также должна быть при удалении/изменении цели и/или задач (в текущем API часть операций отсутствует — зафиксировано в README).
- **Задачи по цели**: `GET /api/v1/tasks/by-goal/{goal_id}`
  - **key**: `tasks:user:{user_id}:goal:{goal_id}`
  - **TTL**: 10 секунд
  - **инвалидация**: при `POST /api/v1/tasks` и `PATCH /api/v1/tasks/{task_id}/status`.
- **Пользователь по логину**: `GET /api/v1/users/by-login/{login}`
  - **key**: `users:by_login:{login}`
  - **TTL**: 60 секунд (данные слабо изменяемые)
- **Поиск пользователей по маске**: `GET /api/v1/users/search?mask=...`
  - **key**: `users:search_mask:{mask_lower}`
  - **TTL**: 10 секунд

#### Кеширование проверок access token
Для ускорения `require_user(token)` реализовано кеширование соответствия:
- **key**: `access_token:user_id:{sha256(token)}`
- **TTL**: 60 секунд
- **поведение**:
  - при `POST /api/v1/auth/login` access token валидируется один раз и кладётся в кеш на 60с,
  - при последующих проверках access token `proxy_service` сначала читает кеш; на hit TTL продлевается асинхронно.
  - refresh token **не** кешируется.

### 3) Реализация кеширования (где и как)
Кеш реализован на уровне `proxy_service` с Redis:
- Redis контейнер добавлен в `docker-compose.yml`.
- Кеширование внедрено в роуты `proxy_service`:
  - `backend/proxy_service/api/v1/goals.py`
  - `backend/proxy_service/api/v1/tasks.py`
  - `backend/proxy_service/api/v1/users.py`
- Инвалидация делается после write‑операций.

### 4) Rate limiting
Ограничение реализовано для:
- `POST /api/v1/auth/login` (анти‑bruteforce)

Алгоритм: **Fixed Window Counter** в Redis.

Ключ:
- `rl:auth_login:ip:{ip}:login:{login}:{window_start}`

Лимит:
- **10 запросов в минуту** на сочетание **IP + login**.

Ответ при превышении:
- HTTP **429 Too Many Requests**
- Заголовки:
  - `X-RateLimit-Limit`
  - `X-RateLimit-Remaining`
  - `X-RateLimit-Reset` (unix timestamp)

### 5) Как это улучшает производительность
- **Кеширование** снижает число сетевых hop’ов и запросов к БД на популярных чтениях.
- **Кеширование `auth/validate`** уменьшает число обращений к `auth_service` при частых запросах к API.
- **Rate limiting** защищает `auth/login` от перегрузки и снижает риск деградации под brute force / DoS.

### 6) Метрики и как измерять эффективность
- **Latency** (p50/p95) на `GET /goals`, `GET /tasks/by-goal` до/после кеша.
- **Cache hit rate**: доля попаданий (можно считать по логам или метрикам Redis `keyspace_hits/keyspace_misses`).
- **Нагрузка на `auth_service`**: число запросов на `/auth/validate` (должно снижаться).
- **Rate limiting**: количество ответов 429 на `/auth/login`.

#### Результаты измерений (локально, Docker Compose)
Методика:
- развернут полный стек `docker compose up -d --build`;
- отдельным скриптом выполнены замеры p50/p95 для **cache miss** и **cache hit**:
  - miss: перед каждым запросом удалялся ключ кеша в Redis;
  - hit: ключ предварительно прогревался, далее выполнялись повторные чтения.

Результаты (p50):
- `GET /api/v1/goals`
  - **MISS**: 19.8 ms
  - **HIT**: 3.6 ms
  - **улучшение**: 16.2 ms (81.7%)
- `GET /api/v1/tasks/by-goal/{goal_id}`
  - **MISS**: 19.4 ms
  - **HIT**: 3.7 ms
  - **улучшение**: 15.6 ms (80.8%)

Примечание по отказоустойчивости:
- при недоступности Redis кеширование и rate limiting **не блокируют** пользовательский трафик (функциональность API сохраняется, оптимизации деградируют до “как без кеша”).

