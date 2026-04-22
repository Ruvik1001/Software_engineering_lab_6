# Оптимизация запросов (лабораторная работа №3)

Документ описывает типичные запросы системы «планирование задач» (вариант 10), индексы из `schema.sql` и пример анализа планов `EXPLAIN`. Сравнение «до/после» приведено для **поиска по маске** — наиболее чувствительного к полному сканированию сценария при росте таблицы `app.users`.

## Индексы и их назначение

| Объект | Назначение |
|--------|------------|
| `PRIMARY KEY` / `UNIQUE` на `app.users(login)` | Быстрый точный поиск по логину (регистрация, логин, `by-login`). |
| `idx_users_login_lower` на `lower(login)` | Равенство по нормализованному логину, если позже понадобится case-insensitive матч. |
| `idx_users_fullname_trgm` (GIN, `pg_trgm`) | Ускорение подстрочного поиска по конкатенации имени и фамилии (`ILIKE '%…%'` / похожие шаблоны). |
| `idx_goals_owner_id` | Выбор всех целей исполнителя (`WHERE owner_id = ?`). |
| `idx_tasks_goal_id`, `idx_tasks_owner_id`, `idx_tasks_goal_owner` | Фильтрация задач по цели и владельцу, составной индекс для запроса «задачи цели у данного пользователя». |

Внешние ключи сами по себе создают B-tree на ссылочных столбцах в PostgreSQL не автоматически как «отдельный индекс для JOIN» во всех версиях; в учебной схеме явные индексы на `owner_id` и `goal_id` добавлены для предсказуемого плана при `JOIN` и фильтрах.

## Пример: поиск пользователей по маске

### До оптимизации (условный «плохой» план)

Если бы **не** было подходящего индекса на поле поиска, оптимизатор при широком шаблоне мог бы выбрать `Seq Scan` по `app.users`:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, login, first_name, last_name
FROM app.users
WHERE lower(first_name || ' ' || last_name) LIKE '%ali%';
```

Ожидаемо: `Seq Scan on users` с фильтром по `rows Removed by Filter` при росте таблицы — рост стоимости \(O(N)\) по числу строк.

### После: индекс `pg_trgm` и оператор `ILIKE`

Создание выраженного GIN-индекса в `schema.sql`:

```sql
CREATE INDEX idx_users_fullname_trgm ON app.users
  USING gin ((first_name || ' ' || last_name) gin_trgm_ops);
```

Эквивалентный запрос в стиле API:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, login, first_name, last_name
FROM app.users
WHERE (first_name || ' ' || last_name) ILIKE '%ali%';
```

Ожидаемо при подходящем объёме данных: `Bitmap Index Scan` / использование GIN вместо полного скана; фактический план зависит от селективности и статистики (`ANALYZE`).

**Вывод:** индекс оправдан для частых подстрочных запросов по ФИО; для редких точных префиксов иногда достаточно btree по выражению или полнотекстового `tsvector`.

## Список целей и задач по владельцу

Запросы с `WHERE owner_id = $1` и `WHERE goal_id = $1 AND owner_id = $2` после добавления btree на `idx_goals_owner_id` и `idx_tasks_goal_owner` обычно переходят на **Index Scan** вместо последовательного чтения при больших таблицах.

Пример:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title, owner_id FROM app.goals WHERE owner_id = 1;

EXPLAIN (ANALYZE, BUFFERS)
SELECT id, goal_id, owner_id, title, status
FROM app.tasks
WHERE goal_id = 3 AND owner_id = 1;
```

## Партиционирование (не реализовано в учебной схеме)

В **полной** предметной модели календарь принадлежит пользователю, цели «висят» на календаре, задачи — на целях. При больших объёмах событий и задач логично:

- хранить «толстые» таблицы, привязанные ко времени (например, экземпляры задач на дату), **партиционированными по месяцам** ключа `calendar_month` или `start_at`;
- использовать **RANGE**-партиционирование по `timestamp` / сгенерированному столбцу `date_trunc('month', start_at)`;
- выносить старые месяцы на более дешёвое хранилище или архив.

**Пример идеи (псевдокод DDL, не выполняется в текущем репозитории):**

```sql
-- Пример: партиции по месяцу старта задачи в «большой» системе
CREATE TABLE task_instances (
  id           bigserial,
  calendar_id  bigint not null,
  start_at     timestamptz not null,
  payload      jsonb,
  primary key (id, start_at)
) PARTITION BY RANGE (date_trunc('month', start_at));

CREATE TABLE task_instances_2026_04 PARTITION OF task_instances
  FOR VALUES FROM ('2026-04-01') TO ('2026-05-01');
```

Для текущей лабораторной работы таблицы небольшие, партиционирование **не** внедрялось; описание выше — как было бы сделано при полной схеме с календарём и временной нагрузкой.
