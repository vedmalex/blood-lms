---
workflow_state:
  workflow: wave-coding
  version: "1.0.0"
  state: ARCHIVED
  gate_verdict: { verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, revision: "W2.1" }
  revise_count: 1
  updated_at: "2026-12-30T18:28:00+03:00"
---

# W2.1. Адаптеры БД (`pgsql` / `sqlite`), XMLDB-компаратор и паспорт профиля

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium High`, 0 CRITICAL/HIGH/MEDIUM). Базовая ревизия: `b8f3dd3`.
- **Scope** — подволна W2.1 на **Blood `0.0.28`** (`#43475fb3`, store vintage `#b6a0044a`):
  - два профиля хранилища (`pgsql` и `sqlite`) через общий интерфейс `sql.Db` без автоматического переключения при ошибке;
  - внешний паспорт профиля и валидация схемы БД (fail-closed при неизвестной версии или несовпадении схемы, без самопроизвольных изменений схемы);
  - политика префиксов таблиц (`ref_`, `mdl_`, пустой `""`) и валидатор префикса;
  - перенос операций W1 (`ensure_enrolment`, `enrolment_active`) за границу `sql.Db` с сохранением регрессии W1 и учётом дельты W1 → W2 (`timeend DEFAULT=2147483647` vs явное `0`, реальная последовательность PostgreSQL);
  - полноценный XMLDB/catalog-diff компаратор (замена W1-only `scripts/check-schema`);
  - переход `sql.pg` с `crypto.Unaudited`/`tls.Disabled`/`sslmode=disable` на `crypto.awslc`/`tls.awslc` (`allow_ffi: true`) с эфемерным TLS CA/cert (`ssl=on`, `hostssl`) для PostgreSQL 17;
  - детерминированный seam `.Random` для `sql.sqlite`/`bsqlite` в DST;
  - чистый повтор handoff W1: `infra/db/run.sh` (с нуля, с TLS) и непрерывный `scripts/moodle-reference`.
- **Out of scope (перенесено в W2.2 / W3):**
  - UI приложения и UI DST — **W3**.
  - Службы ядра (`cache`, `lock`, `events`, `hooks`, `cron`, `local_*`) — **W2.2**.
  - **Допуск записи для профилей `pgsql`/`sqlite` остаётся `blocked` до закрытия в W2.2:** проверка обновлённой копии БД (`R8`), долговечный журнал пакетов `planned → running → verified → published / blocked` и репетиция изолированного восстановления БД и файлов (`R15`), обновление `docs/MIGRATION.md` / `docs/migration/coverage.tsv` (`R14`), пересверка контрольной суммы `moodle-inventory.tsv` и ревизия ~81 `db/upgrade.php` без статических savepoints.
- **Model matrix** — по [AGENTS.md](../AGENTS.md) (`repo`, R4 закрыт): координатор/планирование — текущая сессия; реализация и документация — `Gemini Neon (High)`; DA/LV — `Gemini Helium (High)`.
- **Risks** — `R1`, `R2`, `R7`, `R8` (частично, чистая БД), `R12`, `R13` из [RISK_REGISTER.md](../RISK_REGISTER.md); `R14`/`R15` и обновлённая копия `R8` — в W2.2.

## Pre-check Blood `0.0.28` (выполнен)

- `blood pkg search awslc` подтвердил:
  - `tls.awslc (early) [Fs, Random, ffi]` (`blood pkg add tls.awslc`)
  - `crypto.awslc (early) [ffi]` (`blood pkg add crypto.awslc`)
- `blood test --help` подтвердил `--seed N`, `--replay TOKEN` (токен `bt1_...` из вывода падающего/property теста) и `--engine native`.
- Ревизия `c3b7430d145e` зафиксирована в `infra/db/smoke/package.lock`; корневой `package.lock` создаётся координатором в Фазе 0.

## Контракт доступа к данным (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (Build 20261215, `e1db652ad257c0343e3fbb2c16c70629f91a551c`, `public/version.php` `2026100502.02`, SHA-256 архива `5b09a535...`).
- **СУБД:**
  - `pgsql`: PostgreSQL 17 (`postgres:17-alpine@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325`), адаптер `sql.pg.Open` / `sql.pg.Pooled` (Blood `0.0.28`).
  - `sqlite`: встроенный SQLite через `sql.sqlite` / `bsqlite` (Blood `0.0.28`), `sql.sqlite.Open` (файл) и `sql.sqlite.Memory` (тесты). На **каждом** открытом соединении SQLite обязательно выполняется `PRAGMA foreign_keys = ON`.
