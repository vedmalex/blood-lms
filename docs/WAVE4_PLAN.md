---
workflow_state:
  workflow: wave-coding
  version: "1.0.0"
  state: ARCHIVED
  gate_verdict: { verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, revision: "W4" }
  revise_count: 1
  updated_at: "2026-12-30T22:05:00+03:00"
---

# W4. Пользователи, аутентификация, роли/контексты, токены/CSRF, приватность и UI/DST

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium High`, 0 CRITICAL/HIGH; M1 и L4 закрыты при интеграции). Базовая ревизия: `1ec69c6` (после архивации W3 и фиксации паритетов W1–W3).
- **Scope** — волна W4 (in-memory/contract слой + нативный `pkg/ui` + UI/Auth DST) на **Blood `0.0.28`** по [CORE_PLAN.md](CORE_PLAN.md), [SPEC.md](SPEC.md), [DST_PROTOCOL.md](DST_PROTOCOL.md), [migration/FEATURES.md](migration/FEATURES.md), [blood-ui](../skills/blood-ui/SKILL.md), [blood-ui-testing](../skills/blood-ui-testing/SKILL.md) и [ui-workflow-qa](../skills/ui-workflow-qa/SKILL.md):
  - **Доменный слой (`src/auth/`, namespace `lms.auth`):**
    - **Детерминированные швы (обязательно для DST без копирования SUT):** все операции `lms.auth.*` принимают явные виртуальные часы (`now: i64`) и детерминированный генератор ID/токенов (`next_id`, `token_seed` / `TokenGen`), без wall-clock и недетерминированного `.Random`.
    - **Пользователи, профили и массовые операции (`users.blood`):** создание/редактирование профиля, статусы (`Active`, `Suspended`, `Deleted`), массовые операции (`BulkSuspend`, `BulkActivate`, `BulkDelete`) с пошаговой сводкой (`applied`, `skipped_deleted`, `failed`), запретом мутации `Deleted` и идемпотентностью повторного вызова.
    - **Аутентификация, пароли, вход/выход/восстановление (`auth.blood`):**
      - оборачивает существующий `lms.core.SessionContract` (без правки `src/core/**`), добавляя `sesskey` на сессию;
      - **Argon2id через `crypto.awslc`** (`provide { crypto.awslc.Sys, crypto.awslc.Live }`, запрет `crypto.Unaudited`): хеширование и верификация `$argon2id$...` с обязательным **upper cap** на untrusted `mem_kib` (≤ `65_536 KiB`) и `iterations` (≤ `4`, защита от DoS); в `tests/auth/` есть тест RFC 9106 (`65_536 KiB / t=3 / p=4`), а в 100-seed×2 DST W4-C используются ограниченные валидные по `check_argon2_args` параметры (`64 KiB / t=1 / p=1`);
      - **`bcrypt` (`$2y$`/`$2a$`):** валидация формата без падения + **строгий fail-closed отказ (`BcryptVerifierUnavailable`) при попытке логина** (никогда не возвращать `true` по одному формату; полная криптопроверка `bcrypt` вынесена в `Out of scope` и `RISK_REGISTER.md`);
      - вход (`login`, отказ для `Suspended`/`Deleted` и неверного пароля), выход (`logout`, немедленный отзыв сессии), восстановление пароля (`request_reset` → одноразовый токен с TTL → `complete_reset` с отзывом всех активных сессий).
    - **Иерархия контекстов и матрица `capabilities` (`rbac.blood`):**
      - дерево контекстов `System → Category → Course → Module` и `User`; защита от циклов и невалидного `parent_context_id` (fail-closed);
      - разрешения `Inherit`, `Allow`, `Prevent`, `Prohibit`;
      - `has_capability(userid, cap, context_id)`: fail-closed (`false`) при неизвестном пользователе/роли/контексте/capability, при отсутствии назначений и для `Suspended`/`Deleted`; `Prohibit` на любом уровне непереопределим; `Prevent` на более узком контексте перекрывает `Allow` родителя; на одном уровне `Allow` побеждает `Prevent` (если нет `Prohibit`).
    - **Токены API (`moodle/api:createtoken`, `rest_api_tokens`) и CSRF `X-Moodle-Sesskey` (`security.blood`):**
      - `RestApiToken` включает логические поля `5.3.2+` (`timeexpirednotified`, `timeexpirywarned` из `changes.tsv:473`);
      - self-service personal access token flow (`create_token`): санитизация GET-параметров (отклонение управляющих символов, `\r`/`\n`, невалидных символов), проверка выдачи **с и без** `moodle/api:createtoken` (строго не путать с легаси `moodle/webservice:createtoken`), ранняя проверка существования `service`, отзыв и истечение TTL; `appsitecheck` удалён (возвращает `410 Gone` / `EndpointRemoved`, не влияет на результат);
      - CSRF `verify_csrf(auth_kind, method, sesskey_header, session_sesskey)`: все 4 write-метода (`POST`, `PUT`, `PATCH`, `DELETE`) × 3 варианта (отсутствующий / неверный / валидный `sesskey`) → `403 Forbidden` без побочных мутаций при ошибке; `GET`/`HEAD` и `ApiKeyAuth`, `OAuth2Auth`, `Anonymous` освобождены.
    - **Согласия и приватность (`privacy.blood`):**
      - запись и отзыв согласий пользователя (`record_consent`, `revoke_consent`, `has_active_consent`);
      - экспорт персональных данных (`export_user_data` → структурированный JSON со строгим исключением всех секретов: `password_hash`, `reset_token`, `session_id`, `sesskey`, `rest_api_tokens`);
      - удаление/анонимизация (`delete_user_data` → очистка PII, отзыв всех сессий, токенов и согласий, перевод в `Deleted`).
  - **Декларативный UI-воркфлоу (`docs/domain/workflows/02-auth-roles-privacy.md` + обновление `ENTITIES.md`, `GUARDS.md`, `UI_ACTIONS.md`):**
    - state-machine `LoggedOut → Authenticated → ReauthRequired` (при отзыве роли или сессии во время открытой формы), `form_spec` и `element_dependencies`.
  - **Нативный `pkg/ui` MVU-экран (`src/ui/auth_view.blood`, `tests/ui/auth_ui_tests.blood`, `namespace lms.ui.auth` — без коллизий с `lms.ui`):**
    - чистый `draw` + `on` под `ui.Scene.input_with` со стабильными ключами `wf_w4_*`:
      `wf_w4_root`, `wf_w4_login_submit`, `wf_w4_logout`, `wf_w4_profile_save`, `wf_w4_role_assign`, `wf_w4_role_revoke`, `wf_w4_token_create`, `wf_w4_token_revoke`, `wf_w4_privacy_export`, `wf_w4_privacy_delete`, `wf_w4_reauth_confirm`;
    - Level 1 headless тесты (`ui.Scene.open`, `ui.FakeShell`, `ui.OutlineText`, `UI_ACTIONS` gate, отказ при запрете роли, отзыв сессии/роли при открытой форме → `ReauthRequired` без записи).
  - **Нативный DST W4 (`src/dst/auth_sim.blood`, `tests/dst/auth_sim_tests.blood`):**
    - реальные вызовы `lms.auth.*` и `lms.ui.auth.*` (включая `ui.Scene.open` + `provide { crypto.awslc.Sys, crypto.awslc.Live }`, без копирования SUT!).
- **Out of scope (явный перенос; W4 не заявляет live-паритет БД `pgsql`/`sqlite` и не меняет `docs/migration/coverage.tsv` — все строки остаются `blocked`):**
  - Полная криптографическая верификация легаси-хешей `bcrypt` (`$2y$`/`$2a$`) — переносится в отдельный крипто-пакет / follow-up в `RISK_REGISTER.md` (в W4 — строгий fail-closed отказ `BcryptVerifierUnavailable`).
  - Отложенные W4-плагины: `auth_db`, `auth_ldap`, `auth_lti`, `auth_nologin`, `auth_none`, `auth_oauth2`, `auth_shibboleth`, `auth_webservice`, `profilefield_*`, а также `tool_mfa` (W12 / W17).
  - Файловые аватары (`files`) — **W5**; живое хранение таблиц `user`/`role_*`/`rest_api_tokens` в PG17/SQLite — W8–W18.
  - **Границы headless (`blood-ui-testing`):** `ui.app` не подключается; реальные устройства (Desktop/Web/iOS/Android), системный ввод/IME и screen reader проверяются отдельно.
- **Model matrix** — по [AGENTS.md](../AGENTS.md) (`repo`): координатор/планирование — текущая сессия; реализация — `Gemini Neon (High)`; DA/LV — `Gemini Helium (High)`.
- **Risks:** `R12` — закрыт для headless W1–W4 (реальные устройства открыты); `R11` — частичное продвижение (побочные эффекты отзыва сессий/токенов/согласий); `R13`/`R14` — остаются открыты; новый follow-up по `bcrypt` в `RISK_REGISTER.md`.

## Контракт доступа к данным и плагинам (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`).
- **СУБД:** W4 реализует in-memory/contract слой (`src/auth/`), схему БД Moodle не меняет; логические поля `user`, `role_*`, `context`, `rest_api_tokens` (`timeexpirednotified`, `timeexpirywarned`) соответствуют XMLDB `5.3.2+`.
- **Состав и версии плагинов:** ядро `user`, `auth`, `access`/`role`, `privacy`, `webservice` (контракт `rest_api_tokens`), базовый контракт `auth_manual`/`auth_email`.
- **Покрываемые операции:** CRUD/bulk пользователей, `login`/`logout`/`reset_password`, `Argon2id` (`crypto.awslc` с upper cap) + `bcrypt` fail-closed, `has_capability` по иерархии контекстов, `create_token`/`revoke_token`/`validate_token` + санитизация GET + удаление `appsitecheck`, `verify_csrf`, `record_consent`/`revoke_consent`/`export_user_data`/`delete_user_data`, UI-переходы `wf_w4_*`.

## Матрица `UI_ACTIONS` (`02-auth-roles-privacy`, `default_unlisted_roles: read_only_or_hidden`)

| Состояние | Роль | `required_actions` | `forbidden_actions` |
|---|---|---|---|
| `LoggedOut` | Любая | `wf_w4_login_submit` | `wf_w4_logout`, `wf_w4_profile_save`, `wf_w4_role_assign`, `wf_w4_role_revoke`, `wf_w4_token_create`, `wf_w4_token_revoke`, `wf_w4_privacy_export`, `wf_w4_privacy_delete`, `wf_w4_reauth_confirm` |
| `Authenticated` | `Admin` | `wf_w4_logout`, `wf_w4_profile_save`, `wf_w4_role_assign`, `wf_w4_role_revoke`, `wf_w4_token_create`, `wf_w4_token_revoke`, `wf_w4_privacy_export`, `wf_w4_privacy_delete` | `wf_w4_login_submit`, `wf_w4_reauth_confirm` |
| `Authenticated` | `Teacher` / `Student` | `wf_w4_logout`, `wf_w4_profile_save`, `wf_w4_token_create` (when `hasCapCreateToken`), `wf_w4_token_revoke`, `wf_w4_privacy_export`, `wf_w4_privacy_delete` | `wf_w4_login_submit`, `wf_w4_role_assign`, `wf_w4_role_revoke`, `wf_w4_reauth_confirm` |
| `ReauthRequired` | Любая | `wf_w4_reauth_confirm`, `wf_w4_logout` | `wf_w4_profile_save`, `wf_w4_role_assign`, `wf_w4_role_revoke`, `wf_w4_token_create`, `wf_w4_token_revoke`, `wf_w4_privacy_export`, `wf_w4_privacy_delete`, `wf_w4_login_submit` |

## Спецификация UI/Auth DST W4 (`w4-jsonl-1`)

- Обязательные поля по [DST_PROTOCOL.md](DST_PROTOCOL.md) (отсортированные ключи на всех уровнях через `std.json.Writer`, без wall-clock и `0x...`):
  - `header`: `actor_budget`, `blood_version: "0.0.28"`, `fixture_hash`, `fonts`, `format_version: "w4-jsonl-1"`, `locale`, `moodle_version: "2026100502.02"`, `motion`, `profile: "auth-ui"`, `record: "header"`, `revision`, `scale`, `scenario`, `seed`, `step_budget`, `theme`, `viewport_h`, `viewport_w`.
  - `step`: `a11y_name`, `a11y_role`, `action`, `action_enabled`, `action_visible`, `actor`, `delivery_order`, `fault`, `focus_after`, `focus_before`, `input`, `input_kind`, `invariants`, `key_path`, `observed`, `record: "step"`, `state`, `step`, `vtime`.
  - `summary`: `expected`, `faults_hit` (все 7 маркеров: `session_revoked_mid_form`, `role_revoked_mid_form`, `prohibit_override`, `csrf_missing_403`, `token_revoked_or_expired`, `reset_token_replay`, `privacy_delete_revokes_all`), `first_divergence`, `observed`, `record: "summary"`, `replay_cmd: "DST_MODE=w4 DST_SEED=<seed> ./scripts/dst"`, `seed`, `state_digest`, `status`, `steps`, `vtime`.
- **Именованные шаговые инварианты (`step.invariants`):** `reauth_protects_write`, `prohibit_unoverridable`, `csrf_enforced_on_cookie_writes`, `revoked_token_rejected`, `reset_token_single_use`, `privacy_export_no_secrets`, `deleted_user_zero_access`.
- 100-seed sweep (`seed 1..100` × 2 прогона) обязан дать 100 побайтно идентичных пар и ≥90 уникальных дайджестов; эталон `docs/evidence/w4-replay.tsv` (`seed\tdigest`) фиксируется координатором после `DA_GATE PASS` (запрет слепой перезаписи).

## Порядок треков (строго последовательно `W4-A → W4-B → W4-C`)

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `main.blood`, `scripts/check`, `docs/WAVE4_PLAN.md`, `docs/CORE_PLAN.md`, `docs/MIGRATION.md`, `docs/domain/workflows/{ENTITIES,GUARDS,UI_ACTIONS,02-auth-roles-privacy}.md`, `docs/evidence/w4-replay.tsv`, `DEVLOG.md`, `RISK_REGISTER.md` | Декларативный workflow W4, интеграция `DST_MODE=w4` / `w4-sweep` в `main.blood`, сверка `docs/evidence/w4-replay.tsv` в `scripts/check`, полная регрессия W1+W2+W3+W4, коммиты. |
| W4-A | `src/auth/**`, `tests/auth/**` | Реализовать `lms.auth` (детерминированные швы, `users` + bulk, `auth` поверх `lms.core.SessionContract` + `crypto.awslc` Argon2id с upper cap + `bcrypt` fail-closed, `rbac` с защитой от циклов, `security` токены/санитизация/CSRF, `privacy` согласия/экспорт/удаление) + unit-тесты (RED → GREEN). |
| W4-B | `src/ui/auth_view.blood`, `tests/ui/auth_ui_tests.blood` | После W4-A реализовать нативный `pkg/ui` MVU-экран W4 (`namespace lms.ui.auth`, ключи `wf_w4_*`) поверх `lms.auth.*` + headless Level 1 тесты (`ui.Scene.open`, `UI_ACTIONS` gate, `form_spec`, отзыв сессии/роли → `ReauthRequired`, RED → GREEN). Не трогать `src/ui/app.blood` и `tests/ui/ui_tests.blood`. |
| W4-C | `src/dst/auth_sim.blood`, `tests/dst/auth_sim_tests.blood` | После W4-B реализовать нативный DST W4 поверх реальных `lms.auth.*` и `lms.ui.auth.*`, все 7 fault-маркеров и 7 инвариантов, канонический JSONL `w4-jsonl-1` (`std.json.Writer`), параметризованный `(seed: u64)` тест + RED → GREEN с `blood test --replay bt1_...`, 100-seed sweep в `$TMPDIR`. Не трогать `simulation.blood`, `storage_sim.blood`, `core_sim.blood`, `ui_sim.blood`. |

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint` 0 warnings, `blood test --engine native` с жёстким `awk` `executed>0 && passed==executed && failed=0 && skipped=0 && refused=0`, `blood build -o build/dst`), сверка W1, W2.1, W2.2, W3 и W4 baseline, проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Доменные и headless UI тесты (`tests/auth/**`, `tests/ui/auth_ui_tests.blood`):** RED → GREEN для всех требований W4-A и W4-B, включая: `Argon2id` RFC 9106 + upper cap (`crypto.awslc`), `bcrypt` fail-closed отказ, `Prohibit`/цикл в RBAC, все 4 write-метода CSRF (`POST`/`PUT`/`PATCH`/`DELETE`) × 3 варианта + `GET`/`HEAD` + освобождение API-key/OAuth2/Anonymous, санитизацию GET-параметров и `moodle/api:createtoken` vs `moodle/webservice:createtoken`, запись/отзыв согласий и экспорт без 5 секретов, `ReauthRequired` в `ui.Scene.open`.
3. **Нативный DST W4 (`tests/dst/auth_sim_tests.blood`):** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением JSONL и ≥90 уникальными дайджестами, достижение всех 7 fault-маркеров и 7 инвариантов, реальные вызовы `lms.auth.*` / `lms.ui.auth.*`, явный `RED → GREEN` и воспроизведение `bt1_...` через `blood test --replay <TOKEN>`.
4. **Независимый `DA_GATE` (`Gemini Helium High`):** проверка реализации, тестов, `git diff`, локальных ссылок, DST и `RED → GREEN`; все замечания (включая `LOW`, Rule 2) исправляются до `PASS` либо фиксируются как follow-up.
