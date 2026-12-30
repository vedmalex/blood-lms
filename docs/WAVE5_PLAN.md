---
workflow_state:
  workflow: wave-coding
  version: "1.0.0"
  state: ARCHIVED
  gate_verdict: { verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, revision: "W5" }
  revise_count: 1
  updated_at: "2026-12-30T22:36:00+03:00"
---

# W5. Файловые области, черновики, подбор файлов, репозитории, антивирус/карантин, MIME/лицензии, портфолио и UI/DST

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium High`, 0 CRITICAL/HIGH/MEDIUM). Базовая ревизия: `7c58ba5` (после архивации W4 и фиксации паритетов W1–W4).
- **Scope** — волна W5 (in-memory/contract слой + нативный `pkg/ui` + File/UI DST) на **Blood `0.0.28`** по [CORE_PLAN.md](CORE_PLAN.md), [SPEC.md](SPEC.md), [DST_PROTOCOL.md](DST_PROTOCOL.md), [blood-ui](../skills/blood-ui/SKILL.md), [blood-ui-testing](../skills/blood-ui-testing/SKILL.md) и [ui-workflow-qa](../skills/ui-workflow-qa/SKILL.md):
  - **Доменный слой (`src/files/`, namespace `lms.files`):**
    - **Детерминированные швы:** все операции принимают явные виртуальные часы (`now: i64`) и детерминированный `next_id` / `contenthash`, без wall-clock и недетерминированного `.Random`.
    - **Файловые области и content-addressed хранилище (`storage.blood`):**
      - модель `FileArea { context_id, component, filearea, itemid }` и `StoredFile` (логические поля XMLDB `files`: `id`, `contenthash`, `pathnamehash`, `contextid`, `component`, `filearea`, `itemid`, `filepath`, `filename`, `userid`, `filesize`, `mimetype`, `status`, `license`, `timecreated`, `timemodified`);
      - **хеширование W5:** `contenthash = blake3(content)` и `pathnamehash = blake3("/<contextid>/<component>/<filearea>/<itemid>/<filepath><filename>")` (контрактная замена W5; при подключении live `mdl_files` в PG17/SQLite добавляется слой `SHA-1 CHAR(40)`);
      - **content-addressed дедупликация и `refcount`:** два владельца с одинаковым `contenthash` разделяют один blob (`refcount`); `delete_file(file_id, actor_id, is_admin)` проверяет полномочия (**только владелец `file.userid == actor_id` или `Admin`**, иначе `FileError.AccessDenied`), уменьшает `refcount` и **никогда не удаляет общий blob**, пока `refcount > 0`;
      - **защита путей:** нормализация и отклонение path traversal (`..`, `\`, нулевой байт, пустое имя).
    - **Черновики, передача и публикация (`drafts.blood`):**
      - `upload_draft`: при обрыве передачи (`interrupted_upload`) частичный буфер **не публикуется** и даёт **0 вклада в `refcount`**; завершённый черновик увеличивает `refcount` на 1; повтор `upload_draft` с тем же `upload_id` и **идентичными** `(userid, contenthash, filename)` идемпотентен, а с другими данными/владельцем → fail-closed `FileError.UploadConflict`;
      - `publish_draft`: **перемещает** черновик в целевую область (без изменения `refcount`, черновик удаляется); допускается **только** при `ScanStatus.Clean`.
    - **Антивирус и карантин (`antivirus.blood`):**
      - статусы `ScanStatus` (`Unscanned`, `Clean`, `Quarantined(reason)`, `ScanError(reason)`);
      - fail-closed правило: `download_file`, `publish_draft`, `convert_document` и `export_portfolio` для `Unscanned`, `Quarantined` или `ScanError` **запрещены** (`FileError.Quarantined` / `FileError.UnscannedFileBlocked` / `FileError.ScanFailed`);
      - `release_from_quarantine(file_id, admin_id, reason, now)` (API-only, требует `Admin`): переводит файл из `Quarantined` строго в **`Unscanned`** (для обязательного повторного сканирования, никогда напрямую в `Clean`) и сохраняет запись аудита (`actor_id`, `now`, `reason`, `prev_verdict`);
      - `purge_quarantined(file_id, admin_id)` (требует `Admin`): окончательно удаляет карантинный файл и уменьшает `refcount`.
    - **MIME, лицензии, подбор файлов (`filepicker`), репозитории, преобразование и портфолио (`services.blood`):**
      - `detect_mime(filename, bytes)`: определяет MIME по расширению и magic bytes; fail-closed `FileError.MimeMismatch` при несовпадении опасных сигнатур (`MZ`/PE, `\x7fELF`, `#!/`, `<?php`, `<script`) с безопасным расширением (`pdf`/`png`/`txt`);
      - `validate_license(code)`: принимает только канонические коды Moodle (`allrightsreserved`, `cc`, `cc-by`, `cc-by-sa`, `cc-nc`, `public`, `unknown`), иначе fail-closed `FileError.InvalidLicense`;
      - `filepicker` и репозитории (`RepositoryKind`: `Upload`, `Recent`, `ServerFiles`, `Url`, `PrivateFiles`): подбор и листинг доступных файлов с проверкой прав контекста;
      - `convert_document` (`DocumentConverter`: `DocxToPdf`, `TxtToPdf`): проверяет `ScanStatus.Clean` и `can_download` **до** обращения к кэшу по `contenthash`, и инвалидирует/не отдаёт кэшированный артефакт после удаления исходного blob (`refcount == 0`);
      - `export_portfolio`: проверяет `ScanStatus.Clean` и право `CAP_FILES_DOWNLOAD` через `lms.auth.RbacStore.has_capability(rbac, users, userid, cap, context_id)`.
  - **Декларативный UI-воркфлоу (`docs/domain/workflows/03-files-and-quarantine.md`):**
    - state-machine `Empty → DraftUploading → Scanning → CleanReady | Quarantined | ScanError`, `form_spec` и `element_dependencies`.
  - **Нативный `pkg/ui` MVU-экран (`src/ui/files_view.blood`, `tests/ui/files_ui_tests.blood`, `namespace lms.ui.files`):**
    - чистый `draw` + `on` под `ui.Scene.input_with` со стабильными 8 ключами действий + `KEY_ROOT`:
      `wf_w5_root`, `wf_w5_upload_draft`, `wf_w5_scan_file`, `wf_w5_publish_draft`, `wf_w5_download_file`, `wf_w5_delete_file`, `wf_w5_quarantine_purge`, `wf_w5_portfolio_export`, `wf_w5_convert_pdf` (`release_from_quarantine` — API-only);
    - Level 1 headless тесты (`ui.Scene.open`, `ui.FakeShell`, `ui.OutlineText`, `UI_ACTIONS` gate, клавиатура/фокус, `a11y_name`/`a11y_role`, стабильность redraw `d2 == d1`).
  - **Нативный File/UI DST (`src/dst/files_sim.blood`, `tests/dst/files_sim_tests.blood`):**
    - реальные вызовы `lms.files.*` и `lms.ui.files.*` (включая `ui.Scene.open`, без копирования SUT!).
