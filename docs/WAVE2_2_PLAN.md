---
workflow_state:
  workflow: wave-coding
  version: "1.0.0"
  state: ARCHIVED
  gate_verdict: { verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, revision: "W2.2" }
  revise_count: 1
  updated_at: "2026-12-30T18:52:00+03:00"
---

# W2.2. Службы ядра (`cache`, `lock`, `events`, `hooks`, `cron`), загрузчик `local_*` и журнал пакетов

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium High`, 0 CRITICAL/HIGH/MEDIUM). Базовая ревизия: `9909e88` (после архивации W2.1).
- **Scope** — подволна W2.2 на **Blood `0.0.28`**:
  - **Службы ядра (`src/core/`):**
    - `Cache`: версионированный кэш с явной инвалидацией и защитой от воскрешения устаревшим read/fill после отмены или обновления записи;
    - `LockManager`: блокировки с TTL по виртуальным часам, монотонным `fencing_token`, продлением (`renew`), освобождением (`release`) и проверкой владения (`verify_token`);
    - `EventBus`: шина событий с составным ключом `(kind, name, source)` для `event-class` (исключение коллизий одноимённых классов), дедупликацией по `event_id`, детерминированным порядком обработчиков;
    - `HookDispatcher`: диспетчер хуков с приоритетами (убывающий приоритет, стабильный порядок при равных приоритетах), остановкой распространения (`stop_propagation`) и повторным запуском;
    - `TaskQueue`: очередь фоновых задач (`adhoc`/`scheduled` контракт) с идемпотентностью по `dedup_key`, `max_retries`, переходом в терминальный статус `Failed` при исчерпании повторов и защитой от дублирования побочных эффектов;
    - `SessionContract`: контракт сессий (создание, проверка валидности/TTL, отзыв; интерфейс до полной реализации `auth` в W4);
    - `LogstoreContract`: контракт журнала аудита (запись структурированных событий без побочных мутаций, чтение по фильтру; интерфейс до `logstore` subplugins в W17);
    - `PluginRegistry`: загрузчик расширений с тестовой фикстурой пустого типа **`local_*`** (`local_blood_probe`): обнаружение, регистрация, включение, отключение с сохранением данных плагина;
    - `BatchJournal` (R15): долговечный журнал пакетов миграции (внешний JSONL/файл вне таблиц Moodle, без изменения схемы Moodle, с переоткрытием после сбоя процесса) со строгим автоматом `Planned → Running → Verified → Published | Blocked`, запретом невалидных переходов и запретом отката с потерей опубликованных записей.
  - **Follow-up W2.1 (`src/storage/schema.blood`):**
    - проверка `DEFAULT` (9 колонок) и `PRAGMA foreign_key_list` (4 FK) в `verify_profile` для SQLite + негативные тесты.
  - **Нативный DST W2.2 (`src/dst/core_sim.blood`, `tests/dst/core_sim_tests.blood`):**
    - реальные вызовы `lms.core.*` (без перереализации SUT!);
    - инъекции сбоев: потеря замка (`fencing_token` mismatch), повтор задачи и события, перестановка доставок, устаревший кэш-fill после инвалидации, сбой `BatchJournal` на границе `Running → Verified`, отключение `local_blood_probe` с сохранением данных, коллизия `event-class` с одинаковым `name` и разными `source`, `HookDispatcher` с приоритетами и `stop_propagation`;
    - канонический JSONL `w2.2-jsonl-1` через `std.json.Writer`, 100 уникальных дайджестов на `seed 1..100` × 2 прогона.
- **Out of scope (явный перенос в W2.3 и последующие волны; допуск продакшен-записи в `docs/migration/coverage.tsv` остаётся `blocked` до закрытия W2.3/W18):**
  - **W2.3 (замыкание инвентаризации и миграционного контура W2):** сверка статических реестров с установленным Moodle включая отключённые расширения (`R10`), граф вторичных действий (`29 db/events.php`, `23 db/hooks.php`, `16 db/messages.php`, `24 db/caches.php`), ревизия ~81 `db/upgrade.php` без статических savepoints, проверка обновлённой копии БД (`R8`), репетиция изолированного восстановления БД и файлов (`R15`), обновление `docs/MIGRATION.md` / `docs/migration/coverage.tsv` (`R14`), `LENGTH/DECIMALS/DEFAULT/SEQUENCE` в live-проверке `scripts/check-xmldb`, проверка `column_default`/`pg_constraint` FK в `verify_postgres_table` и прямой прогон `src/storage/` против живого PG17.
  - **W3:** UI приложения и UI DST.
  - **W4 / W5 / W17:** полноценные `auth` (W4), `files` (W5), `logstore` subplugins (W17).
- **Model matrix** — по [AGENTS.md](../AGENTS.md) (`repo`): координатор/планирование — текущая сессия; реализация — `Gemini Neon (High)`; DA/LV — `Gemini Helium (High)`.
- **Risks (статусы на выходе W2.2):**
  - `R12` — **Закрыт для W1/W2.1/W2.2** (остаётся открыт для W3 UI/scroll).
  - `R15` — **Частично закрыт** (долговечный `BatchJournal` + DST в W2.2; репетиция восстановления БД и файлов остаётся на W2.3/W18).
  - `R10`, `R11`, `R13`, `R14` — остаются **Открыты** (продвижение по плану в W2.3–W18).

## Фаза 0 (заморозка контрактов `lms.core.*` до параллельного старта треков)

Координатор (или старт трека W2.2-A до запуска W2.2-B) фиксирует публичные типы и сигнатуры в `src/core/types.blood` (namespace `lms.core`):
- `CoreError` (`LockLost`, `LockExpired`, `InvalidTransition`, `PublishedRollbackForbidden`, `DuplicatePlugin`, `UnknownPlugin`, `SessionInvalid`, `IoFailed`, `MaxRetriesExceeded`).
- `Cache` (`new`, `version`, `get`, `set_if_version`, `invalidate`, `invalidate_all`).
- `LockManager` (`new`, `acquire(key, owner, now, ttl) -> Option<LockLease>`, `renew`, `release`, `verify_token(key, token, now) -> bool`).
- `EventKey { kind: str, name: str, source: str }`, `EventBus` (`new`, `register(key, handler_id)`, `dispatch(event_id, key, payload) -> DispatchResult`).
- `HookDispatcher` (`new`, `register(hook_name, priority, handler_id, stop_on_match)`, `run(hook_name) -> Vec<str>`).
- `TaskQueue` (`new`, `enqueue(dedup_key, payload, max_retries)`, `claim(now)`, `complete(task_id)`, `fail_or_retry(task_id) -> TaskState`).
- `SessionContract` (`new`, `create(userid, now, ttl) -> Session`, `is_valid(session_id, now) -> bool`, `revoke(session_id)`).
- `LogstoreContract` (`new`, `append(actor, action, target, vtime)`, `count() -> u64`).
- `PluginRegistry` (`new`, `register(component, plugin_type)`, `enable`, `disable`, `is_enabled`, `put_data`, `get_data`) + `local_blood_probe` фикстура.
- `BatchJournal` (`open(path)` / `in_memory()`, `plan(batch_id)`, `start(batch_id)`, `verify(batch_id)`, `publish(batch_id)`, `block(batch_id, reason)`, `rollback(batch_id)` — fail-closed при попытке отката `Published`, `reload(path)` — восстановление состояния с диска).

Граница хранения: runtime-службы (`Cache`, `LockManager`, `EventBus`, `HookDispatcher`, `TaskQueue`, `SessionContract`, `LogstoreContract`, `PluginRegistry`) работают в памяти (без создания посторонних таблиц в БД Moodle); `BatchJournal` поддерживает файловую долговечность (внешний файл вне БД Moodle, по `docs/MIGRATION.md:28`) с переоткрытием.

## Контракт доступа к данным (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (Build 20261215, `e1db652ad257c0343e3fbb2c16c70629f91a551c`, `public/version.php` `2026100502.02`).
- **СУБД:** `pgsql` (PostgreSQL 17) и `sqlite` (`sql.sqlite.Memory` / `sql.sqlite.Open`) через `sql.Db` без авто-переключения профиля.
- **Точные `DEFAULT` и `FOREIGN KEY` для усиления `verify_profile` (SQLite, W2.2-C):**
  - 9 ожидаемых `DEFAULT` (с нормализацией строкового `dflt_value` SQLite: `'0'`/`0` → `"0"`, `''''`/`''` → `""`):
    `config.name=''`, `user.deleted=0`, `enrol.status=0`, `user_enrolments.status=0`, `user_enrolments.timestart=0`, `user_enrolments.timeend=2147483647`, `user_enrolments.modifierid=0`, `user_enrolments.timecreated=0`, `user_enrolments.timemodified=0`.
  - 4 ожидаемых `FOREIGN KEY` (через `PRAGMA foreign_key_list`):
    `enrol.courseid -> course(id)`, `user_enrolments.enrolid -> enrol(id)`, `user_enrolments.userid -> user(id)`, `user_enrolments.modifierid -> user(id)`.
  - Паритет PostgreSQL (`column_default`, `pg_constraint` FK) явно перенесён в W2.3 вместе с прямым прогоном `src/storage/` против живого PG17.

## Спецификация DST W2.2 (`w2.2-jsonl-1`)

- Обязательные поля по [DST_PROTOCOL.md](DST_PROTOCOL.md):
  - `header`: `actor_budget`, `blood_version: "0.0.28"`, `fixture_hash`, `format_version: "w2.2-jsonl-1"`, `moodle_version: "2026100502.02"`, `profile: "core"`, `record: "header"`, `revision`, `scenario`, `seed`, `step_budget`.
  - `step`: `action`, `actor`, `delivery_order`, `fault`, `input`, `invariants`, `observed`, `record: "step"`, `state`, `step`, `vtime`.
  - `summary`: `expected`, `faults_hit` (обязательно непустой список достигнутых маркеров: `lock_lost`, `stale_cache_fill`, `task_retry`, `event_duplicate`, `delivery_reorder`, `journal_crash_before_verify`, `published_rollback_blocked`, `plugin_disabled_data_kept`), `first_divergence`, `observed`, `record: "summary"`, `replay_cmd: "DST_MODE=w2.2 DST_SEED=<seed> ./scripts/dst"`, `seed`, `state_digest`, `status`, `steps`, `vtime`.
  - Все ключи строго отсортированы (`std.json.Writer`), без wall-clock и адресов памяти (`0x...`).
  - 100-seed sweep (`seed 1..100` × 2 прогона) обязан дать 100 побайтно идентичных пар и **не менее 90 уникальных дайджестов** (защита от константной/вырожденной трассы).
  - Слепая перезапись эталонных baseline (`w1-replay.tsv`, `w2.1-replay.tsv`, `w2.2-replay.tsv`) запрещена.

## Tracks & Exclusive File Locks

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `main.blood`, `scripts/check`, `scripts/sweep`, `docs/WAVE2_2_PLAN.md`, `docs/evidence/w2.2-replay.tsv`, `DEVLOG.md`, `RISK_REGISTER.md` | Интеграция `DST_MODE=w2.2` / `w2.2-sweep` в `main.blood`, подключение сверки `w2.1-replay.tsv` и `w2.2-replay.tsv` в `scripts/check` / `scripts/sweep`, фиксация `docs/evidence/w2.2-replay.tsv` после `DA_GATE`, полная регрессия, коммиты. |
| W2.2-A | `src/core/**`, `tests/core/**` | Реализовать службы ядра (`Cache`, `LockManager`, `EventBus`, `HookDispatcher`, `TaskQueue`, `SessionContract`, `LogstoreContract`, `PluginRegistry` + `local_blood_probe`, `BatchJournal` с файловой долговечностью) и полный набор unit/контрактных тестов (RED → GREEN). Выполняется первым (или с заморозкой `src/core/types.blood` до старта W2.2-B). |
| W2.2-B | `src/dst/core_sim.blood`, `tests/dst/core_sim_tests.blood` | Реализовать нативный DST W2.2 поверх реального `lms.core.*` (все fault-маркеры, `local_blood_probe`, `hooks`, коллизия `event-class` `(kind, name, source)`), канонический JSONL `w2.2-jsonl-1` через `std.json.Writer`, RED → GREEN с сохранением реального токена `bt1_...` и прогоном `blood test --replay <TOKEN>`, и 100-seed sweep в `$TMPDIR`. Не трогать `simulation.blood` и `storage_sim.blood`. |
| W2.2-C | `src/storage/schema.blood`, `tests/storage/storage_tests.blood` | Усилить `verify_profile` (SQLite): 9 `DEFAULT` (с нормализацией `dflt_value`) + 4 `FOREIGN KEY` (`PRAGMA foreign_key_list`) + негативные тесты (`timeend DEFAULT 0`, отсутствующий `DEFAULT`, отсутствующий FK, FK на неверную таблицу/колонку; RED → GREEN). |

Исполнители используют изолированные временные каталоги (`mktemp -d` под `$TMPDIR`) и не коммитят.

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint`, `blood test --engine native` с `executed>0 passed==executed failed=0 skipped=0 refused=0`, `blood build -o build/dst`), сверка регрессии W1 (`w1-replay.tsv`), W2.1 (`w2.1-replay.tsv`) и W2.2 (`w2.2-replay.tsv`), проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Контрактные тесты W2.2 (`tests/core/**` и `tests/storage/**`):** RED → GREEN для всех 9 компонентов `lms.core.*` (включая `Cache` anti-resurrection, `TaskQueue` max retries → `Failed`, коллизию `event-class` `(kind, name, source)`, `HookDispatcher` priority + `stop_propagation`, `local_blood_probe` disable с сохранением данных, файловый reopen `BatchJournal` и запрет отката `Published`) и усиленного `verify_profile` SQLite (`DEFAULT` + `foreign_key_list`).
3. **Нативный DST W2.2 (`tests/dst/core_sim_tests.blood`):** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением JSONL и ≥90 уникальными дайджестами, достижение всех 8 fault-маркеров, реальные вызовы `lms.core.*`, явный `RED → GREEN` и воспроизведение реального `bt1_...` через `blood test --replay <TOKEN>`.
4. **Независимый `DA_GATE` (`Gemini Helium High`):** проверка реализации, тестов, `git diff`, локальных ссылок, DST и `RED → GREEN`; все замечания (**включая `LOW`**, Rule 2) исправляются до чистого `PASS` либо фиксируются как обоснованный follow-up в `RISK_REGISTER.md` и `DEVLOG.md`.
