# Каталог событий (ЛР‑6, вариант 10)

## `user.registered`

- **Producer**: `proxy_service`
- **Consumers**: `notification_service`
- **Routing key**: `user.registered`
- **Delivery**: at‑least‑once
- **Payload**:
  - `user_id`: int | null
  - `user_email`: str
  - `user`: объект ответа регистрации (как вернул `auth_service`)

## `user.logged_in`

- **Producer**: `proxy_service`
- **Consumers**: `notification_service`
- **Routing key**: `user.logged_in`
- **Delivery**: at‑least‑once
- **Payload**:
  - `user_id`: int
  - `user_email`: str

## `goal.created`

- **Producer**: `proxy_service`
- **Consumers**: `notification_service`
- **Routing key**: `goal.created`
- **Delivery**: at‑least‑once
- **Payload**:
  - `user_id`: int
  - `user_email`: str
  - `goal`: объект цели (как вернул `goal_service`)

## `task.created`

- **Producer**: `proxy_service`
- **Consumers**: `notification_service`
- **Routing key**: `task.created`
- **Delivery**: at‑least‑once
- **Payload**:
  - `user_id`: int
  - `user_email`: str
  - `task`: объект задачи (как вернул `task_service`)

## `task.status_changed`

- **Producer**: `proxy_service`
- **Consumers**: `notification_service`
- **Routing key**: `task.status_changed`
- **Delivery**: at‑least‑once
- **Payload**:
  - `user_id`: int
  - `user_email`: str
  - `task`: объект задачи после изменения статуса (как вернул `task_service`)

## Примечание про “update/delete” событий

В текущем REST API (ЛР‑2..5) отсутствуют эндпоинты для `goal/task update/delete`, поэтому эти события не генерируются. Их можно добавить позже без изменения схемы брокера: достаточно договориться о `goal.updated/goal.deleted/task.updated/task.deleted`.