- **Out of scope (явный перенос; W5 реализует in-memory/contract слой и не меняет `docs/migration/coverage.tsv` — все строки остаются `blocked`):**
  - 4 external services W5 (`core_files_delete_draft_files`, `core_files_get_files`, `core_files_get_unused_draft_itemid`, `core_files_upload`) — **W12**.
  - 27 конкретных плагинов W5 (`21 repository_*`, включая `repository_googledocs`, `repository_onedrive`, `repository_dropbox`, `repository_s3`, `repository_filesystem`; `3 portfolio_*`; `2 fileconverter_*`, включая `fileconverter_googledrive`, `fileconverter_unoconv`; `1 antivirus_clamav`), таблица `repository_onedrive_access`, 3 фоновые задачи (`repository_dropbox`, `repository_filesystem`, `repository_onedrive`), 24 capability `repository/*:view`, 64 upstream-теста W5 и release-notes (`MDL-87822`, `MDL-87426`, `MDL-87425`), а также `SHA-1 CHAR(40)` и `moodledata/filedir` на PG17/SQLite — **W17–W18**.
  - Реальные устройства (`ui.app`, системный file picker, IME, screen reader) — границы headless (`blood-ui-testing`).
- **Model matrix** — по [AGENTS.md](../AGENTS.md) (`repo`): координатор/планирование — текущая сессия; реализация — `Gemini Neon (High)`; DA/LV — `Gemini Helium (High)`.
- **Risks:** `R11` (файлы и побочные эффекты), `R12` (headless W1–W5), `R13`/`R14` остаются открыты; `R16` (`bcrypt`) W5 не затрагивает.

## Контракт доступа к данным и плагинам (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`).
- **СУБД:** W5 реализует in-memory/contract слой (`src/files/`), схему БД Moodle не меняет; логические поля `files` соответствуют XMLDB `5.3.2+` (с контрактной заменой `SHA-1` → `BLAKE3` до live-слоя PG17/SQLite).
- **Состав и версии плагинов:** ядро `files` + `filepicker`, контракты `antivirus`, `repository`, `fileconverter`, `portfolio` (реальные внешние плагины `2026100500` перенесены в W17–W18).
- **Покрываемые операции:** `upload_draft` (обрыв + идемпотентный повтор + конфликт), `scan_file` (`Clean`/`Quarantined`/`ScanError`), `release_from_quarantine` (→ `Unscanned` + аудит), `purge_quarantined`, `publish_draft` (move), `download_file`, `delete_file` (ACL + `refcount`), `detect_mime`, `validate_license`, `filepicker`, `convert_document` (с ACL + инвалидацией кэша), `export_portfolio`, UI-переходы `wf_w5_*`.

