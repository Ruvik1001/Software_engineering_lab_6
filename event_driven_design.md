# ЛР‑6: Event‑Driven архитектура (вариант 10 — планирование задач)

## Контекст

В проекте уже реализована микросервисная система (FastAPI) по варианту 10:
- `proxy_service` — единая точка входа (авторизация, кеширование, rate limiting)
- `auth_service` — регистрация/логин, JWT (access/refresh), `auth/validate`
- `user_service` — пользователи (исполнители)
- `goal_service` — цели
- `task_service` — задачи
- `notification_service` — mock‑сервис (в этой ЛР становится **consumer** событий)
- `calendar_service` — mock‑сервис (в этой ЛР не используется)

Цель ЛР‑6 — добавить **Event‑Driven** взаимодействие через брокер сообщений и показать работу producer/consumer.

## Выбор брокера

Выбран **RabbitMQ** (Docker), т.к. он проще Kafka для учебной реализации и хорошо подходит под паттерн publish/subscribe.

## Producer / Consumer

### Producer

Producer — **`proxy_service`**.

Прокси публикует события **best‑effort** и **асинхронно** (не блокирует обработку HTTP‑запроса). Если RabbitMQ недоступен, запросы продолжают работать как раньше.

Почему producer — прокси:
- прокси видит внешний HTTP‑контекст (какая команда была выполнена)
- прокси знает `user_id` и `user_email` (email включён в JWT claim `login` и доступен через `auth/validate`)
- доменные сервисы (`goal_service`/`task_service`) не должны ходить за данными пользователя в другие сервисы (чтобы не связывать их через синхронные вызовы)

### Consumer

Consumer — **`notification_service`**.

Внутри сервиса запускается воркер, который:
- подписывается на очередь RabbitMQ
- для каждого сообщения имитирует обработку **5 секунд**
- пишет в консоль строку:

`отправлено уведомление пользователю user_id: xxx, user_email: xxx, payload:...`

## Exchanges / Queues / Routing

Используется схема topic‑routing:
- **Exchange**: `planner.events` (тип `topic`, durable)
- **Queue**: `notification.events` (durable)
- Binding: routing key `#` (получаем все события)

Routing keys совпадают с `event_type`:
- `user.registered`
- `user.logged_in`
- `goal.created`
- `task.created`
- `task.status_changed`

## Формат сообщения (JSON envelope)

Сообщение — JSON со следующими полями:
- `event_id`: UUID
- `event_type`: строка (см. каталог событий)
- `occurred_at`: ISO‑8601 UTC
- `producer`: `"proxy_service"`
- `actor`: контекст инициатора (например, `user_id`, `user_email`)
- `payload`: данные, необходимые для уведомления (включая `user_id`, `user_email`)

## Гарантии доставки

Выбрана семантика **at‑least‑once**:
- сообщения публикуются как persistent (delivery_mode=2)
- очередь и exchange — durable
- consumer использует manual ack (ack после “обработки”)

Возможные дубликаты при падениях consumer допускаются (для учебной цели), т.к. это mock‑обработчик.

## CQRS (применимость)

Полноценный CQRS в текущей версии не внедряется (нет отдельной read‑БД), но идея разделения соблюдается концептуально:
- write‑операции выполняются через команды REST (создание/изменение)
- события синхронизируют внешние read‑модели/подписчиков (в нашем случае — mock уведомления)

