---
workflow_state:
  workflow: wave-coding
  version: "1.0.0"
  state: ARCHIVED
  gate_verdict: { verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, revision: "W6" }
  revise_count: 1
  updated_at: "2026-12-30T23:22:00+03:00"
---

# W6. Редакторы, фильтры, мультимедиа, банк контента, H5P, xAPI и UI/DST

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium High`, 0 CRITICAL/HIGH). Базовая ревизия: `3774447` (после архивации W5 и фиксации паритетов W1–W5).
- **Scope** — волна W6 (in-memory/contract слой + нативный `pkg/ui` + Content/UI DST) на **Blood `0.0.28`** по [CORE_PLAN.md](CORE_PLAN.md), [SPEC.md](SPEC.md), [DST_PROTOCOL.md](DST_PROTOCOL.md), [blood-ui](../skills/blood-ui/SKILL.md), [blood-ui-testing](../skills/blood-ui-testing/SKILL.md) и [ui-workflow-qa](../skills/ui-workflow-qa/SKILL.md):
  - **Доменный слой (`src/content/`, namespace `lms.content`):**
    - **Детерминированные швы:** все операции принимают явные виртуальные часы (`now: i64`) и детерминированный `next_id`, без wall-clock и недетерминированного `.Random`.
    - **Редакторы и очистка разметки (`editor.blood`):**
      - `sanitize_markup(raw_html: str) -> str`: строгий **allowlist** тегов (`<p>`, `<b>`, `<i>`, `<a>`, `<img>`, `<ul>`, `<li>`) и безопасных атрибутов (`href`/`src`/`alt` со схемами `https:`, `http:`, `@@PLUGINFILE@@/`) с регистронезависимым парсингом; все прочие теги (`<script>`, `<iframe>`, `<svg>`, `<object>`, `<embed>`, `<style>` и т.д.), обработчики `on*=`, схемы `javascript:`/`vbscript:`/`data:` (включая HTML-сущности вроде `&#106;avascript:`) и незакрытые опасные теги удаляются/отклоняются;
      - разрешение встроенных ссылок `@@PLUGINFILE@@/<filename>` строго в заданном `context_id` после предварительной проверки `lms.files.validate_filename` против path traversal (`..`, `/`, `\`, `\0`) и проверки `ScanStatus.Clean` в `lms.files.FileStore` (иначе `ContentError.BrokenOrUnsafeFileLink`).
    - **Фильтры и мультимедиа (`filters.blood`):**
      - конвейер строго в порядке **`sanitize_markup → apply_filters`** (фильтры `Multilang`, `AutoLink`, `MathJax`, `MediaPlayer` применяются только к очищенной разметке и не вставляют неэкранированный пользовательский ввод) по контексту и локали (`lms.ui_model.Locale`);
      - `resolve_media(file_id, file_store, rbac, users, actor_id, is_admin)` — переиспользует `lms.files.can_download_file` и `ScanStatus.Clean`, возвращая дескриптор воспроизведения только для разрешённых `Clean` медиафайлов (`audio/*`, `video/*`, `application/pdf`, `image/*`).
    - **Банк контента (`contentbank.blood`):**
      - `ContentItem { id, context_id, owner_id, title, body_sanitized, linked_file_ids, version: u64, status: ContentStatus (Draft | Published | Archived), timecreated, timemodified }`;
      - **ACL и иммутабельность `Archived` в домене:** все мутации (`save_item`, `publish_item`, `archive_item`) принимают `(actor_id: i64, actor_role: lms.ui_model.Role)` — доступ только для `Admin`, `Teacher` (или владельца с ролью `Admin`/`Teacher`; для `Student`/`Guest` → `ContentError.AccessDenied`); при `status == Archived` любые мутации (`save_item`, `publish_item`, `archive_item`) возвращают fail-closed `ContentError.ArchivedImmutable`;
      - **защита от позднего сохранения (optimistic concurrency):** `save_item(item_id, expected_version, new_body, linked_file_ids, actor_id, actor_role, file_store, now)` при `expected_version != item.version` возвращает fail-closed `ContentError.StaleVersion` без мутации; при любом отсутствующем/не-`Clean` файле в `linked_file_ids` (включая повторную валидацию при `publish_item`/чтении) → `ContentError.BrokenOrUnsafeFileLink`.
    - **H5P-пакеты и xAPI (`h5p_xapi.blood`):**
      - `H5pPackage { id, content_item_id, library_name, major_version, minor_version, patch_version, contenthash, enabled }` — `register_h5p`/`upgrade_h5p` принимают `actor_role` (`Admin`/`Teacher` only, иначе `AccessDenied`), извлекают `contenthash` строго из проверенного `Clean` `StoredFile` в `FileStore`, и соблюдают монотонность версий: `new < old` → `ContentError.H5pDowngradeBlocked`; `new == old` с тем же `contenthash` → идемпотентный no-op, с другим `contenthash` → `ContentError.H5pVersionConflict`;
      - `XapiStatement { statement_id, actor_id, verb, object_id, result_score, version_snapshot, timestamp }` — `record_xapi_statement` требует `item.status == Published` и `actor_role != Guest` (иначе `AccessDenied`/`InvalidState`), привязывает `version_snapshot` к `item.version`, дедуплицирует по `statement_id` (совпадающие поля → идемпотентно; расхождение полей или `version_snapshot` → fail-closed `ContentError.XapiConflict`).
  - **Декларативный UI-воркфлоу (`docs/domain/workflows/04-content-and-h5p.md`):**
    - state-machine поверх `ContentStatus` (`Draft → Published → Archived`) + ортогональный флаг `preview_open: bool` (исключает утечку `wf_w6_publish` из `Archived` или `Published`!), `form_spec` и `element_dependencies`.
  - **Нативный `pkg/ui` MVU-экран (`src/ui/content_view.blood`, `tests/ui/content_ui_tests.blood`, `namespace lms.ui.content`):**
    - чистый `draw` + `on` под `ui.Scene.input_with` со стабильными ключами `wf_w6_*`:
      `wf_w6_root`, `wf_w6_edit_save`, `wf_w6_preview_toggle`, `wf_w6_publish`, `wf_w6_archive`, `wf_w6_h5p_play`, `wf_w6_xapi_emit`, `wf_w6_filter_toggle`;
    - Level 1 headless тесты (`ui.Scene.open`, `ui.FakeShell`, `ui.OutlineText`, `UI_ACTIONS` gate для `Admin`/`Teacher`/`Student`/`Guest` + `preview_open`, состояния `empty`/`error`, `Reduced`/`Instant`, клавиатура/фокус, `a11y_name`/`a11y_role`, `d2 == d1` на redraw).
  - **Нативный Content/UI DST (`src/dst/content_sim.blood`, `tests/dst/content_sim_tests.blood`):**
    - реальные вызовы `lms.content.*` и `lms.ui.content.*` (включая `ui.Scene.open`, без копирования SUT!).
- **Out of scope (явный перенос; W6 реализует in-memory/contract слой и не меняет `docs/migration/coverage.tsv` — все строки остаются `blocked`):**
  - **21 external service W6** (`core_contentbank_*`, `core_filters_*`, `core_h5p_get_trusted_h5p_file`, `core_xapi_*`, `editor_tiny_*`, `media_videojs_*`, `tiny_*`) — **W12**.
  - **33 плагина W6** (`editor_tiny`, `editor_textarea`, `filter_*`, `contenttype_*`, `media_*`), **36 capabilities**, **1 subplugintype**, **1 таблица (`tiny_autosave`)**, live-таблицы `contentbank_content`/`h5p`/`xapi_states` в PG17/SQLite и upstream PHPUnit/Behat тесты — **W14.5 / W17–W18**.
  - Реальные устройства (`ui.app`, GPU, системный ввод/IME, screen reader) — границы headless (`blood-ui-testing`).
- **Model matrix** — по [AGENTS.md](../AGENTS.md) (`repo`): координатор/планирование — текущая сессия; реализация — `Gemini Neon (High)`; DA/LV — `Gemini Helium (High)`.
- **Risks:** `R11` (согласованность ссылок на файлы и событий xAPI), `R12` (headless W1–W6), `R13`/`R14` остаются открыты; `R16` (`bcrypt`) W6 не затрагивает.

## Контракт доступа к данным и плагинам (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`).
- **СУБД:** W6 реализует in-memory/contract слой (`src/content/`), схему БД Moodle не меняет; логические поля `contentbank_content`, `h5p`, `xapi_states` соответствуют XMLDB `5.3.2+`.
- **Состав и версии плагинов:** ядро `editor`, `filter`, `media`, `contentbank`, `h5p`, `xapi` (контракты; конкретные 33 плагина `2026100500` — W14.5/W17–W18).
- **Покрываемые операции:** `sanitize_markup` (allowlist), `apply_filters` (строго после `sanitize_markup`), `resolve_media` (с `lms.files.can_download_file`), `create_item`/`save_item` (optimistic concurrency + ACL + `ArchivedImmutable` + проверка `Clean` ссылок), `publish_item`/`archive_item`, `register_h5p`/`upgrade_h5p` (`Clean` `contenthash` + монотонность), `record_xapi_statement` (`Published` + non-`Guest` + дедупликация/`XapiConflict`), UI-переходы `wf_w6_*`.

## Матрица `UI_ACTIONS` (`04-content-and-h5p`, `default_unlisted_roles: read_only_or_hidden`)

`preview_open: bool` — ортогональный флаг отображения предпросмотра (не меняет `ContentStatus` и не открывает запрещённые мутации). Полное разбиение 7 ключей действий (`edit_save`, `preview_toggle`, `publish`, `archive`, `h5p_play`, `xapi_emit`, `filter_toggle`):

| `ContentStatus` | Роль | `required_actions` | `forbidden_actions` |
|---|---|---|---|
| `Draft` | `Admin` / `Teacher` | `wf_w6_edit_save` (when `!preview_open`), `wf_w6_preview_toggle`, `wf_w6_publish`, `wf_w6_h5p_play` (when `preview_open`), `wf_w6_filter_toggle` | `wf_w6_archive`, `wf_w6_xapi_emit` (+ `wf_w6_edit_save` when `preview_open`, `wf_w6_h5p_play` when `!preview_open`) |
| `Draft` | `Student` / `Guest` | — | все 7 `wf_w6_*` |
| `Published` | `Admin` / `Teacher` | `wf_w6_edit_save` (when `!preview_open`), `wf_w6_preview_toggle`, `wf_w6_archive`, `wf_w6_h5p_play`, `wf_w6_xapi_emit`, `wf_w6_filter_toggle` | `wf_w6_publish` (+ `wf_w6_edit_save` when `preview_open`) |
| `Published` | `Student` | `wf_w6_h5p_play`, `wf_w6_xapi_emit` | `wf_w6_edit_save`, `wf_w6_preview_toggle`, `wf_w6_publish`, `wf_w6_archive`, `wf_w6_filter_toggle` |
| `Published` | `Guest` | `wf_w6_h5p_play` | `wf_w6_edit_save`, `wf_w6_preview_toggle`, `wf_w6_publish`, `wf_w6_archive`, `wf_w6_xapi_emit`, `wf_w6_filter_toggle` |
| `Archived` | `Admin` | `wf_w6_preview_toggle` (read-only toggle `preview_open`, `Archived` остаётся неизменным!) | `wf_w6_edit_save`, `wf_w6_publish`, `wf_w6_archive`, `wf_w6_h5p_play`, `wf_w6_xapi_emit`, `wf_w6_filter_toggle` |
| `Archived` | `Teacher` / `Student` / `Guest` | — | все 7 `wf_w6_*` |

## Спецификация Content/UI DST W6 (`w6-jsonl-1`)

- Обязательные поля по [DST_PROTOCOL.md](DST_PROTOCOL.md) (отсортированные ключи на всех уровнях через `std.json.Writer`, без wall-clock и `0x...`):
  - `header`: `actor_budget`, `blood_version: "0.0.28"`, `fixture_hash`, `fonts`, `format_version: "w6-jsonl-1"`, `locale`, `moodle_version: "2026100502.02"`, `motion`, `profile: "content-ui"`, `record: "header"`, `revision`, `scale`, `scenario`, `seed`, `step_budget`, `theme`, `viewport_h`, `viewport_w`.
  - `step`: `a11y_name`, `a11y_role`, `action`, `action_enabled`, `action_visible`, `actor`, `delivery_order`, `fault`, `focus_after`, `focus_before`, `input` (`{key, msg, role}`), `input_kind`, `invariants`, `key_path`, `observed`, `record: "step"`, `state` (`{h5p_packages, items, preview_open, status, version, xapi_count}`), `step`, `vtime`.
  - `summary`: `expected`, `faults_hit` (все 7 маркеров: `stale_save_rejected`, `xss_markup_sanitized`, `unsafe_file_link_blocked`, `xapi_duplicate_idempotent`, `xapi_conflict_rejected`, `h5p_downgrade_blocked`, `unauthorized_edit_denied`), `first_divergence`, `observed`, `record: "summary"`, `replay_cmd: "DST_MODE=w6 DST_SEED=<seed> ./scripts/dst"`, `seed`, `state_digest`, `status`, `steps`, `vtime`.
- **Именованные шаговые инварианты (`step.invariants`):** `no_stale_overwrite`, `markup_always_sanitized`, `file_links_always_clean`, `xapi_no_duplicates`, `h5p_version_monotonic`, `role_edit_enforced`, `archived_immutable`.
- 100-seed sweep (`seed 1..100` × 2 прогона) обязан дать 100 побайтно идентичных пар и ≥90 уникальных дайджестов; эталон `docs/evidence/w6-replay.tsv` (`seed\tdigest`) фиксируется координатором после `DA_GATE PASS`.

## Порядок треков (строго последовательно `W6-A → W6-B → W6-C`)

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `main.blood`, `scripts/check`, `docs/WAVE6_PLAN.md`, `docs/CORE_PLAN.md`, `docs/MIGRATION.md`, `docs/domain/workflows/{ENTITIES,GUARDS,UI_ACTIONS,04-content-and-h5p}.md`, `docs/evidence/w6-replay.tsv`, `DEVLOG.md`, `RISK_REGISTER.md` | Декларативный workflow W6, интеграция `DST_MODE=w6` / `w6-sweep` в `main.blood`, сверка `docs/evidence/w6-replay.tsv` в `scripts/check`, полная регрессия W1–W6, коммиты. |
| W6-A | `src/content/**`, `tests/content/**` | Реализовать `lms.content` (allowlist XSS sanitization, `sanitize_markup → apply_filters`, `resolve_media` с `can_download_file`, `@@PLUGINFILE@@` в `context_id` + `validate_filename`, `contentbank` с `actor_role`, `StaleVersion`, `ArchivedImmutable`, повторной проверкой `Clean` ссылок, H5P с `Clean` `contenthash` и монотонностью, xAPI с `Published` + non-`Guest` + дедупликацией/`XapiConflict`) + unit-тесты (RED → GREEN). |
| W6-B | `src/ui/content_view.blood`, `tests/ui/content_ui_tests.blood` | После W6-A реализовать нативный `pkg/ui` MVU-экран W6 (`namespace lms.ui.content`, ключи `wf_w6_*`, ортогональный `preview_open`) поверх `lms.content.*` + headless Level 1 тесты (`ui.Scene.open`, полная матрица `UI_ACTIONS` × `preview_open`, состояния `empty`/`error`, `Reduced`/`Instant`, non-owner denial, клавиатура/фокус/`a11y`, `d2 == d1` на redraw, RED → GREEN). Не трогать остальные `src/ui/*`. |
| W6-C | `src/dst/content_sim.blood`, `tests/dst/content_sim_tests.blood` | После W6-B реализовать нативный Content/UI DST W6 поверх реальных `lms.content.*` и `lms.ui.content.*`, все 7 fault-маркеров и 7 инвариантов, канонический JSONL `w6-jsonl-1` (`std.json.Writer`), параметризованный `(seed: u64)` тест + RED → GREEN с `blood test --replay bt1_...`, 100-seed sweep в `$TMPDIR`. Не трогать остальные `src/dst/*`. |

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint` 0 warnings, `blood test --engine native` с жёстким `awk` `executed>0 && passed==executed && failed=0 && skipped=0 && refused=0`, `blood build -o build/dst`), сверка W1–W6 baseline, проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Доменные и headless UI тесты (`tests/content/**`, `tests/ui/content_ui_tests.blood`):** RED → GREEN для всех требований W6-A и W6-B (allowlist XSS sanitization, `sanitize_markup → apply_filters`, `resolve_media` ACL, `StaleVersion`, `BrokenOrUnsafeFileLink`, монотонность H5P, xAPI дедупликация + `XapiConflict`, `ArchivedImmutable`, состояния `empty`/`error`, `Reduced`/`Instant`, non-owner denial, `ui.Scene.open` + клавиатура/фокус/`a11y`/`d2 == d1`).
3. **Нативный DST W6 (`tests/dst/content_sim_tests.blood`):** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением JSONL и ≥90 уникальными дайджестами, достижение всех 7 fault-маркеров и 7 инвариантов, реальные вызовы `lms.content.*` / `lms.ui.content.*`, явный `RED → GREEN` и воспроизведение `bt1_...` через `blood test --replay <TOKEN>`.
4. **Независимый `DA_GATE` (`Gemini Helium High`):** проверка реализации, тестов, `git diff`, локальных ссылок, DST и `RED → GREEN`; все замечания (включая `LOW`, Rule 2) исправляются до `PASS` либо фиксируются как follow-up.