## Матрица `UI_ACTIONS` (`03-files-and-quarantine`, `default_unlisted_roles: read_only_or_hidden`)

Полное разбиение 8 ключей действий (`upload_draft`, `scan_file`, `publish_draft`, `download_file`, `delete_file`, `quarantine_purge`, `portfolio_export`, `convert_pdf`):

| Состояние файла | Роль | `required_actions` | `forbidden_actions` |
|---|---|---|---|
| `Empty` | `Admin` / `Teacher` / `Student` | `wf_w5_upload_draft` | `wf_w5_scan_file`, `wf_w5_publish_draft`, `wf_w5_download_file`, `wf_w5_delete_file`, `wf_w5_quarantine_purge`, `wf_w5_portfolio_export`, `wf_w5_convert_pdf` |
| `Empty` | `Guest` / `NonOwner` | — | все 8 `wf_w5_*` |
| `DraftUploading` / `Scanning` | `Admin` / `Teacher` / `Student` (владелец) | `wf_w5_scan_file`, `wf_w5_delete_file` | `wf_w5_upload_draft`, `wf_w5_publish_draft`, `wf_w5_download_file`, `wf_w5_quarantine_purge`, `wf_w5_portfolio_export`, `wf_w5_convert_pdf` |
| `DraftUploading` / `Scanning` | `Guest` / `NonOwner` | — | все 8 `wf_w5_*` |
| `CleanReady` | `Admin` / `Teacher` / `Student` (владелец) | `wf_w5_publish_draft` (when draft), `wf_w5_download_file`, `wf_w5_delete_file`, `wf_w5_portfolio_export`, `wf_w5_convert_pdf` | `wf_w5_upload_draft`, `wf_w5_scan_file`, `wf_w5_quarantine_purge` |
| `CleanReady` | `NonOwner` (без права) / `Guest` | — | все 8 `wf_w5_*` |
| `Quarantined` | `Admin` | `wf_w5_quarantine_purge` | `wf_w5_upload_draft`, `wf_w5_scan_file`, `wf_w5_publish_draft`, `wf_w5_download_file`, `wf_w5_delete_file`, `wf_w5_portfolio_export`, `wf_w5_convert_pdf` |
| `Quarantined` | `Teacher` / `Student` / `NonOwner` / `Guest` | — | все 8 `wf_w5_*` |
| `ScanError` | `Admin` | `wf_w5_scan_file`, `wf_w5_quarantine_purge` | `wf_w5_upload_draft`, `wf_w5_publish_draft`, `wf_w5_download_file`, `wf_w5_delete_file`, `wf_w5_portfolio_export`, `wf_w5_convert_pdf` |
| `ScanError` | `Teacher` / `Student` (владелец) | `wf_w5_scan_file`, `wf_w5_delete_file` | `wf_w5_upload_draft`, `wf_w5_publish_draft`, `wf_w5_download_file`, `wf_w5_quarantine_purge`, `wf_w5_portfolio_export`, `wf_w5_convert_pdf` |
| `ScanError` | `NonOwner` / `Guest` | — | все 8 `wf_w5_*` |

## Спецификация File/UI DST W5 (`w5-jsonl-1`)

- Обязательные поля по [DST_PROTOCOL.md](DST_PROTOCOL.md) (отсортированные ключи на всех уровнях через `std.json.Writer`, без wall-clock и `0x...`):
  - `header`: `actor_budget`, `blood_version: "0.0.28"`, `fixture_hash`, `fonts`, `format_version: "w5-jsonl-1"`, `locale`, `moodle_version: "2026100502.02"`, `motion`, `profile: "files-ui"`, `record: "header"`, `revision`, `scale`, `scenario`, `seed`, `step_budget`, `theme`, `viewport_h`, `viewport_w`.
  - `step`: `a11y_name`, `a11y_role`, `action`, `action_enabled`, `action_visible`, `actor`, `delivery_order`, `fault`, `focus_after`, `focus_before`, `input` (`{key, msg, role}`), `input_kind`, `invariants`, `key_path`, `observed`, `record: "step"`, `state` (`{blobs, files, quarantined, refcount_sum, screen}`), `step`, `vtime`.
  - `summary`: `expected`, `faults_hit` (все 7 маркеров: `upload_interrupted`, `upload_retry_idempotent`, `unscanned_download_blocked`, `quarantined_file_blocked`, `shared_blob_delete_preserves_other_owner`, `path_traversal_rejected`, `unauthorized_download_denied`), `first_divergence`, `observed`, `record: "summary"`, `replay_cmd: "DST_MODE=w5 DST_SEED=<seed> ./scripts/dst"`, `seed`, `state_digest`, `status`, `steps`, `vtime`.
