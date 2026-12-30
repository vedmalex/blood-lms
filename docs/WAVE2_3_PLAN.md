---
workflow_state:
  workflow: wave-coding
  version: "1.0.0"
  state: ARCHIVED
  gate_verdict: { verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, revision: "W2.3" }
  revise_count: 1
  updated_at: "2026-12-30T19:18:00+03:00"
---

# W2.3. Замыкание W2: PG-паритет `verify_profile`, live `check-xmldb`, аудит реестров и репетиция восстановления

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium High`, 0 CRITICAL/HIGH/MEDIUM). Базовая ревизия: `9ae1f0f` (после архивации W2.2).
- **Scope** — замыкающая подволна W2 перед стартом W3 (UI) на **Blood `0.0.28`**:
  - **PG-паритет `verify_profile` (`src/storage/schema.blood`, `tests/storage/storage_tests.blood`):**
    - добавить проверку `column_default` (все 9 `DEFAULT` с нормализацией PG-литералов `'0'::bigint`, `2147483647`, `''::character varying` и т.п.) и валидных нечастичных индексов по ведущей колонке (`pg_index`: `a.attnum = ix.indkey[0]`, `n.nspname = current_schema()`, `ix.indisvalid = true`, `ix.indnkeyatts >= 1`, `ix.indpred IS NULL`) для всех 4 логических FK-колонок Moodle (поскольку в штатном Moodle `public $foreign_keys = false;`, `sql_generator.php:89`, и Moodle создаёт индексы, а не физические `pg_constraint contype='f'`);
    - добавить негативные тесты в `MockMoodlePgDb` (неверный `DEFAULT`, отсутствующий FK, FK на неверную таблицу/колонку, `convalidated = false`, составной FK) — RED → GREEN.
  - **Усиление `scripts/check-xmldb` + `tests/scripts/test_check_xmldb.py`:**
    - добавить в `--verify-live-catalog` сверку `LENGTH`, `DECIMALS`, `DEFAULT` (с учётом того, что `NOTNULL char` в Moodle DDL получает `DEFAULT ''` даже при опущенном атрибуте `DEFAULT` в XMLDB, как у `config.name`) и `SEQUENCE` (для `id`: `default`/`identity`/`sequences` в PG, `sqlite_master.sql` `PRIMARY KEY` / `AUTOINCREMENT` в SQLite);
    - создать воспроизводимый набор Python-тестов `tests/scripts/test_check_xmldb.py` (позитивные/негативные кейсы на `DEFAULT`, `SEQUENCE`, `LENGTH`, `DECIMALS` для PG и SQLite снимков).
  - **Усиление `scripts/check` и `src/dst/core_sim.blood` (follow-up W2.2 LOW):**
    - в `scripts/check:12` жёсткий `awk` проверяет финальную строку `^ok listed=.* executed=([1-9][0-9]*) passed=([1-9][0-9]*) failed=0 skipped=0 refused=0$` с `passed == executed` и завершается с `exit 1`, если строка не найдена;
    - в `src/dst/core_sim.blood` проверять `disk_j.state(bid) == .Some(BatchState.Blocked)` для `blocked_batches` после `BatchJournal.reload`, с доказательством RED → GREEN (негативный тест порчи/удаления `Blocked` в `MemFs` роняет `journal_durable_and_monotonic`) при сохранении побайтового совпадения `docs/evidence/w2.2-replay.tsv`.
  - **Скрипт-аудитор инвентаря (`scripts/audit-moodle-w2`):**
    - **Офлайн-режим (по умолчанию):** валидация TSV (`moodle-inventory.tsv` 3253 + `core-waves.tsv` 126 == `checkpoints.tsv` 3379, уникальность ключей, суммы `coverage.tsv`, 49 файлов в `savepoints.tsv` для `5.3.2+`). Без `--moodle-archive` явно печатает `ARCHIVE_AUDIT: UNVERIFIED (pass --moodle-archive <path>)` и **не** объявляет архивную ревизию пройденной.
    - **Режим `--moodle-archive <path>`:** построение графа вторичных действий по `db/{events,hooks,messages,caches}.php` и ревизия ~81 `db/upgrade.php` без статических savepoints.
  - **Репетиция изолированного восстановления (`scripts/rehearsal-restore`):**
    - непустая SQLite БД с реальными строками `user_enrolments` и внешним JSONL-файлом → бэкап → мутация/порча БД → восстановление из бэкапа → сверка строк/хешей + `PRAGMA integrity_check` и `PRAGMA foreign_key_check` + негативный тест на усечённый/битый файл журнала. Отказ отката `PublishedRollbackForbidden` подтверждается реальным SUT `lms.core.BatchJournal` (`tests/core/core_tests.blood`, `src/dst/core_sim.blood`) без переписывания SUT на bash/Python.
- **Out of scope (явный перенос; статус `docs/migration/coverage.tsv` остаётся `blocked`):**
  - **W3:** UI приложения (`pkg/ui`) и UI DST.
  - **W17 / W18 (миграционный стенд с Docker/PG17/Moodle):** прямой прогон `src/storage/` против живого PG17, сверка статических реестров с живым установленным Moodle включая отключённые плагины (`R10`), обновлённая копия БД `5.2.0 → 5.3.0 → 5.3.2+` (`R8`), обновление `docs/MIGRATION.md` / снятие `blocked` в `coverage.tsv` (`R14`).
- **Model matrix** — по [AGENTS.md](../AGENTS.md) (`repo`): координатор/планирование — текущая сессия; реализация — `Gemini Neon (High)`; DA/LV — `Gemini Helium (High)`.
- **Risks** — `R8`, `R10`, `R13`, `R14`, `R15` из [RISK_REGISTER.md](../RISK_REGISTER.md).

## Контракт доступа к данным (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (Build 20261215, `e1db652ad257c0343e3fbb2c16c70629f91a551c`, `public/version.php` `2026100502.02`).
- **СУБД:** `pgsql` (PostgreSQL 17, `verify_postgres_table` в `src/storage/schema.blood` + live-каталог `scripts/check-xmldb`) и `sqlite` (`sql.sqlite.Memory`/`sql.sqlite.Open`, `scripts/rehearsal-restore`) через `sql.Db` без авто-переключения профиля.
- **Состав и версии плагинов:** срез ядра `core` (5 таблиц `config`, `user`, `course`, `enrol`, `user_enrolments` + статический реестр 499 таблиц) и фикстура `local_blood_probe`.
- **Покрываемые операции:** `verify_profile` (PG 9 `DEFAULT` + 4 FK через `pg_constraint`), `check-xmldb --verify-live-catalog` (`LENGTH`/`DECIMALS`/`DEFAULT`/`SEQUENCE`), изолированный бэкап/восстановление SQLite + `integrity_check`/`foreign_key_check`.

## Tracks & Exclusive File Locks

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `scripts/check`, `docs/WAVE2_3_PLAN.md`, `docs/CORE_PLAN.md`, `DEVLOG.md`, `RISK_REGISTER.md` | Жёсткий `awk` (`passed == executed`, exit 1 при отсутствии строки) в `scripts/check`, фиксация W2.3 в `CORE_PLAN.md`, интеграция, полная регрессия, коммиты. |
| W2.3-A | `src/storage/schema.blood`, `tests/storage/storage_tests.blood`, `src/dst/storage_sim.blood` | PG-паритет `column_default` (9 `DEFAULT`) и валидных нечастичных индексов `pg_index` для 4 логических FK Moodle в `verify_postgres_table` + `DstSqlDb` + негативные тесты в `MockMoodlePgDb` (RED → GREEN). |
| W2.3-B | `src/dst/core_sim.blood`, `tests/dst/core_sim_tests.blood` | Проверка `disk_j.state(bid) == .Some(BatchState.Blocked)` после `BatchJournal.reload` в `core_dst_check_invariants` + негативный RED → GREEN тест порчи `Blocked` в `MemFs` (сохраняя побайтовое совпадение `w2.2-replay.tsv`). |
| W2.3-C | `scripts/check-xmldb`, `tests/scripts/test_check_xmldb.py`, `scripts/audit-moodle-w2`, `scripts/rehearsal-restore` | Усилить `--verify-live-catalog` (`LENGTH`, `DECIMALS`, `DEFAULT`, `SEQUENCE`), создать `tests/scripts/test_check_xmldb.py`, `scripts/audit-moodle-w2` (офлайн TSV + `--moodle-archive`) и `scripts/rehearsal-restore` (SQLite + бэкап/порча/восстановление + `integrity_check`/`foreign_key_check` + негативный тест битого журнала), прогнать все 3 скрипта и тесты. |

Исполнители используют изолированные временные каталоги (`mktemp -d` под `$TMPDIR`) и не коммитят.

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint`, `blood test --engine native` с жёстким `awk` `executed>0 && passed==executed && failed==0 && skipped==0 && refused==0`, `blood build -o build/dst`), сверка W1 (`w1-replay.tsv`), W2.1 (`w2.1-replay.tsv`), W2.2 (`w2.2-replay.tsv`), проверка локальных ссылок и `git diff --check`.
2. **PG-паритет `verify_profile` (`tests/storage/storage_tests.blood`):** RED → GREEN для 9 `DEFAULT` и 4 FK в `verify_postgres_table`.
3. **DST W2.3-B (`tests/dst/core_sim_tests.blood`):** RED → GREEN для `blocked_batches` после `BatchJournal.reload` при сохранении побайтового совпадения `docs/evidence/w2.2-replay.tsv`.
4. **Скрипты и Python-тесты W2.3-C:** `python3 -m unittest tests/scripts/test_check_xmldb.py`, `./scripts/audit-moodle-w2`, `./scripts/rehearsal-restore` — все exit 0.
5. **Независимый `DA_GATE` (`Gemini Helium High`):** проверка реализации, тестов, `git diff` и `RED → GREEN`; все замечания (включая `LOW`) исправляются до `PASS` либо фиксируются как follow-up.