- **Состав и версии плагинов:** срез ядра `core` (`public/lib/db/install.xml`: таблицы `user`, `course`, `enrol`, `user_enrolments`, `config`), плюс статическая проверка всех 499 таблиц XMLDB (83 `db/install.xml`) новым компаратором. Для standalone SQLite схема 5 таблиц (`user`, `course`, `enrol`, `user_enrolments`, `config`) строится из XMLDB-описания ядра.
- **Префиксы таблиц:** поддерживаются `ref_`, `mdl_` и пустой префикс `""`. Валидатор префикса разрешает только `[a-z0-9_]*` длиной `0..16` символов, отклоняя любые иные символы (пробелы, `;`, кавычки, заглавные, длина >16) до формирования SQL.
- **Внешний паспорт профиля (`verify_profile`):** хранится **вне БД** (структура/файл паспорта по [MIGRATION.md](MIGRATION.md): точная строка версии Moodle `"2026100502.02"` без округления, ревизия кода, версия Blood `"0.0.28"`, движок `pgsql`|`sqlite`, префикс, контрольная сумма ожидаемой схемы). `verify_profile` читает `config` (`name = 'version'`) и метаданные целевых таблиц; при неизвестной версии, отсутствии таблицы, несовпадении колонок/типов/ключей или ошибке подключения — немедленный fail-closed с диагностикой, без записи и **без автоматического переключения профиля** (`pgsql` ↛ `sqlite`).
- **Покрываемые операции:**
  1. `verify_profile(passport)` — допуск или fail-closed отказ.
  2. `ensure_enrolment(enrolid, userid, modifierid, now)` — идемпотентная вставка в `user_enrolments` через параметризованный SQL. Неизвестная ссылка (`user`, `enrol`, `course` **или `modifierid`**) → `Unknown`; существующая пара `(enrolid, userid)` → `Existing` без изменения полей; новая пара → `Created` с явными `status=0`, `timestart=0`, `timeend=0`, `modifierid`, `timecreated=now`, `timemodified=now`.
  3. `enrolment_active(courseid, userid, now)` — наличие хотя бы одной активной записи через включённый `enrol` (`status=0`), неудалённого пользователя (`deleted=0`), `ue.status=0`, `timestart <= now`, `(timeend = 0 OR timeend > now)`.
- **Дельта W1 → W2:**
  - `user_enrolments.timeend`: в XMLDB `DEFAULT=2147483647`, но явная вставка бессрочной записи передаёт `0`; проверяем оба случая (явный `0` и чтение строк со значением `DEFAULT=2147483647`).
  - Последовательности PostgreSQL (`BIGSERIAL`): глобально гарантируются **уникальность и положительность `id`** (выдача последовательностью монотонна, но допускаются пропуски после отката и out-of-order фиксация при конкурентных транзакциях).
- **Blood `0.0.28` криптография, TLS и `.Random`:**
  - Рабочий профиль `pgsql` использует `crypto.awslc` и `tls.awslc` (`allow_ffi: true`); `crypto.Unaudited`, `tls.Disabled` и `sslmode=disable` запрещены. В `infra/db/run.sh` выпускается эфемерный CA + серверный сертификат (SAN `IP:127.0.0.1,DNS:localhost`), PostgreSQL 17 запускается с `ssl=on` и `pg_hba.conf` `hostssl`, клиент доверяет этому CA.
  - `sql.sqlite`/`bsqlite` требует `.Random` — в Фазе 0 проверяется подстановка детерминированного провайдера `.Random` в `sql.sqlite`; в DST W2.1 `.Random` изолируется за детерминированным seam от `DST_SEED`.

## Фаза 0 (до параллельного старта треков, выполняет координатор)

1. Добавить зависимости (`sql`, `sql.sqlite`, `sql.pg`, `pg`, `crypto`, `crypto.awslc`, `tls`, `tls.awslc`) в корневой `package.blood` и сгенерировать `package.lock` (`blood pkg lock`), проверить `blood check`.
2. Проверить детерминированный перехват `.Random` для `sql.sqlite` в Blood `0.0.28` (если `bsqlite` не принимает пользовательский провайдер `.Random` — зафиксировать это до реализации и использовать детерминированный seam на границе `sql.Db`).
3. Зафиксировать публичные сигнатуры модуля `src/storage` (типы `Profile`, `Passport`, `StorageError`, `StorageOp`) для согласованной работы W2.1-A и W2.1-B.