- **Именованные шаговые инварианты (`step.invariants`):** `no_unscanned_access`, `no_quarantined_access`, `shared_blob_refcount_exact`, `interrupted_upload_uncommitted`, `path_traversal_blocked`, `download_permission_enforced`, `upload_retry_no_duplicate`.
- `ScanError`, `mime_mismatch` и `convert_blocked` обязательно покрываются в unit-тестах (`tests/files/**`) и headless UI тестах (`tests/ui/files_ui_tests.blood`).
- 100-seed sweep (`seed 1..100` × 2 прогона) обязан дать 100 побайтно идентичных пар и ≥90 уникальных дайджестов; эталон `docs/evidence/w5-replay.tsv` (`seed\tdigest`) фиксируется координатором после `DA_GATE PASS`.

## Порядок треков (строго последовательно `W5-A → W5-B → W5-C`)

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `main.blood`, `scripts/check`, `docs/WAVE5_PLAN.md`, `docs/CORE_PLAN.md`, `docs/MIGRATION.md`, `docs/domain/workflows/{ENTITIES,GUARDS,UI_ACTIONS,03-files-and-quarantine}.md`, `docs/evidence/w5-replay.tsv`, `DEVLOG.md`, `RISK_REGISTER.md` | Декларативный workflow W5, интеграция `DST_MODE=w5` / `w5-sweep` в `main.blood`, сверка `docs/evidence/w5-replay.tsv` в `scripts/check`, полная регрессия W1–W5, коммиты. |
| W5-A | `src/files/**`, `tests/files/**` | Реализовать `lms.files` (content-addressed хранилище с `refcount` и ACL на `delete_file`, path traversal, черновики с обрывом/повтором/конфликтом/move, антивирус/карантин/`ScanError`/`release_from_quarantine -> Unscanned` + аудит, MIME mismatch, лицензии, `filepicker`/репозитории, конвертер с ACL + инвалидацией кэша, портфолио через `lms.auth.RbacStore.has_capability`) + unit-тесты (RED → GREEN). |
| W5-B | `src/ui/files_view.blood`, `tests/ui/files_ui_tests.blood` | После W5-A реализовать нативный `pkg/ui` MVU-экран W5 (`namespace lms.ui.files`, ключи `wf_w5_*`) поверх `lms.files.*` + headless Level 1 тесты (`ui.Scene.open`, `UI_ACTIONS` gate для всех ролей и состояний вкл. `ScanError`, клавиатура/фокус, `a11y_name`/`a11y_role`, `d2 == d1` на redraw, RED → GREEN). Не трогать `app.blood` и `auth_view.blood`. |
| W5-C | `src/dst/files_sim.blood`, `tests/dst/files_sim_tests.blood` | После W5-B реализовать нативный File/UI DST W5 поверх реальных `lms.files.*` и `lms.ui.files.*`, все 7 fault-маркеров и 7 инвариантов, канонический JSONL `w5-jsonl-1` (`std.json.Writer`), параметризованный `(seed: u64)` тест + RED → GREEN с `blood test --replay bt1_...`, 100-seed sweep в `$TMPDIR`. Не трогать остальные `src/dst/*`. |

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint` 0 warnings, `blood test --engine native` с жёстким `awk` `executed>0 && passed==executed && failed=0 && skipped=0 && refused=0`, `blood build -o build/dst`), сверка W1, W2.1, W2.2, W3, W4 и W5 baseline, проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Доменные и headless UI тесты (`tests/files/**`, `tests/ui/files_ui_tests.blood`):** RED → GREEN для всех требований W5-A и W5-B (обрыв передачи `refcount==0`, идемпотентный повтор + `UploadConflict`, удаление общей копии без потери другого владельца, ACL на `delete_file`, блокировка `Unscanned`/`Quarantined`/`ScanError`, `release_from_quarantine -> Unscanned` + аудит, `mime_mismatch`, `convert_document` ACL + инвалидация кэша, `filepicker`/портфолио, `ui.Scene.open` + клавиатура/фокус/`a11y`/`d2 == d1`).
3. **Нативный DST W5 (`tests/dst/files_sim_tests.blood`):** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением JSONL и ≥90 уникальными дайджестами, достижение всех 7 fault-маркеров и 7 инвариантов, реальные вызовы `lms.files.*` / `lms.ui.files.*`, явный `RED → GREEN` и воспроизведение `bt1_...` через `blood test --replay <TOKEN>`.
4. **Независимый `DA_GATE` (`Gemini Helium High`):** проверка реализации, тестов, `git diff`, локальных ссылок, DST и `RED → GREEN`; все замечания (включая `LOW`, Rule 2) исправляются до `PASS` либо фиксируются как follow-up.
