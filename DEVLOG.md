# Журнал разработки

## 2026-12-30 · Инициализация

- Исходное состояние — новая ветка main без HEAD, исходников, манифеста и тестов. Исходная спецификация ограничена целью создать LMS на Blood. Контракты миграции требуют отдельной проверки.
- Установлен Blood 0.0.27 для Linux x86_64, SHA256 архива проверена. В корне blood test, blood check, blood lint и blood build по отдельности вернули 2 (нет workspace.blood или package.blood). Тестов выполнено 0. Повторить после создания пакета в W1.
- GitHub Releases vedmalex/workflow v1.2.1, SHA256SUMS для VERSION и архива совпали. Временная папка удалена. Три относительные ссылки на ../skills.
- Установлен официальный skills/blood из anomalyco/blood@5ef84b095e291cbdfd22fcb68bb6727911fd5e90 с MIT LICENSE. Содержимое сверено с Git blob ID upstream.
- После опроса моделей и grilling согласованы матрица repo, ON и временная замена Sonnet в W1. План и спецификация до утверждения остаются предложениями.
- Первый локальный HEAD после подключения инструментов — f5913f1. В неизменённом skills/logic-verification/assets/report-template.md есть концевые пробелы Markdown, отмеченные git diff --check.
- Поиск blood pkg search dst не нашёл штатного пакета. Для W1 запланирован собственный симулятор на Blood по skills/dst-sim.
- GitHub подтвердил public и push для vedmalex/blood-lms. Начальная ветка main опубликована из локального Git. История независимая, без копирования Moodle и закрытого проекта.

## 2026-12-30 · Уточнение контракта БД