## Tracks & Exclusive File Locks

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `package.blood`, `package.lock`, `main.blood`, `scripts/check`, `scripts/sweep`, `scripts/dst`, `scripts/mutations`, `.github/workflows/w1.yml`, `DEVLOG.md`, `RISK_REGISTER.md` | Фаза 0, сохранение регрессии W1 (`scripts/sweep`, `scripts/mutations`, `w1-replay.tsv`), подключение режима JSONL в `main.blood`, интеграция, полная регрессия, коммиты. |
| W2.1-A | `src/storage/**`, `tests/storage/**`, `src/enrollment/**`, `tests/enrollment/**` | Валидатор префикса (`ref_`, `mdl_`, `""` + негативные тесты), внешний паспорт и `verify_profile` (fail-closed, без fallback), адаптеры `pgsql` и `sqlite` (`PRAGMA foreign_keys = ON`) за границей `sql.Db` для `ensure_enrolment` (включая проверку `modifierid`) и `enrolment_active`, общий набор контрактных тестов на обоих движках + live-engine fault tests (RED → GREEN). Не ломать существующие W1-тесты `tests/enrollment/**`. |
| W2.1-B | `src/dst/**`, `tests/dst/**` | Расширение нативного DST под W2.1: граница хранилища `sql.Db` seam, детерминированный `.Random` seam, инъекции сбоев (отказ подключения, занятый SQLite, обрыв PG, откат транзакции с пропуском sequence, частичный сбой), двухрежимный вывод трасс (W1-текст для `docs/evidence/w1-replay.tsv` + W2.1 JSONL со схемой из `DST_PROTOCOL.md` и отдельным baseline `docs/evidence/w2.1-replay.tsv`), `RED → GREEN` для каждого нового инварианта. |
| W2.1-C | `scripts/check-xmldb`, `scripts/check-schema`, `scripts/moodle-reference`, `infra/db/**`, `infra/moodle/**` | Полноценный двухуровневый компаратор `scripts/check-xmldb` (статика: 83 `db/install.xml` / 499 таблиц, все типы `int`/`char`/`text`/`number`/`binary`/`float`/`datetime`, `LENGTH`/`DECIMALS`/`UNSIGNED`/`NULL`/`DEFAULT`/`SEQUENCE`/`KEYS`/`INDEXES`; live catalog-diff `pg_catalog`/`information_schema` и SQLite `sqlite_master`/`PRAGMA` до и после Blood; делегация из `scripts/check-schema`); обновление `infra/moodle/w1.xml` (добавить `config`); перевод `infra/db/smoke` и `infra/db/run.sh` на `crypto.awslc`/`tls.awslc` + эфемерный TLS CA/cert (`ssl=on`, `hostssl`) для PG17; обновление и непрерывный чистый прогон `scripts/moodle-reference` (включая Blood против БД Moodle, catalog-diff до/после, двустороннее чтение Moodle ↔ Blood и отказ при несовпадении схемы). |

Исполнители используют изолированные временные каталоги (`mktemp -d` под `$TMPDIR`) и не коммитят.

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint` 0 findings, `blood test --engine native` с `executed>0 passed==executed failed=0 skipped=0 refused=0`, `blood build -o build/dst`), `./scripts/mutations`, проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Контрактные и live-engine тесты (`pgsql` и `sqlite`, раздельные сводки с `executed>0 passed==executed failed=0 skipped=0 refused=0`):**
   - Общий набор контрактных тестов на обоих движках: конкурентная вставка `(enrolid, userid)` → 1 строка, два `enrol` независимы, откат не публикует данные, повтор идемпотентен, неизвестный `modifierid` → `Unknown`, `timeend=0` и `DEFAULT=2147483647`, префиксы `ref_`, `mdl_`, `""` и негативные тесты валидатора префикса.
   - Live-engine fault tests: файловый SQLite с двумя соединениями (`SQLITE_BUSY` + busy timeout), `PRAGMA foreign_keys = ON`, `PRAGMA foreign_key_check`/`integrity_check` и reopen файла; реальный PG17 с обрывом соединения (`pg_terminate_backend`) и конкурентной гонкой `UNIQUE`; негативный тест fail-closed без автоматического fallback `pgsql` → `sqlite`.
3. **Совместимость с Moodle 5.3.2+ (`pgsql`) и TLS:** чистый прогон `infra/db/run.sh` с нуля (TLS `awslc` + `hostssl`), непрерывный `scripts/moodle-reference`, статическая проверка 499 таблиц XMLDB + live catalog-diff до и после работы Blood, двустороннее чтение Moodle ↔ Blood, штатный `check_database_schema.php`, отказ при несовпадении паспорта/схемы.
4. **Нативный DST W2.1:** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением трасс; сохранение регрессии W1 (`cmp docs/evidence/w1-replay.tsv build/replay.tsv`); отдельный JSONL baseline `docs/evidence/w2.1-replay.tsv` (версия формата, ревизия, Blood `0.0.28`, профиль, сценарий, хеш фикстуры, seed, бюджеты, отсортированные ключи, без wall-clock и адресов памяти); явный `RED → GREEN` для каждого нового инварианта; проверка `blood test --replay <TOKEN>` на воспроизводимом токене `bt1_...` из падающего RED-прогона.
5. **Независимый `DA_GATE` (`Gemini Helium High`):** проверка реализации, тестов, `git diff`, DST, `RED → GREEN` и раздельных отчётов `pgsql`/`sqlite`; все замечания (включая `LOW`) исправляются до чистого `PASS`.
