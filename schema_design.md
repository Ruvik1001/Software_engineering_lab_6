## LAB_4 (MongoDB), вариант 10 — проектирование документной модели

Предметная область: **планирование задач** (аналог LeaderTask). Сущности по варианту:
- **исполнитель** — в учебном проекте это тот же **пользователь** (у нас уже есть User/AuthUser и заголовок `X-User-Id`).
- **цель**
- **задача**

В ЛР‑3 данные хранились в PostgreSQL. В ЛР‑4 мы **заменяем хранилище на MongoDB**, сохраняя контракт API (id — целые числа) и слои чистой архитектуры (use-case и API не знают о драйвере БД).

### Коллекции

#### `users`
Документ пользователя (исполнителя):

```js
{
  id: 1,                       // int (публичный id API)
  login: "user1@example.com",  // уникально
  password_hash: "...",        // bcrypt (используется auth_service)
  first_name: "Alice",
  last_name: "One",
  created_at: ISODate(...),
  profile: { timezone: "...", preferences: { ... } } // embedded объект
}
```

- **Почему отдельная коллекция**: пользователей ищем по `login`, по маске ФИО; по ним же авторизуемся.
- **Индексы**: `login` (unique), `id` (unique).

#### `goals`
Цели пользователя:

```js
{
  id: 10,
  owner_id: 1,                 // reference на users.id
  title: "Goal 10: ...",
  tags: ["study", "work"],      // array (пример разных типов)
  created_at: ISODate(...),
  stats: { priority: 3, progress: 20 } // embedded (агрегируемые/служебные поля)
}
```

- **Связь user → goals**: **references** через `owner_id`.
  - **Обоснование**: количество целей может расти, нужен список целей пользователя, обновления/поиск по владельцу, и нам важно не раздувать документ пользователя.
- **Индексы**: `id` (unique), составной `(owner_id, id)` для быстрых списков.

#### `tasks`
Задачи на пути к цели:

```js
{
  id: 42,
  goal_id: 10,                 // reference на goals.id
  owner_id: 1,                 // reference на users.id (исполнитель/владелец)
  title: "Task 42: ...",
  status: "new" | "in_progress" | "done",
  created_at: ISODate(...),
  due_at: ISODate(...) | null,
  tags: ["mongo", "fastapi"],
  meta: { estimate_hours: 3, checklist: [ { title: "...", done: false } ] }
}
```

- **Связь goal → tasks**: **references** через `goal_id`.
  - **Обоснование**: задач может быть много; их нужно фильтровать/листать и менять статус без перезаписи большой embedded‑структуры цели.
- **Индексы**: `id` (unique), составной `(goal_id, owner_id, id)` для выборок задач цели конкретного пользователя.

#### `counters`
Техническая коллекция для последовательных int id:

```js
{ _id: "users", seq: 10 }
{ _id: "goals", seq: 10 }
{ _id: "tasks", seq: 10 }
```

### Embedded vs References — краткое резюме
- **Embedded**: небольшие “служебные” структуры, которые читаются вместе с документом и редко требуют независимых запросов (`users.profile`, `goals.stats`, `tasks.meta`).
- **References**: связи “один‑ко‑многим”, потенциально большие списки и независимые операции (`owner_id`, `goal_id`).

### Валидация схем
Минимум одна коллекция валидируется через `$jsonSchema`. В проекте валидируется `tasks`:
- **required**: `id`, `goal_id`, `owner_id`, `title`, `status`, `created_at`
- **ограничения**: `title` (min/max), `status` (enum), типы полей, массив `tags` (ограничение длины элементов/количества)