- Обязательна работа с существующими структурами Moodle. Первый предложенный профиль — Moodle 5.3 и PostgreSQL 17. Это ориентир для проверки, другие профили остаются в области проекта.
- Сверены [XMLDB ядра](https://github.com/moodle/moodle/blob/e1db652ad257c0343e3fbb2c16c70629f91a551c/public/lib/db/install.xml) и [логика записи](https://github.com/moodle/moodle/blob/e1db652ad257c0343e3fbb2c16c70629f91a551c/public/lib/enrollib.php). Уникальность относится к экземпляру способа записи и пользователю. Ограничение вместимости не универсально.
- Пересмотрены SPEC и W1, добавлены R7 и R8. PLAN_GATE остаётся открытым. Проверена документация, взаимодействие с реальной БД ещё не тестировалось.

## 2026-12-30 · Навыки Blood UI

Добавлены blood-ui и blood-ui-testing для встроенного pkg/ui. Сверены с blood guide ui и пакетом версии 0.0.27. Временный пример активации переключателя прошёл blood pkg lock и blood check после разделения сигнатур обработчиков Scene и ui.app. Исполнение теста не подтверждено, см. R9. Зависимости приложения не изменялись.

## 2026-12-30 · Исследование ядра и план W1–W18

- Baseline main 98a5141. Изучен архив moodle/moodle@e1db652ad257c0343e3fbb2c16c70629f91a551c, Moodle 5.3.2+ Build 20261215. Эталонная платформа PostgreSQL 17. Публикуются только анализ и индексы публичных исходников.
- Сверены 126 уникальных ключей lib/components.json с core-waves.tsv. Проверены пути и уникальность 3253 строк moodle-inventory.tsv и 3732 строк moodle-tests.tsv. Карта файлов тестов не означает выполнение этих тестов. Moodle, PostgreSQL и приложение Blood в исследовании не запускались.
- По прямому указанию пользователя ручное подтверждение заменено независимым DA/LV плана. Автоматический переход только при успешных проверках. Обязательны DST, исправление всех дефектов и повторная проверка волны целиком. В YAML проверены четыре пары переходов принятия и возврата, локальные ссылки и сопоставление путей с ревизией Moodle.
- Независимая DA/LV (Luna) подтвердила реестры, критерии плана, проект DST и выборочно проверенные исходные контракты. Первый вердикт REVISE по W1 и процессу. Заданы значения девяти полей и порядок выделения id, уточнён запуск следующего экземпляра координатором. Повторный PASS по PLAN_GATE W1 (Git blob 596fd4a50a721936541f46a41945ae265a51cd73) и workflow (dce4927eaa3849ae819feb9ae580391b1f658b5f). Состояние W1 — IMPLEMENT, DA_GATE реализации ещё не проводился.

## 2026-12-30 · Профили хранилища

На базе 6091487 добавлен план двух адаптеров W2. В Blood 0.0.27 проверены blood pkg search sql, blood pkg search postgres и документация pkg/sql. В public/lib/dml эталонной Moodle подтверждён драйвер pgsql. SQLite проверяется отдельно по логическим контрактам. W1 остаётся в памяти. Подключения к БД и изменения схем не выполнялись.

## 2026-12-30 · Версионная матрица Moodle → Blood

База main 06024a9. Для первой цепочки выбраны теги v5.2.0, v5.3.0 и зафиксированная сборка 5.3.2+. Ревизии и числовые версии сохранены в docs/migration/checkpoints.tsv. Для каждого снимка исследованы компоненты ядра, объявления плагинов, права, службы, XMLDB, upgrade.php и UPGRADING.md.

В матрице 10 095 строк по трём версиям. Обнаружено 475 различий в отслеживаемых атрибутах. Отдельно проиндексированы 480 вхождений шагов обновления и 352 пункта заметок. Проверены уникальность ключей, пути, строки источников, суммы покрытия двух адаптеров и совпадение последнего среза с прежней инвентаризацией. Повторный статический анализ дал одинаковые SHA-256 всех шести TSV. Миграции, прогоны на СУБД и DST этого протокола ещё не выполнялись.

DA/LV Luna первоначально отметил неполный охват. После добавления событий, задач, CLI и типов расширений получен PASS полноты статического среза 5.3.2+ по всем 11 категориям (3253 + 126 = 3379). Этот вердикт не разрешает перенос рабочей БД.

## 2026-12-30 · Интеграция W1

- База 92cc0b0. PLAN_GATE принят после исправлений. В 36eb6b4 добавлены пакет lms, версионированное ядро, тесты, симулятор и сценарии запуска. Вложенный манифест отделяет примеры из skills/blood от сборки приложения.
- IMPLEMENT_GATE прошёл после подключения общего пути повторной доставки и устранения замечания линтера. Независимый DA/LV дал PASS. После DA_GATE повторно выполнен scripts/check на Blood 0.0.27 и clang 19.1.7. Все 6 тестов прошли, пропусков и отказов нет. 100 seed по два раза дали одинаковые трассы для каждого seed. INTEGRATE_GATE пройден. [Отчёт и RED → GREEN](docs/WAVE1_REPORT.md).
- В aa58c85 добавлена CI-проверка с сохранением журналов. [Прогон на GitHub](https://github.com/vedmalex/blood-lms/actions/runs/52714949022) прошёл. Проверки отдельных пакетов инфраструктуры выполняются отдельно.
- По рекомендации DA/LV добавлена проверка среза XMLDB. На install.xml ревизии e1db652ad257c0343e3fbb2c16c70629f91a551c проверка прошла. Снятие уникальности enrolid-userid обнаружено. Результат ограничен полями проекции, ключами и индексами в infra/moodle/w1.xml. Статусы покрытия миграции не повышались.
- Headless-пакет infra/ui прошёл check и lint. Нативный тест активации кнопки прошёл дважды, executed=1 и refused=0. UI приложения остаётся в W3.
- Переопределение модели W1 сброшено. Следующая волна начинается с PREFLIGHT и проверки доступности модели реализации по R4.
- Повторный запуск scripts/mutations выявил все 27 нарушений. После восстановления прошли нативные тесты и сравнение трассы seed 42. CI сверил с образцом все 100 SHA-256 в 94cc188.
- При возобновлении использован уже собранный бинарник из исходников infra/db/smoke. SQLite подтвердил CREATE, INSERT, SELECT и повторное открытие файла. PostgreSQL 17 подтвердил CREATE, INSERT и SELECT через sql.Db на одноразовой базе. Полный сценарий с чистой сборкой после возобновления не повторялся.
- Moodle 5.3.2+ установлен с префиксом ref_ на PostgreSQL 17. После паузы восстановлены исходники и конфигурация CLI на той же временной БД. Штатный check_database_schema.php подтвердил схему. Проверки дубликата, приостановки, второго экземпляра, срока и отключения прошли. Проверка выполнялась по этапам, непрерывный запуск scripts/moodle-reference ещё нужно повторить. Тестовые контейнеры удалены.
- Контрольная точка по запросу пользователя. Остановка после W1 до запуска W2.

## 2026-12-30 · Переход на Blood 0.0.28 и аудит планов перед W2

- Обновлён toolchain до `blood 0.0.28` (`#43475fb3`, store vintage `#b6a0044a`), синхронизированы `skills/blood*`, `infra/ui/package.lock`, `infra/db/smoke/package.lock`, `scripts/check`, `infra/db/run.sh` и `.github/workflows/w1.yml`.
- Полный прогон `./scripts/check` на Blood 0.0.28 прошёл чисто (`6/6` тестов, `0` lint, `100` seeds × 2 прогона, побайтовое совпадение `build/replay.tsv` с `docs/evidence/w1-replay.tsv`).
- Проведён независимый двойной аудит планов и реестров на базе `Gemini Helium (High)` (вердикт `FAIL` до устранения расхождений).
- Согласованы решения перед стартом W2:
  - Матрица моделей (закрыт R4): Реализация и документация — `Gemini Neon (High)`, DA/LV и аудит — `Gemini Helium (High)`, координатор/планирование — текущая сессия.
  - W2 остаётся без UI (UI приложения и UI DST стартуют в W3) и разбивается на подволны **W2.1** (БД `pgsql`/`sqlite`, XMLDB-компаратор, паспорт, TLS `awslc`, `.Random` seam, чистый повтор W1 handoff) и **W2.2** (службы ядра, загрузчик `local_*`).
  - Целевые UI-платформы: Native `pkg/ui` (Desktop + Web/Wasm + iOS/Android) + HTTP/REST API совместимость с Moodle (без legacy HTML-шаблонов).

## 2026-12-30 · Интеграция и архивация W2.1

- База `b8f3dd3`. `PLAN_GATE` W2.1 (`docs/WAVE2_PLAN.md`) пройден с вердиктом `PASS` (`Gemini Helium High`, `revise_count: 1`).
- Реализованы и интегрированы 3 трека:
  - **W2.1-A** (`src/storage/{types,schema,adapter}.blood`, `tests/storage/storage_tests.blood`): валидатор префиксов `[a-z0-9_]*` (`0..16`), внешний паспорт `verify_profile` (fail-closed, `indisvalid`, `indnkeyatts`, `PRIMARY KEY(id)`, `UNIQUE(name)` на `config`, без fallback `pgsql` ↛ `sqlite`), адаптеры `pgsql`/`sqlite` за `sql.Db` (`PRAGMA foreign_keys = ON`, `ensure_enrolment` с проверкой `modifierid`, `enrolment_active`), 6/6 тестов RED → GREEN.
  - **W2.1-B** (`src/dst/storage_sim.blood`, `tests/dst/storage_sim_tests.blood`): нативный DST поверх реального `lms.storage.*` через `DstSqlDb` и `DstRandom` (без якорного вызова, реальный `SELECT random()`), отказы движков (`ConnectRefused`, `SqliteBusy`, `PgConnectionDrop`, `TxRollback` с `pg_seq_gaps`, `PartialBeforeCommit`, `LostResponseAfterCommit`), JSONL `w2.1-jsonl-1` (`std.json.Writer`), RED → GREEN с `blood test --replay`, 100 seeds × 2 прогона × 2 профиля (`docs/evidence/w2.1-replay.tsv`).
  - **W2.1-C** (`scripts/check-xmldb`, `scripts/check-schema`, `scripts/moodle-reference`, `infra/db/**`, `infra/moodle/{w1.xml,interop.php}`): двухуровневый XMLDB/catalog-diff компаратор (499 таблиц / 83 `install.xml`), переход на `crypto.awslc`/`tls.awslc` + TLS 1.3 `hostssl` (`sslmode=verify-full`, отказ на `disable/prefer/allow/default`), живые PG17 тесты гонки `UNIQUE`, `pg_terminate_backend` и непрерывный `scripts/moodle-reference` (0 отличий схемы, двустороннее чтение Moodle ↔ Blood).
- Независимый `DA_GATE` (`Gemini Helium High`) после устранения замечаний `REVISE` выдал **`PASS`** (0 CRITICAL/HIGH/MEDIUM). Follow-up на W2.2: проверка `DEFAULT` и `PRAGMA foreign_key_list` в `verify_profile`, `LENGTH/DECIMALS/DEFAULT/SEQUENCE` в `check-xmldb` live-проверке, прямой прогон `src/storage/` против живого PG17.
- Полная регрессия: `./scripts/check` (`19/19` тестов passed, `failed=0 skipped=0 refused=0`), `cmp docs/evidence/w1-replay.tsv build/replay.tsv` OK, `git diff --check` OK. W2.1 переведён в `ARCHIVED`, продолжаем к **W2.2**.

## 2026-12-30 · Интеграция и архивация W2.2

- База `9909e88`. `PLAN_GATE` W2.2 (`docs/WAVE2_2_PLAN.md`) пройден с вердиктом `PASS` (`Gemini Helium High`, `revise_count: 1`).
- Реализованы и интегрированы 3 трека:
  - **W2.2-A** (`src/core/{types,cache,lock,events,hooks,tasks,session,logstore,plugins,journal}.blood`, `tests/core/core_tests.blood`): все 9 служб ядра (`Cache` anti-resurrection, `LockManager` с `fencing_token`/TTL, `EventBus` с `(kind, name, source)` + dedup, `HookDispatcher` с приоритетами и `stop_on_match`, `TaskQueue` с `dedup_key` и `max_retries -> Failed`, `SessionContract`, `LogstoreContract`, `PluginRegistry` + фикстура пустого типа `local_blood_probe`, `BatchJournal` с файловой долговечностью `write_atomic`/`reload` и `PublishedRollbackForbidden`), 12/12 тестов RED → GREEN.
  - **W2.2-B** (`src/dst/core_sim.blood`, `tests/dst/core_sim_tests.blood`): нативный DST W2.2 поверх реального `lms.core.*` (без копирования SUT), все 8 fault-маркеров, `w2.2-jsonl-1` через `std.json.Writer`, RED → GREEN с `blood test --replay 'bt1_70_...'`, 100 seeds × 2 прогона (`100` уникальных дайджестов, `docs/evidence/w2.2-replay.tsv`).
  - **W2.2-C** (`src/storage/schema.blood`, `tests/storage/storage_tests.blood`): проверка всех 9 `DEFAULT` (с нормализацией `dflt_value` SQLite) и всех 4 `FOREIGN KEY` (`PRAGMA foreign_key_list`) в `verify_profile`, 8/8 тестов RED → GREEN; усиленная проверка сразу выявила и помогла исправить 2 пропущенных `DEFAULT` в `src/dst/storage_sim.blood`.
- В `scripts/check` добавлена автоматическая сверка `docs/evidence/w2.1-replay.tsv` и `docs/evidence/w2.2-replay.tsv`.
- Независимый `DA_GATE` (`Gemini Helium High`) выдал **`PASS`** (0 CRITICAL/HIGH/MEDIUM, 6 LOW/advisory зафиксированы как follow-up на W2.3: проверка `blocked_batches` на `disk_j`, масштабирование `BatchJournal` append, проверка `passed == executed` в `scripts/check`, а также перенесённые пункты W2.3 из `WAVE2_2_PLAN.md`).
- Финальная регрессия: `./scripts/check` (`36/36` тестов passed, W1/W2.1/W2.2 baseline match), `git diff --check` OK. W2.2 переведён в `ARCHIVED`.

## 2026-12-30 · Интеграция и архивация W2.3 (завершение волны W2)

- База `9ae1f0f`. `PLAN_GATE` W2.3 (`docs/WAVE2_3_PLAN.md`) пройден с вердиктом `PASS` (`Gemini Helium High`, `revise_count: 1`).
- Реализованы и интегрированы 3 трека:
  - **W2.3-A** (`src/storage/schema.blood`, `tests/storage/storage_tests.blood`, `src/dst/storage_sim.blood`): PG-паритет всех 9 `DEFAULT` (`normalize_postgres_default` с защитой от over-normalization) и валидных нечастичных индексов `pg_index` (`a.attnum = ix.indkey[0]`, `current_schema()`, `indisvalid = true`, `indpred IS NULL`) для 4 логических FK Moodle (в соответствии со штатным `public $foreign_keys = false` в Moodle `sql_generator.php:89`), 10/10 тестов RED → GREEN, `w2.1-replay.tsv` побайтово совпал.
  - **W2.3-B** (`src/dst/core_sim.blood`, `tests/dst/core_sim_tests.blood`): проверка `disk_j.state(bid) == .Some(BatchState.Blocked)` после `BatchJournal.reload` + негативные RED → GREEN тесты, `w2.2-replay.tsv` побайтово совпал.
  - **W2.3-C** (`scripts/check-xmldb`, `tests/scripts/test_check_xmldb.py`, `scripts/audit-moodle-w2`, `scripts/rehearsal-restore`): усиление `--verify-live-catalog` (`LENGTH`, `DECIMALS`, `DEFAULT` с строгой валидацией PG-кастов `_is_pg_type_name`, `SEQUENCE`), 38/38 Python-тестов OK; `audit-moodle-w2` офлайн + `--moodle-archive` (`events=29/96, hooks=23/71, messages=16/53, caches=24/104, upgrade=130: 49+81 [noop=81, active=0]`); `rehearsal-restore` (SQLite + `integrity_check=ok`, `foreign_key_check=0`, `catalog_diff=0`, `5/5` fail-closed negative journal tests).
- В `scripts/check` добавлен жёсткий `awk` (`executed > 0 && passed == executed && failed=0 && skipped=0 && refused=0`).
- Независимый `DA_GATE` (`Gemini Helium High`) после устранения HIGH #1 и MEDIUM #2 выдал **`PASS`** (0 CRITICAL/HIGH/MEDIUM). Advisory LOW зафиксированы как follow-up (fail-closed в `audit-moodle-w2` при `active > 0`, сверка `events/hooks/messages/caches` с TSV, проверка `canonical_rows_sha256` и негативный FK-тест в `rehearsal-restore`, `executed == picked` в `scripts/check`).
- Финальная регрессия: `./scripts/check` (`39/39` Blood тестов, W1/W2.1/W2.2 baseline match), `38/38` Python-тестов `test_check_xmldb.py`, `git diff --check` OK. Волна **W2 (W2.1 + W2.2 + W2.3)** полностью завершена и переведена в `ARCHIVED`. Следующий этап — **W3** (нативный `pkg/ui`, UI DST, `ui-workflow-qa`, `actor-workflow-da`).

## 2026-12-30 · Интеграция и архивация W3 (нативный `pkg/ui`, декларативные UI-воркфлоу и UI DST)

- База `ad5ea7e`. `PLAN_GATE` W3 (`docs/WAVE3_PLAN.md`) пройден с вердиктом `PASS` (`Gemini Helium High`, `revise_count: 1`).
- Создана декларативная спецификация UI-воркфлоу `docs/domain/workflows/{ENTITIES,GUARDS,UI_ACTIONS,01-profile-and-ui-shell}.md` (включая `form_spec` и `element_dependencies`).
- В Фазе 0 подключена зависимость `ui` в корневой `package.blood` (`21 verified dependencies`).
- Реализованы и интегрированы 3 трека (`W3-A → W3-B → W3-C`):
  - **W3-A** (`src/ui_model/{types,i18n,timezones,form,table,state}.blood`, `tests/ui_model/ui_model_tests.blood`): темы (`Light`/`Dark`/`HighContrast`), локализация (`en`/`ru`/`ar` RTL), справочники/справка, зоны времени с DST (`America/New_York` `DstNonExistentLocalTime` + `fold=0/1`), формы с валидацией и возвратом фокуса, таблицы со стабильной сортировкой и пагинацией, `UI_ACTIONS` для 4 ролей × 3 статусов профиля, `request_seq`, `DoubleActivateGuard`, smooth wheel scroll (`Full` vs `Reduced`/`Instant`), 15/15 тестов RED → GREEN.
  - **W3-B** (`src/ui/app.blood`, `tests/ui/ui_tests.blood`): чистый нативный `pkg/ui` MVU-интерфейс со стабильными ключами `wf_w3_*`, 6/6 headless Level 1 `ui-workflow-qa` + `blood-ui-testing` тестов (`ui.Scene.open`, клавиатура + указатель, RTL-геометрия, resize, `d2 == d1` на прогретых redraw-кадрах).
  - **W3-C** (`src/dst/ui_sim.blood`, `tests/dst/ui_sim_tests.blood`): нативный UI DST поверх реальных `lms.ui.*` + `lms.ui_model.*`, 7 fault-маркеров, 7 шаговых инвариантов, канонический JSONL `w3-jsonl-1` (`std.json.Writer`), RED → GREEN с `blood test --replay 'bt1_66_...'`, 100 seeds × 2 прогона (`100` уникальных дайджестов, `docs/evidence/w3-replay.tsv`).
- Независимый `DA_GATE` (`Gemini Helium High`): код, тесты и `w3-replay.tsv` получили **`PASS`** (0 CRITICAL/HIGH/MEDIUM); финальное `LOW` замечание по copy-paste в `docs/domain/workflows/UI_ACTIONS.md` исправлено. Advisory follow-up на W4+: strict zero-alloc redraw (`d1 == 0`), связь `Scene.Wheel` → `UiMsg.WheelScroll`, корреляция `ApplyResponse` по ключу.
- Финальная регрессия: `./scripts/check` (`64/64` тестов passed, 0 lint warnings, W1 + W2.1 + W2.2 + W3 100-seed baseline match), `git diff --check` OK. Волна **W3** переведена в `ARCHIVED`.

## 2026-12-30 · Интеграция и архивация W4 (пользователи, аутентификация, RBAC, токены/CSRF, приватность и Auth/UI DST)

- База `1ec69c6`. `PLAN_GATE` W4 (`docs/WAVE4_PLAN.md`) пройден с вердиктом `PASS` (`Gemini Helium High`, `revise_count: 1`).
- Создана декларативная спецификация `docs/domain/workflows/02-auth-roles-privacy.md` (`LoggedOut → Authenticated → ReauthRequired`, `form_spec`, `element_dependencies`).
- Реализованы и интегрированы 3 трека (`W4-A → W4-B → W4-C`):
  - **W4-A** (`src/auth/{types,users,auth,rbac,security,privacy}.blood`, `tests/auth/auth_tests.blood`): детерминированные швы (`TokenGen`, `now`), CRUD/bulk пользователей, `Argon2id` через `crypto.awslc` (RFC 9106 + upper cap) и fail-closed `bcrypt` (`BcryptVerifierUnavailable`, `R16`), иерархия контекстов (`System→Category→Course→Module`, `User`, защита от циклов, непереопределимый `Prohibit`), `moodle/api:createtoken` + `rest_api_tokens` (`5.3.2+` поля `timeexpirednotified`/`timeexpirywarned`) + санитизация GET + `appsitecheck` (`410 Gone`), CSRF `X-Moodle-Sesskey` (все 4 write-метода × 3 варианта + освобождения), согласия и приватность (`export_user_data` без 5 секретов, `delete_user_data` отзывает всё), 12/12 тестов RED → GREEN.
  - **W4-B** (`src/ui/auth_view.blood`, `tests/ui/auth_ui_tests.blood`, `namespace lms.ui.auth`): чистый нативный `pkg/ui` MVU-экран со стабильными ключами `wf_w4_*`, `Guest` = 0 мутаций, отзыв сессии/роли при открытой форме → `ReauthRequired` без записи, 5/5 headless Level 1 тестов RED → GREEN.
  - **W4-C** (`src/dst/auth_sim.blood`, `tests/dst/auth_sim_tests.blood`): нативный Auth/UI DST поверх реальных `lms.auth.*` + `lms.ui.auth.*` и `ui.Scene.open`, 7 fault-маркеров, 7 шаговых инвариантов, канонический JSONL `w4-jsonl-1` (`std.json.Writer`), RED → GREEN с `blood test --replay 'bt1_68_...'`, 100 seeds × 2 прогона (`100` уникальных дайджестов, `docs/evidence/w4-replay.tsv`).
- Независимый `DA_GATE` (`Gemini Helium High`) выдал **`PASS`** (0 CRITICAL, 0 HIGH). При интеграции закрыты `M1` (очистка `pending_*` в `clear_to_logged_out`) и `L4` (`TOKEN_REVOKE`/`PRIVACY_EXPORT` в `02-auth-roles-privacy.md`); `R16` (`bcrypt`) и advisory `L1–L3, L5–L6` зафиксированы как follow-up.
- Финальная регрессия: `./scripts/check` (`85/85` тестов passed, 0 lint warnings, W1 + W2.1 + W2.2 + W3 + W4 100-seed baseline match), `git diff --check` OK. Волна **W4** переведена в `ARCHIVED`.

## 2026-12-30 · Интеграция и архивация W5 (файловые области, черновики, антивирус/карантин, MIME/лицензии, портфолио и Files/UI DST)

- База `7c58ba5`. `PLAN_GATE` W5 (`docs/WAVE5_PLAN.md`) пройден с вердиктом `PASS` (`Gemini Helium High`, `revise_count: 1`).
- Создана декларативная спецификация `docs/domain/workflows/03-files-and-quarantine.md` (`Empty → DraftUploading → Scanning → CleanReady | Quarantined | ScanError`, `form_spec`, `element_dependencies`).
- Реализованы и интегрированы 3 трека (`W5-A → W5-B → W5-C`):
  - **W5-A** (`src/files/{types,storage,drafts,antivirus,services}.blood`, `tests/files/files_tests.blood`): content-addressed `FileStore` с `refcount` (BLAKE3 до `SHA-1 CHAR(40)`), path traversal защита, черновики (`interrupted_upload` → 0 вклада в `refcount`, идемпотентный повтор + `UploadConflict`, `publish_draft` move), антивирус/карантин/`ScanError` (`release_from_quarantine -> Unscanned` + аудит, `purge_quarantined`), MIME mismatch (`MZ`/`ELF`/`#!`/`<?php`/`<script`), лицензии, `filepicker`, конвертер с ACL + инвалидацией кэша при `refcount == 0`, портфолио через `RbacStore.has_capability`, 9/9 тестов RED → GREEN.
  - **W5-B** (`src/ui/files_view.blood`, `tests/ui/files_ui_tests.blood`, `namespace lms.ui.files`): чистый нативный `pkg/ui` MVU-экран со стабильными ключами `wf_w5_*`, полная 11-строчная матрица `UI_ACTIONS` (6 состояний × 5 ролей), клавиатура/фокус/`a11y`, `d2 == d1` на redraw, 5/5 headless Level 1 тестов RED → GREEN.
  - **W5-C** (`src/dst/files_sim.blood`, `tests/dst/files_sim_tests.blood`): нативный File/UI DST поверх реальных `lms.files.*` + `lms.ui.files.*` и `ui.Scene.open`, 7 fault-маркеров, 7 шаговых инвариантов, канонический JSONL `w5-jsonl-1` (`std.json.Writer`), RED → GREEN с `blood test --replay 'bt1_69_...'`, 100 seeds × 2 прогона (`100` уникальных дайджестов, `docs/evidence/w5-replay.tsv`).
- Независимый `DA_GATE` (`Gemini Helium High`) выдал **`PASS`** (0 CRITICAL, 0 HIGH, 0 MEDIUM; 6 advisory `LOW` зафиксированы как follow-up на W17–W18: граница 1024 Б в `has_dangerous_signature`, retention `UploadReceipt`, экспорт `filepicker_list_with_rbac`, детализация атрибуции ошибок в `files_dst_check_invariants`, дозаполнение переходов в `03-files-and-quarantine.md`).
- Финальная регрессия: `./scripts/check` (`103/103` тестов passed, 0 lint warnings, W1 + W2.1 + W2.2 + W3 + W4 + W5 100-seed baseline match), `git diff --check` OK. Волна **W5** переведена в `ARCHIVED`.

## 2026-12-30 · Интеграция и архивация W6 (редакторы, фильтры, мультимедиа, банк контента, H5P, xAPI и Content/UI DST)

- База `3774447`. `PLAN_GATE` W6 (`docs/WAVE6_PLAN.md`) пройден с вердиктом `PASS` (`Gemini Helium High`, `revise_count: 1`).
- Создана декларативная спецификация `docs/domain/workflows/04-content-and-h5p.md` (`Draft → Published → Archived` + ортогональный `preview_open: bool`, `form_spec`, `element_dependencies`).
- Реализованы и интегрированы 3 трека (`W6-A → W6-B → W6-C`):
  - **W6-A** (`src/content/{types,editor,filters,contentbank,h5p_xapi}.blood`, `tests/content/content_tests.blood`): allowlist XSS-очистка (`sanitize_markup`), конвейер `sanitize_markup → apply_filters`, `resolve_media` с `lms.files.can_download_file`, `@@PLUGINFILE@@` в `context_id` + `validate_filename`, `ContentStore` (`StaleVersion`, `ArchivedImmutable`, ACL включая non-owner `Teacher` denial, повторная проверка `Clean` ссылок), H5P (`Clean` `contenthash`, `H5pDowngradeBlocked`, идемпотентность/конфликт), xAPI (`Published` + non-`Guest`, `version_snapshot`, дедупликация + `XapiConflict`), 12/12 тестов RED → GREEN.
  - **W6-B** (`src/ui/content_view.blood`, `tests/ui/content_ui_tests.blood`, `namespace lms.ui.content`): чистый нативный `pkg/ui` MVU-экран со стабильными ключами `wf_w6_*`, ортогональный `preview_open`, `Archived` иммутабелен, `empty`/`error`, `Reduced`/`Instant`, клавиатура/фокус/`a11y`, `d2 == d1` на redraw, 4/4 headless Level 1 тестов RED → GREEN.
  - **W6-C** (`src/dst/content_sim.blood`, `tests/dst/content_sim_tests.blood`): нативный Content/UI DST поверх реальных `lms.content.*` + `lms.ui.content.*` и `ui.Scene.open`, 7 fault-маркеров, 7 шаговых инвариантов, канонический JSONL `w6-jsonl-1` (`std.json.Writer`), RED → GREEN с `blood test --replay 'bt1_71_...'`, 100 seeds × 2 прогона (`100` уникальных дайджестов, `docs/evidence/w6-replay.tsv`).
- Независимый `DA_GATE` (`Gemini Helium High`) выдал **`PASS`** (0 CRITICAL, 0 HIGH; 1 hardening `MEDIUM` по проверке `context_id` в `require_clean_file` для `linked_file_ids`/H5P и 6 advisory `LOW` зафиксированы как follow-up до W12/W14.5).
- Финальная регрессия: `./scripts/check` (`123/123` тестов passed, 0 lint warnings, W1 + W2.1 + W2.2 + W3 + W4 + W5 + W6 100-seed baseline match), `git diff --check` OK. Волна **W6** переведена в `ARCHIVED`.

## 2026-12-30 — Workflow Update (`v1.3.0`)
- Обновлён workflow до `v1.3.0` (`WORKFLOW_TEMPLATE.md`, `workflows/`, 16 upstream `skills/` включая `actor-workflow-da`, `ui-workflow-qa` и `GENERAL_SPEED_CHECKLIST.md`, `AGENTS.md`).

## 2026-12-31 · Интеграция и архивация W7 (категории, курсы, секции, форматы, customfield, группы/группировки, когорты, теги, избранное и Courses/UI DST)

- База `217341d`. `PLAN_GATE` W7 (`docs/WAVE7_PLAN.md`, `docs/domain/workflows/05-courses-and-groups.md`) пройден с вердиктом `PASS` (`Gemini Helium High`, `revise_count: 2`, CAR-1..CAR-6 закрыты).
- Реализованы и интегрированы 3 трека (`W7-A → W7-B → W7-C`):
  - **W7-A** (`src/courses/{types,categories,courses_sections,customfields,groups_cohorts,tags_favourites}.blood`, `tests/courses/courses_tests.blood`): категории (`MAX_CATEGORY_DEPTH=60`, защита от циклов, вложенный `visibleold`, перенос когорт при `delete_category`), курсы (`shortname`/`idnumber` уникальность, 2-фазное удаление `deletioninprogress` с защитой от каскадов категорий), секции (`SectionZeroImmutable`, оптимистичный `cacherev`, непрерывность `0..N-1`, отслеживание `course.marker`), 4 формата (`format_*`), 6 типов `customfield` + `customfield_shared`/`locked`/`unique_value`, группы (`GroupVisibility`), группировки (`CrossCourseMismatch`), когорты (`System`/`Category`), нормализация тегов (`TagAreaDisabled`), изолированное избранное, 20/20 тестов RED → GREEN.
  - **W7-B** (`src/ui/courses_view.blood`, `tests/ui/courses_ui_tests.blood`, `namespace lms.ui.courses`): чистый нативный `pkg/ui` MVU-экран со стабильными ключами `wf_w7_*` и `CourseUiPerms` (0 `bool_param_flag`), полная матрица `UI_ACTIONS` (`Empty`/`Active`/`Hidden`/`DeletionPending` × роли × `section == 0 / > 0`), изоляция `Hidden` курса и cross-user `Favourite` в `draw()`, `RTL`, `Reduced`/`Instant`, клавиатура/фокус/`a11y`, `d2 == d1` на redraw, 6/6 headless Level 1 тестов RED → GREEN.
  - **W7-C** (`src/dst/courses_sim.blood`, `tests/dst/courses_sim_tests.blood`): нативный Courses/UI DST поверх реальных `lms.courses.*` + `lms.ui.courses.*` и `ui.Scene.open`, 7 fault-маркеров, 7 шаговых инвариантов, канонический JSONL `w7-jsonl-1` (`std.json.Writer`), RED → GREEN с `blood test --replay 'bt1_71_...'`, 100 seeds × 2 прогона (`100` уникальных дайджестов, `docs/evidence/w7-replay.tsv`).
- Независимый `DA_GATE` (`Gemini Helium High`): после устранения 2 `MEDIUM` и 5 `LOW` замечаний (`FIX_PLAN`, `revise_count: 3`) выдал чистый **`PASS`** (`final_items: []` — 0 CRITICAL/HIGH/MEDIUM/LOW).
- Финальная регрессия: `./scripts/check` (`153/153` тестов passed, `failed=0 skipped=0 refused=0`, 0 lint warnings, 8 эталонов DST W1–W7 baseline match), `git diff --check` OK. Волна **W7** переведена в `ARCHIVED`.


## 2026-12-31 · Интеграция и архивация W8 (способы записи, синхронизация, сроки, роли, платежи/шлюзы и Enrolment/Payment/UI DST)

- База `6d945a1` (пре-трековый коммит `a8bbede`). Обновлена матрица моделей в `AGENTS.md` и `RISK_REGISTER.md` (R4) на `Gemini Helium (High)` для всей делегированной работы (`W8+`).
- `PLAN_GATE` W8 (`docs/WAVE8_PLAN.md`, `docs/domain/workflows/06-enrolment-and-payments.md`) пройден с вердиктом `PASS` (`Gemini Helium (High)`, `revise_count: 1`, закрыты все 9 замечаний CAR). В `src/auth/rbac.blood` добавлены `RbacStore.revoke_user_roles_in_context` и `RbacStore.has_role_assignment`.
- Реализованы и интегрированы строго последовательно 3 трека (`W8-A → W8-B → W8-C`):
  - **W8-A** (`src/enrol/{types,core_enrol,queries,methods,payments}.blood`, `tests/enrol/enrol_tests.blood`, `namespace lms.enrol`, сохранён нетронутым `src/enrollment/enrollment.blood` W1): разделение активности и наличия пары `(enrolid, userid)`, запрет/фильтрация `SITEID=1`, независимость нескольких экземпляров `enrol` на курсе, запрет второго `Manual`, все 13 методов (`Manual`, `r#Self` `customint3`/`customint5`/group key/welcome, `Guest`, `Cohort`, `Category`, `Meta` без циклов, `Fee`, `Paypal` `EnrolPaypalTx`, `Database` `db_get_query()` `?`/`$1` + валидация идентификаторов + отказ `dbsybasequoting`, `Flatfile`, `Ldap`, `ImsEnterprise`, `Lti`), кэш `enrol_get_enrolment_end` (`has_valid_until`, границы `timestart`/`timeend`/`deletioninprogress`/`user.status`), `EnrolRoleLink`/`EnrolGroupLink` и частичная/финальная очистка `unenrol_user`, платежи (`payment_accounts`/`payment_gateways`/`payments`/`paygw_paypal`) с независимой уникальностью `(gateway, idempotency_key)`/`(gateway, external_tx_id)`, отменой и `refund_payment` (`Suspended` целевой строки с сохранением sibling), 9/9 тестов RED → GREEN.
  - **W8-B** (`src/ui/enrol_view.blood`, `tests/ui/enrol_ui_tests.blood`, `namespace lms.ui.enrol`): чистый нативный `pkg/ui` MVU-экран со стабильными ключами `wf_w8_*` и `EnrolUiPerms` (0 `bool_param_flag`), полная матрица `UI_ACTIONS` (`NotEnrolled`/`PaymentPending`/`Active`/`Suspended`/`Expired` × роли × флаги × `SITEID`/`Hidden`/`DeletionPending`), секции самозаписи (+ read-only `guest`), списка участников и статуса платежа со строгой изоляцией доступа, `DoubleActivateGuard` с безусловным сбросом `in_flight`, RTL/motion/клавиатура/мышь/`a11y`, `d2 == d1` на redraw, 7/7 headless Level 1 тестов RED → GREEN.
  - **W8-C** (`src/dst/enrol_sim.blood`, `tests/dst/enrol_sim_tests.blood`): нативный Enrolment/Payment/UI DST поверх реальных `lms.enrol.*` + `lms.ui.enrol.*` и `ui.Scene.open`, 7 fault-маркеров, 7 шаговых инвариантов (с реальной порчей состояния/запроса/кэша/пары во всех проверках), канонический JSONL `w8-jsonl-1` (`std.json.Writer`), RED → GREEN с `blood test --replay 'bt1_69_...'`, 100 seeds × 2 прогона (`100` уникальных дайджестов, `docs/evidence/w8-replay.tsv`).
- Независимый `DA_GATE` (`Gemini Helium (High)`, отдельная сессия): после устранения 3 `MEDIUM` и 8 `LOW` замечаний (`FIX_PLAN`, `revise_count: 2`: атомарность при ошибках, сохранность `flatfile_queue`, изоляция `subject_user_id` не-владельца `Teacher`, `has_valid_until`, `sync_meta` `deletioninprogress`, `Failed` для коллидирующего `Pending`, конфликт `external_tx_id` / `EnrolPaypalTx` refund, LTI context / group course check, `preserved_external`, реальная порча в `enrol_sim_tests.blood`, `process_expirations` в DST и проверка RBAC cleanup) выдал чистый **`PASS`** (`final_items: []` — 0 CRITICAL/HIGH/MEDIUM/LOW).
- Закрыты `R2` и `R7` для `lms.enrol` (W8), расширен `R12` на headless W8. Финальная регрессия: `./scripts/check` (`173/173` тестов passed, `failed=0 skipped=0 refused=0`, 0 lint warnings, 9 эталонов DST W1–W8 baseline match), `git diff --check` OK. Волна **W8** переведена в `ARCHIVED`.
