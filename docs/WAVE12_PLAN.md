---
workflow: wave-coding
version: "1.0.0"
state: ARCHIVED
gate_verdict: { authority: critic, verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, at: "2026-12-31T12:39:00+03:00", notes: "DST: PASS; 0 CRITICAL/HIGH/MEDIUM; 5 non-blocking LOW advisory items logged in DEVLOG/RISK_REGISTER" }
revise_count: 2
updated_at: "2026-12-31T12:40:00+03:00"
---

# W12. Внешние функции (`external`), протоколы веб-служб (`webservice`, `webservice_*`), токены (`rest_api_tokens`, `moodle/api:createtoken`), CSRF `X-Moodle-Sesskey`, `hub`, совместимость MNet (`mnet`, устаревший `mnetservice`) и Webservices/MNet/UI DST

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium (High)`, `DST: PASS`, `revise_count: 2`, `0` открытых замечаний CRITICAL/HIGH/MEDIUM). Базовая ревизия: `9a5dfb8471a62795f93e4744dda916afc69a4fb2` (`264/264` тестов GREEN → после интеграции W12 `290/290` тестов GREEN, 13 эталонов DST W1–W12 в `scripts/check`, Blood `0.0.28`).
- **Scope** — волна W12 (in-memory/contract слой `src/webservices/`, `namespace lms.webservices` + декларативный UI-воркфлоу [10-webservices-and-mnet.md](domain/workflows/10-webservices-and-mnet.md) + нативный `pkg/ui` экран `src/ui/webservices_view.blood` [управление службами, отзыв токена, повтор запроса, MNet/Hub] + Webservices/MNet/UI DST `w12-jsonl-1` + `docs/evidence/w12-replay.tsv`) на **Blood `0.0.28`** по [CORE_PLAN.md](CORE_PLAN.md), [SPEC.md](SPEC.md), [DST_PROTOCOL.md](DST_PROTOCOL.md), [blood-ui](../skills/blood-ui/SKILL.md), [blood-ui-testing](../skills/blood-ui-testing/SKILL.md) и [ui-workflow-qa](../skills/ui-workflow-qa/SKILL.md).
- **Связанные эталонные исходники Moodle:**
  - Целевой эталон матрицы: `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`).
  - Локальное read-only дерево сверки контрактов: `/Users/vedmalex/work/Moodle/moodle` (`tag: v5.3.0`, `2026100500.00`, `42622298f`).
  - **Пометки `unable_to_verify` для `5.3.2+` (отсутствуют в локальном `v5.3.0`, подлежат живой сверке в W18):**
    1. `MDL-90728` (`release-notes.tsv:337`, `src_line=89`, `FEATURES.md:19-24`): `X-Moodle-Sesskey` CSRF-проверка для cookie-аутентифицированных REST writes (`POST`/`PUT`/`PATCH`/`DELETE`, HTTP 403 при ошибке).
    2. `changes.tsv:473`: поля `rest_api_tokens.timeexpirednotified` и `rest_api_tokens.timeexpirywarned` (`5.3.0 -> 5.3.2+`).
    3. `changes.tsv:474`: плановая задача `\core\task\personal_access_token_expiry_task` (`moodle-inventory.tsv:3135`).
  - Проверенные файлы эталона `v5.3.0`: `public/lib/external/classes/{external_description,external_value,external_single_structure,external_multiple_structure,external_api,util}.php`, `public/lib/moodlelib.php` (`PARAM_*`, `VALUE_*`, `NULL_*`, `EXTERNAL_TOKEN_*`), `public/lib/classes/api/token_manager.php`, `public/login/token.php`, `public/webservice/{lib,externallib}.php`, `public/webservice/rest/locallib.php`, `public/webservice/soap/locallib.php`, `public/lib/db/{install.xml,services.php,access.php,tasks.php}`, `public/mnet/{lib,peer}.php`, `public/lib/classes/hub/{api,registration,site_registration_form}.php`, `public/lib/classes/component.php`, `lib/components.json`.
  - Подтверждённые удаления/отсутствия в `v5.3.0`: `public/webservice/xmlrpc` **отсутствует**; `public/mnet/service` **отсутствует**; `public/hub` **отсутствует** (код Hub находится в `public/lib/classes/hub/`); `\mnet_peer::get_public_key()` **удалён** (`MDL-87425`); `appsitecheck` **удалён** (`MDL-87010`).
- **Model matrix** — по [AGENTS.md](../AGENTS.md): координатор/планирование — текущая сессия; **вся делегированная работа (`PLAN_GATE`, реализация `W12-A → W12-B → W12-C`, `DA_GATE`) — `Gemini Helium (High)`**.
- **Risks (сверено с `RISK_REGISTER.md`):** `R8`, `R10`, `R11`, `R13`, `R14`, `R16` остаются открыты (SQL DDL и живые таблицы W12 остаются в W17–W18; в `R14` будет добавлена заметка о живой сверке `MDL-90728`, `rest_api_tokens.{timeexpirednotified,timeexpirywarned}`, `\core\task\personal_access_token_expiry_task` на `5.3.2+`); `R12` расширяется на headless W12 (`w12-replay.tsv`); `R2`, `R7`, `R9`, `R15` не затрагиваются.
- **Сохранность дайджестов W1–W11 и границы `src/auth/*`:** существующие модули `src/auth/*`, `src/core/*`, `src/files/*`, `src/content/*`, `src/courses/*`, `src/enrol/*`, `src/grades/*`, `src/progress/*`, `src/comms/*` **НЕ изменяются**. `lms.webservices` переиспользует их публичные API (`verify_csrf`, `sanitize_get_param`, `check_appsitecheck_endpoint`, `RbacStore`, `UserStore`, `AuthService.is_session_valid`, `TokenGen`, `EventBus`, `PluginRegistry`). Поскольку поля `lms.auth.TokenService` (`src/auth/security.blood`) являются `priv`, префикс `tok_` зашит в W4, а `UserRecord` не содержит `confirmed`, **`WsStore` является единым источником истины для W12 `rest_api_tokens` (`pat_<base64_no_pad(id/secret)>`, `SECRET_LENGTH=32`/64 hex, `scopes`, `name`, `description`, `lastaccessip`, `timeexpirednotified`, `timeexpirywarned` с идемпотентными однократными отметками)**, а также хранит `unconfirmed_users: Set<i64>` (для проверки `user.confirmed`) и `site_admins: Set<i64>` (для `is_site_admin` в `login/token.php` и `util.php` наряду с `moodle/site:config`).

## Контракт доступа к данным и плагинам (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`; read-only сверка по локальному `v5.3.0` + `release-notes.tsv`/`changes.tsv`/`FEATURES.md` для `5.3.2+`).
- **СУБД:** W12 реализует детерминированный in-memory/contract слой (`src/webservices/`, `namespace lms.webservices`) без изменения схемы БД Moodle. Все **18 логических таблиц W12** соответствуют XMLDB `public/lib/db/install.xml`:
  - **External / Webservice (5):** `external_functions` (`L2886`, 8f), `external_services` (`L2865`, 11f), `external_services_functions` (`L2904`, 3f), `external_services_users` (`L2915`, 6f), `external_tokens` (`L2930`, 14f).
  - **REST API tokens (1):** `rest_api_tokens` (`L5196`, 11f в `v5.3.0`: `id, name, description, token, userid, scopes, expirytime, revoked, timecreated, lastaccessed, lastaccessip` + 2 поля `timeexpirednotified`, `timeexpirywarned` в `5.3.2+` по `changes.tsv:473`; собственный источник истины в `WsStore`, без дублирования/рассинхрона с W4 `TokenService`).
  - **MNet (11):** `mnet_application` (`L1715`), `mnet_host` (`L1728`), `mnet_host2service` (`L1754`), `mnet_log` (`L1769`), `mnet_rpc` (`L1792`), `mnet_remote_rpc` (`L1813`), `mnet_service` (`L1826`), `mnet_service2rpc` (`L1838`), `mnet_remote_service2rpc` (`L1851`), `mnet_session` (`L1864`), `mnet_sso_access_control` (`L1885`).
  - **Hub (1):** `registration_hubs` (`L3026`, 7f).
- **Состав и версии компонентов (4 подсистемы + 1 plugintype + 1 deprecatedplugintype + 2 плагина W12, `2026100500`):**
  - подсистемы (4): `external`, `webservice`, `mnet`, `hub`;
  - plugintype `webservice` (2 плагина): `webservice_rest`, `webservice_soap` (`$plugin->version = 2026100500`, `$plugin->requires = 2026100200`; `webservice_xmlrpc` удалён);
  - устаревший пустой `deprecatedplugintype`: `mnetservice` (`public/mnet/service` отсутствует) — проверка обнаружения, регистрации фикстуры `mnetservice_blood_probe`, штатного отказа включения и сохранности данных через `lms.core.PluginRegistry`;
  - upstream-тесты W12 в `docs/moodle-tests.tsv`: **20 файлов** (`core_external`: 8 PHPUnit, `core_mnet`: 3 PHPUnit, `core_webservice`: 3 PHPUnit + 4 Behat, `webservice_rest`: 1 PHPUnit, `webservice_soap`: 1 PHPUnit).
- **Capabilities (`register_webservice_capabilities(mut rbac: lms.auth.RbacStore)` — 9 штук: 1 уже в `RbacStore.new()` + 8 дополнительных; `moodle/blog:manageexternal` уже принадлежит W11):**
  - `moodle/api:createtoken` (переиспользование `lms.auth.CAP_API_CREATE_TOKEN` — единственный разрешённый cap для self-service PAT, уже добавляется в `RbacStore.new()`);
  - `moodle/webservice:createtoken` (`lms.auth.CAP_LEGACY_WS_CREATE_TOKEN` — только legacy WS токены для `!is_siteadmin`, **никогда** для `rest_api_tokens`);
  - `moodle/webservice:createmobiletoken`;
  - `moodle/webservice:managealltokens`;
  - `webservice/rest:use`;
  - `webservice/soap:use`;
  - `moodle/site:config`, `moodle/site:configview`, `moodle/site:mnetlogintoremote`.
- **Event classes (`EventKey { kind: "event-class", name, source }` — 11 ядровых классов под `public/lib/classes/event/`):**
  - Webservice (9): `webservice_function_called`, `webservice_login_failed`, `webservice_service_created`, `webservice_service_deleted`, `webservice_service_updated`, `webservice_service_user_added`, `webservice_service_user_removed`, `webservice_token_created`, `webservice_token_sent`.
  - MNet (2): `mnet_access_control_created`, `mnet_access_control_updated`.
- **Задачи W12:**
  - Плановая: `\core\task\personal_access_token_expiry_task` (`moodle-inventory.tsv:3135`, добавление `5.3.2+`, `changes.tsv:474`).
  - Adhoc (отсутствует в статическом `moodle-inventory.tsv`, т.к. не входит в `db/tasks.php`): `\core\task\complete_hub_registration_task` (`MDL-89474`, `public/lib/classes/hub/registration.php:454`).
- **Сводка всех 760 внешних функций Moodle `5.3.2+` по волнам (`docs/moodle-inventory.tsv`, `kind=service`):**
  - `W2: 17`, `W3: 3`, `W4: 30`, `W5: 4`, `W6: 21`, `W7: 86`, `W8: 19`, `W9: 29`, `W10: 93`, `W11: 85`, **`W12: 1` (`core_webservice_get_site_info`)**, `W13: 11`, `W14: 238`, `W15: 41`, `W16: 10`, `W17: 72` (сумма = `760`; в `docs/MIGRATION.md` при архивации W12 будет явно дописан пропуск про 30 услуг W4).
- **Учёт 7 записей `release-notes.tsv` + 3 кросс-ссылок `FEATURES.md`/`UPGRADING.md`:**
  - `MDL-87425` (5.2, Removed): `\mnet_peer::get_public_key()` удалён → штатный отказ `WsError.MnetRpcRemoved`.
  - `MDL-87034` (5.2, Changed): `core_webservice_get_site_info` возвращает `usercanviewconfig`, `usercanchangeconfig` и `sitesecret` (строго при `usercanchangeconfig == true`).
  - `MDL-81225` (5.3, Deprecated): 12 legacy `\external_*` классов и 8 глобальных `external_*()` функций устарели — Blood реализует единый канонический контракт без legacy-шимов.
  - `MDL-89464` (5.3, Fixed): `registration::update_cron()` отправляет подтверждённые поля через `get_site_info($defaults, $excludefields)`.
  - `MDL-89474` (5.3, Fixed): `register()` формирует фиксированный 5-полевой redirect-subset (`token`, `url`, `policyagreed`, `contactemail`, `language`); `confirm_registration()` возвращает `bool` и ставит adhoc `\core\task\complete_hub_registration_task` только при `!full_payload_sent && is_registered`; `call_rest()` падает на non-200/пустом/non-JSON ответе.
  - `MDL-89512` (5.3, Fixed): `sign_registration_update()` подписывает `"$siteurl|$timestamp"` через `HMAC-SHA256` с ключом `hex(MD5($secret))` (нативные `std.crypto.hmac_sha256` + `std.crypto.md5` — только для wire-совместимости Hub API, не для паролей/целостности).
  - `MDL-87150` (5.3, Added): свойство `allowcorsrequests` (по умолчанию `false`) на описаниях внешних функций.
  - `MDL-87010` / `MDL-87706` (5.3): ранняя проверка `service`, санитизация GET, удаление `appsitecheck`, `token_manager` (`pat_`, пресеты `[7,30,60,90,365]`, default `30`, max `YEARSECS`, warning `3` дня).
  - `MDL-90728` (5.3.2+, `unable_to_verify` на `v5.3.0`): CSRF `X-Moodle-Sesskey` для cookie-auth REST writes (`POST`/`PUT`/`PATCH`/`DELETE`, HTTP 403 при ошибке); API-key/OAuth2/anonymous освобождены.

## Точные контракты и граничные правила

### 1. Система типов, обязательных параметров и ограничений (`src/webservices/external.blood`)

- **Значения и ограничения (`public/lib/moodlelib.php:86-368`, `public/lib/external/classes/*`):**
  - `ValueReq`: `r#Default = 0` (`VALUE_DEFAULT`), `Required = 1` (`VALUE_REQUIRED`), `Optional = 2` (`VALUE_OPTIONAL`).
  - `NullRule`: `NotAllowed` (`NULL_NOT_ALLOWED`), `Allowed` (`NULL_ALLOWED`). В точном соответствии с Moodle: скаляры `external_value` по умолчанию `NULL_ALLOWED`, а структуры `single_structure`/`multiple_structure` — `NULL_NOT_ALLOWED`.
  - `ParamType`: `Int`, `Float` (каноническая конечная десятичная строка без `NaN`/`Inf` для строгого `Eq` и детерминизма DST), `Bool` (`true`/`false`/`0`/`1`), `Text`, `Raw`, `AlphanumExt`, `Component`, `Notags` (удаляет HTML-теги), `Username`, `Email`, `Url`, `Plugin`, `CleanHtml`, `Path` (запрет `..` и NUL), `Area`.
  - Плоская таблица `Vec<ExternalFieldDef>` (`id`, `parent_id: Option<u64>`, `name`, `shape: FieldShape`, `param_type`, `required`, `allow_null`, `default_val: Option<ExternalValue>`) поддерживает вложенные `SingleObject`, `ArrayOfScalars`, `ArrayOfObjects` до `MAX_SCHEMA_DEPTH = 16` без рекурсивных `Box`-циклов.
  - `validate_parameters`: отклоняет отсутствующий `VALUE_REQUIRED` (`MissingRequiredParam`), недопустимый `null` (`UnexpectedNull`), лишнее неизвестное поле (`InvalidParameter`, fail-closed — осознанное усиление относительно некоторых callers Moodle), несовпадение типа (`TypeMismatch`), превышение глубины. `VALUE_DEFAULT` подставляется при отсутствии поля; `VALUE_OPTIONAL` опускается.
  - `clean_returnvalue`: проверяет соответствие ответа схеме возврата (`InvalidResponse` при нарушении `NULL_NOT_ALLOWED` или обязательного поля) и применяет `PARAM_*` очистку (включая `Notags`).
  - `allow_cors_requests` (`MDL-87150`): при `is_cors_request == true && !func.allow_cors_requests` возвращает `WsError.CorsForbidden` до вызова обработчика.
- **Реестр служб и функций (`external_services`, `external_functions`, `external_services_functions`, `external_services_users`):**
  - Уникальность `external_services.name` и `external_functions.name`.
  - Изменения служб, привязок функций и допусков пользователей требуют активного пользователя с `CAP_SITE_CONFIG` и публикуют `webservice_service_{created,updated,deleted}` и `webservice_service_user_{added,removed}` в `EventBus`.
- **Контрактная регистрация волн W2–W17 (`src/webservices/contracts.blood`):**
  - Массив `WAVE_SERVICE_COUNTS` фиксирует точные количества из `docs/moodle-inventory.tsv` (сумма = `760`).
  - `register_wave_contracts(mut store)` регистрирует:
    1. Исполняемую функцию W12 **`core_webservice_get_site_info`** (`contract_only = false`, полный контракт `MDL-87034` с `sitesecret`, скрытым при `!usercanchangeconfig`, и детерминированным `BLAKE3` `userprivateaccesskey`, видимым только самому пользователю-вызывающему).
    2. **Представительные контрактные записи каждой волны W2–W17** (`contract_only = true`, точные имена из `moodle-inventory.tsv`, сверяемые отдельным тестом в `W12-A`: `W5`: `core_files_get_files`, `W6`: `core_contentbank_rename_content`, `core_h5p_get_trusted_h5p_file`, `core_xapi_statement_post`, `W7`: `core_course_get_courses`, `core_group_get_course_groups`, `core_cohort_create_cohorts`, `W8`: `core_enrol_get_enrolled_users`, `core_payment_get_available_gateways`, `W9`: `gradereport_user_get_grades_table`, `gradereport_singleview_get_grade_items_for_search_widget`, `W10`: `core_completion_get_activities_completion_status`, `core_badges_get_badge`, `core_competency_create_plan`, `W11`: `core_calendar_get_calendar_events`, `core_message_send_instant_messages`, `core_notes_get_notes`, `core_sms_set_gateway_status`, `W13`: `core_question_move_questions`, `W14`: `mod_assign_get_assignments`, `W15`: `block_recentlyaccesseditems_get_recent_items`, `W16`: `aiplacement_courseassist_summarise_text`, `W17`: `core_admin_set_plugin_state`, `tool_mobile_call_external_functions`) — сквозная проверка их доменных обработчиков выполняется в соответствующих волнах и в W18.
    3. Тестовую мутирующую W12-функцию `blood_ws_record_note` (для прямого доказательства инварианта «истечение полномочий / отзыв / CSRF-отказ и повтор запроса: запрещённое действие не меняет данные» без побочного влияния на W5–W11 модули).

### 2. Протоколы, токены, CSRF и конверты ошибок (`src/webservices/protocols_tokens.blood`)

- **Явное исправление бага Moodle `v5.3.0` (`public/webservice/lib.php:1426,1530`) и документированные дельты паритета:**
  - В эталоне `v5.3.0` в SQL `load_function_info()`/`init_service_class()` допущен инвертированный предикат `su.validuntil < :now` вопреки комментарию `// 2/ validuntil not reached` и проверкам `authenticate_user()` (`lib.php:161`) и `util.php:357`.
  - **Контракт Blood W12:** допуск `external_services_users` действителен строго при **`su.validuntil == 0 || su.validuntil > now`** (при `su.validuntil > 0 && now >= su.validuntil` — отказ `WsError.ServiceUserExpired` и `0` мутаций!). *Дельта границы `==`:* в `lib.php:161`/`util.php:357` Moodle использует `< time()` (валидно при `now == validuntil`), тогда как Blood использует более строгую fail-closed границу `now >= validuntil`, согласованную с `token_manager.php:271` и W4 `TokenService.validate_token`.
  - *Дельта хранения истёкших токенов:* Moodle удаляет истёкшие `external_tokens` при попытке входа (`lib.php:95-100,1148-1152`), а Blood сохраняет запись и отклоняет запрос с `TokenExpired` ради детерминизма DST и аудита (учитывать в W18 при сверке числа строк).
- **Две поверхности HTTP-статусов (`ApiSurface`):**
  - `ApiSurface.LegacyProtocol` (`webservice_rest`, `webservice_soap`): как в Moodle, ошибки возвращаются с HTTP **`200`** и телом JSON (`{"exception","errorcode","message","debuginfo?"}`), XML (`<EXCEPTION class="...">...`) либо SOAP-ENV Fault (валидированные faultcodes `VersionMismatch|MustUnderstand|DataEncodingUnknown|Sender|Receiver|Server`, `faultstring = "$message | ERRORCODE: $errorcode"` при `debug_developer == true`, а при `debug_developer == false` `$message` заменяется на `"Unknown error"` как в `soap/locallib.php:297-300`, `faultactor = $errorcode`, `faultdetails` только при `debug_developer == true`). `moodlewsrestformat` принимает только `"xml"` (default) или `"json"`.
  - `ApiSurface.RestApiV2`: `CsrfForbidden`/`CapabilityForbidden`/`AccessDenied` → HTTP **`403`**, `EndpointRemoved` (`appsitecheck`) → **`410`**, `TokenInvalid`/`TokenExpired`/`TokenRevoked` → **`401`**, param/input errors → **`400`**, `NotFound`/`ServiceNotFound`/`FunctionNotFound` → **`404`**, `WebservicesDisabled`/`MaintenanceMode`/`ProtocolDisabled` → **`503`**.
  - **`WsProtocol.XmlRpc`** безусловно отклоняется с `WsError.ProtocolUnsupported` (удалён в Moodle 5.3).
- **Токены (`external_tokens` и `rest_api_tokens` в `WsStore`):**
  - `login_token_endpoint`: запрет GET-кредов (`username`/`password`), отказ `appsitecheck` через `lms.auth.check_appsitecheck_endpoint()`, ранняя `sanitize_get_param(service_shortname)` и проверка `external_services.enabled == true`, проверка `restrictedusers`/`validuntil > now`/`iprestriction`/`requiredcapability`, `privatetoken` выдаётся **только** при `cfg.is_https && !is_site_admin`, права `moodle/webservice:createmobiletoken` (official mobile) или `!is_site_admin && moodle/webservice:createtoken`.
  - `create_pat_token` (`WsStore.rest_api_tokens`): **строго** `moodle/api:createtoken` (legacy `moodle/webservice:createtoken` **отклоняется**!), пресеты `[7, 30, 60, 90, 365]` дней (default `30`, cap `YEARSECS`), формат `pat_<base64_no_pad(id/secret64hex)>`, проверка владельца или `can_manage_all_tokens` при отзыве `revoke_pat_token`, событие `webservice_token_created`.
  - `run_personal_access_token_expiry_task(now)`: идемпотентно выставляет `timeexpirywarned = now` (только если `timeexpirywarned == 0`) при `0 < validuntil - now <= 3 * 86400` и `timeexpirednotified = now` (только если `timeexpirednotified == 0`) при `now >= validuntil`. Повторный запуск на том же или более позднем `now` не перезаписывает уже установленные отметки.
  - `verify_rest_v2_csrf`: делегирует `lms.auth.verify_csrf` (`CookieSession` + `Post|Put|Patch|Delete` требуют constant-time `X-Moodle-Sesskey`; `ApiKeyAuth`/`OAuth2Auth`/`Anonymous` освобождены).
- **Строгий порядок проверок в `dispatch_webservice_call` (запрещённое действие и его повтор никогда не меняют данные):**
  1. `enable_webservices`, `!maintenance_mode`, протокол включён (не `XmlRpc`).
  2. Если `RestApiV2`: `verify_csrf` для `CookieSession` write-методов.
  3. Аутентификация токена (`external_tokens` / `rest_api_tokens` / `SESSION_TOKEN`) на текущем `now` (`!revoked`, `validuntil == 0 || now < validuntil`, IP-проверка, активный подтверждённый не-удалённый не-приостановленный пользователь). **Для `SESSION_TOKEN`:** строго требуется `tokentype == EXTERNAL_TOKEN_EMBEDDED`, непустой `sid` и валидная неистёкшая неотозванная сессия в `lms.auth.AuthService.is_session_valid(sid, now)` (`lib.php:125-130,1154-1159`), иначе `webservice_login_failed` + `WsError.SessionInvalid` + `0` мутаций. При любой ошибке аутентификации — `webservice_login_failed`, `0` мутаций.
  4. Право протокола (`webservice/rest:use` / `webservice/soap:use`; обход разрешён **только** для прошедшего шаг 3 `SESSION_TOKEN` с `EXTERNAL_TOKEN_EMBEDDED` и валидным `sid`).
  5. Поиск функции + проверка CORS (`allow_cors_requests`).
  6. Проверка службы (`enabled == true`, привязка в `external_services_functions`, `restrictedusers` с `validuntil == 0 || validuntil > now` + `iprestriction`, `requiredcapability`, `func.capabilities`).
  7. Валидация входных параметров (`validate_parameters`).
  8. **Только после прохождения шагов 1–7:** проверка идемпотентного `request_id` (авторизованный повтор возвращает `deduplicated: true` без повторной мутации; **повтор с истёкшими/отозванными полномочиями отклоняется на шагах 2–6 и не возвращает кэшированный ответ и не меняет данные!**).
  9. Исполнение + `clean_returnvalue` + запись `webservice_function_called` (дедупликация `event_id`).
- **IP-проверка (`ip_matches_restriction`):** пустая строка разрешает любой IP; список через запятую поддерживает точное совпадение IPv4/IPv6, префикс (`10.0.`) и IPv4 CIDR (`192.168.1.0/24`); некорректный формат ограничения работает **fail-closed** (`false`).

### 3. Совместимость MNet, устаревший `mnetservice` и Hub (`src/webservices/mnet_hub.blood`)

- **Устаревший пустой plugintype `mnetservice`:**
  - `register_deprecated_mnetservice_probe(mut reg, mut store)`: регистрирует фикстуру `mnetservice_blood_probe` типа `"mnetservice"` в `lms.core.PluginRegistry` (состояние `enabled = false`), сохраняет исторические данные через `put_data`.
  - `is_deprecated_plugintype("mnetservice") == true`; `reg.discover()` видит фикстуру как обнаруженную, устаревшую и отключённую.
  - `enable_mnetservice_plugin(mut reg, component)`: **всегда** возвращает `WsError.DeprecatedPluginRefused`, не меняет `enabled = false` и **полностью сохраняет** `get_data`.
- **MNet (`mnet`, 11 логических таблиц):**
  - `mnet_application` (seed `moodle`, `mahara`), `mnet_host` (с проверкой `public_key_expires > now` и `deleted`), `mnet_service`, `mnet_rpc` / `mnet_remote_rpc`, `mnet_service2rpc` / `mnet_remote_service2rpc`, `mnet_host2service` (уникально `(hostid, serviceid)`, `publish`/`subscribe`), `mnet_sso_access_control` (уникально `(mnet_host_id, username)`, события `mnet_access_control_{created,updated}`), `mnet_session`, `mnet_log`.
  - `mnet_legacy_get_public_key()` всегда отклоняется с `WsError.MnetRpcRemoved` (`MDL-87425`).
  - `mnet_check_sso_login` проверяет `enable_mnet`, активный не-удалённый хост, действующий `public_key_expires > now`, отсутствие `deny` в `mnet_sso_access_control`, `CAP_SITE_MNET_LOGIN` и активного пользователя.
  - `mnet_disable_host` отзывает активные `mnet_session`, но сохраняет `mnet_log` и `mnet_sso_access_control`.
- **Hub (`hub`, `registration_hubs`):**
  - `hub_register_site`: требует `CAP_SITE_CONFIG`, валидирует `hub_url` (`http://`/`https://`, без управляющих символов), формирует фиксированный 5-полевой redirect-subset (`token`, `url`, `policyagreed`, `contactemail`, `language`) по `MDL-89474` (`registration.php:550-585`), создаёт `RegistrationHub { confirmed: false, ... }` с детерминированным `secret`.
  - `hub_confirm_registration(hub_id, full_payload_sent: bool)`: требует `CAP_SITE_CONFIG`, ставит `confirmed = true`; если немедленный `update_registration` успешен (`full_payload_sent == true`) — возвращает `true` и **не** ставит adhoc-задачу; если `full_payload_sent == false` и регистрация всё ещё активна (`is_registered == true`) — возвращает `false` и ставит adhoc `\core\task\complete_hub_registration_task` (`MDL-89474`, `registration.php:421-466`).
  - `hub_sign_registration_update(site_url, secret, timestamp) -> Option<HubSignature>`: при пустом `site_url` или `secret` возвращает `.None` (best-effort unsigned fallback, `api.php:166-171`); иначе вычисляет `std.crypto.hmac_sha256` от `"$site_url|$timestamp"` с ключом — строчным 32-символьным hex `std.crypto.md5(secret)` и возвращает строчный 64-символьный hex подписи (`MDL-89512`, `api.php:170`).
  - `hub_update_cron(now, defaults, exclude_fields)`: использует `get_hub_site_info` (`MDL-89464`) и возвращает подписанный payload обновления.
  - `hub_process_rest_response(hub_id, sent_token, http_status, body)`: возвращает `WsError.HubError` при `http_status != 200`, пустом теле или невалидном JSON (`MDL-89474`); сбрасывает `hub.token` **только** когда `sent_token == hub.token` И (`(exception == "moodle_exception" && errorcode == "invalidtoken") || exception == "registration_exception"`) (`api.php:124-131`).
  - `hub_publish_course`: контрактный хук для W7 `course_published`, требует подтверждённый Hub и `CAP_SITE_CONFIG`.

## Out of scope (явный перенос; `docs/migration/coverage.tsv` остаётся `blocked`)

- Сквозное исполнение обработчиков внешних функций волн W5–W17 (в W12 регистрируются и валидируются их контракты; end-to-end проверка идёт в своих волнах и в W18).
- Вынесенные follow-ups смежных волн (не меняются в W12, чтобы сохранить побайтовые дайджесты W1–W11): W6 `require_clean_file` `context_id` check (`src/content/contentbank.blood:24`), W9 service-layer ACL + `require_report_course_context` (`src/grades/io_reports.blood:579`) и checked-вычитания в `score_*_fillings`, W10 `ref_eval_leaf` (`src/dst/progress_sim.blood:415-455`), W4 `bcrypt` (`R16`).
- Живой HTTP/TCP/TLS сервер для REST/SOAP/Hub, SQL DDL и live-таблицы 18 таблиц W12, 20 upstream PHPUnit/Behat файлов, повторная сверка `MDL-90728`, `rest_api_tokens.{timeexpirednotified,timeexpirywarned}` и `\core\task\personal_access_token_expiry_task` на живом Moodle `5.3.2+` — **W17–W18**.
- Реальные устройства UI (Desktop/Web/iOS/Android) — за пределами headless `pkg/ui`.

## Порядок треков (строго последовательно `W12-A → W12-B → W12-C`)

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `docs/WAVE12_PLAN.md`, `docs/domain/workflows/10-webservices-and-mnet.md`, `main.blood`, `scripts/check`, `docs/evidence/w12-replay.tsv`, `docs/CORE_PLAN.md`, `docs/MIGRATION.md`, `DEVLOG.md`, `RISK_REGISTER.md` | План и спецификация `10-webservices-and-mnet.md`, координация `PLAN_GATE`, интеграция `DST_MODE=w12` / `w12-sweep` в `main.blood`, сверка `docs/evidence/w12-replay.tsv` в `scripts/check`, полная регрессия W1–W12 (13 эталонов), архивация, коммиты. |
| W12-A | `src/webservices/**`, `tests/webservices/**` | После `PLAN_GATE PASS` реализовать `lms.webservices` (`types.blood`, `external.blood`, `protocols_tokens.blood`, `mnet_hub.blood`, `contracts.blood`) + `tests/webservices/webservices_tests.blood` (RED → GREEN, `blood test --replay bt1_...`). Не трогать остальные `src/*`. |
| W12-B | `src/ui/webservices_view.blood`, `tests/ui/webservices_ui_tests.blood` | После W12-A реализовать нативный `pkg/ui` MVU-экран `lms.ui.webservices` (`wf_w12_root` + 13 `wf_w12_*`, `WebservicesUiPerms`, 0 `bool_param_flag`) + headless Level 1 тесты (RED → GREEN: 3 вкладки, управление службами и протоколами, создание/отзыв токена, `CALL_REPLAY` после отзыва/истечения, отказ `mnetservice`, подтверждение `hub`, маскирование секретов и `sitesecret`, изоляция `Student`/`Teacher`/`Guest`, `DoubleActivateGuard`, RTL, `Reduced`/`Instant`, `Tab`/`Shift+Tab`, `a11y`, `d2 == d1` на redraw). Не трогать остальные `src/ui/*`. |
| W12-C | `src/dst/webservices_sim.blood`, `tests/dst/webservices_sim_tests.blood` | После W12-B реализовать нативный DST W12 (`w12-jsonl-1`, `DST_W12_PROFILE = "webservices-ui"`, 7 fault-маркеров, 7 шаговых инвариантов с реальной порчей состояния SUT в teeth-тестах, 100-seed sweep `1..100` × 2 с ≥90 уникальными дайджестами) + RED → GREEN с `blood test --replay bt1_...`. Не трогать остальные `src/dst/*`. |

### Детализация треков

1. **Трек `W12-A` (`src/webservices/**`, `tests/webservices/webservices_tests.blood`):**
   - `types.blood`: константы, `WsError` + `ws_error_code`/`ws_error_exception_class`/`ws_error_http_status`, `9` W12 capabilities (`1` из `RbacStore.new()` + `8` дополнительных) + `register_webservice_capabilities`, `11` W12 `EventKey`, `ParamType`/`ValueReq`/`NullRule`/`ExternalFieldDef`/`ExternalValue`, структуры 18 таблиц W12 (включая собственный `rest_api_tokens` в `WsStore`, `unconfirmed_users`, `site_admins`), `WsConfig`, `WsStore` (с `lms.auth.TokenGen`).
   - `external.blood`: `validate_parameters`, `clean_returnvalue`, `allow_cors_requests`, CRUD служб/функций/привязок/допусков пользователей с событиями `EventBus`.
   - `protocols_tokens.blood`: `ip_matches_restriction`, `login_token_endpoint` (запрет GET-кредов, `appsitecheck` 410, `privatetoken` только HTTPS non-admin), `create_pat_token`/`revoke_pat_token`/`validate_pat_token`/`run_personal_access_token_expiry_task`, `verify_rest_v2_csrf`, `dispatch_webservice_call` (включая `validuntil > now`, `XmlRpc` отказ, `core_webservice_get_site_info` `MDL-87034`, `blood_ws_record_note`, авторизационную проверку **до** `request_id` дедупа), REST JSON/XML и SOAP fault конверты.
   - `mnet_hub.blood`: `mnetservice` (`mnetservice_blood_probe` через `PluginRegistry`, отказ `DeprecatedPluginRefused` и сохранность данных), `mnet` (11 таблиц, отказ `get_public_key`, SSO/access control события, отключение хоста с сохранностью логов), `hub` (`register` 5-field redirect subset, `confirm` с условной adhoc-задачей при `!full_payload_sent && is_registered`, `sign_registration_update` HMAC-SHA256 с ключом hex MD5, `update_cron`, `call_rest` error handling + token reset, `publish_course`).
   - `contracts.blood`: `WAVE_SERVICE_COUNTS` (сумма = `760`), регистрация `core_webservice_get_site_info`, `blood_ws_record_note` и представительных контрактов всех волн `W2–W17`.
   - `tests/webservices/webservices_tests.blood`: покрытие всех правил, включая RED → GREEN проверки истечения/отзыва + повтора, `validuntil > now` против бага Moodle `<`, 4 write-метода CSRF × 3 варианта + 3 освобождения, REST/SOAP конверты, `mnetservice` refusal + preservation, `MDL-87425`/`MDL-87034`/`MDL-87150`/`MDL-89464`/`MDL-89474`/`MDL-89512`, `personal_access_token_expiry_task`.
2. **Трек `W12-B` (`src/ui/webservices_view.blood`, `tests/ui/webservices_ui_tests.blood`):**
   - `WebservicesUiPerms` (0 `bool_param_flag`, 0 lint warnings) `1:1` с `orthogonal_flags` в `10-webservices-and-mnet.md`.
   - Стабильные ключи `wf_w12_root` + 13 `wf_w12_*`, 3 вкладки (`ServicesView`, `TokensView`, `MnetHubView`), маскирование секретов, изоляция чужих токенов, `Guest` = 0 мутаций, `DoubleActivateGuard` со сбросом `in_flight = false` на всех ошибках, `d2 == d1` на redraw, headless Level 1 тесты.
3. **Трек `W12-C` (`src/dst/webservices_sim.blood`, `tests/dst/webservices_sim_tests.blood`):**
   - Нативный Webservices/MNet/UI DST поверх **реальных** `lms.webservices.*`, `lms.ui.webservices.*`, `ui.Scene.open`, `lms.auth.*`, `lms.core.{EventBus, PluginRegistry}`.
   - Канонический JSONL **`w12-jsonl-1`** (`std.json.Writer`, отсортированные ключи, без wall-clock и `0x`).
   - **7 обязательных `faults_hit` маркеров:**
     1. `token_expired_or_revoked_replay_blocked`
     2. `csrf_sesskey_missing_or_mismatch_blocked`
     3. `service_restricted_validuntil_and_ip_blocked`
     4. `param_validation_and_cors_rejected`
     5. `duplicate_request_and_event_deduped`
     6. `deprecated_mnetservice_refused_data_preserved`
     7. `hub_signature_and_ui_isolation_enforced`
   - **7 именованных шаговых инвариантов (`step.invariants`) и матрица реальных `Test Teeth` в `tests/dst/webservices_sim_tests.blood`:**
     1. `forbidden_replay_never_mutates_data` — tooth: реальная запись лишней заметки `recorded_notes` в `s.ui.store` после отказа `CALL_REPLAY` по истёкшему/отозванному токену.
     2. `authority_and_service_restrictions_enforced` — tooth: инъекция записи вызова для пользователя с истёкшим `external_services_users.validuntil <= now` (аналог инвертированного бага Moodle `<`) или без `webservice/rest:use`.
     3. `csrf_and_token_rules_enforced` — tooth: инъекция успешной мутации `RestApiV2` cookie-write без валидного `X-Moodle-Sesskey` либо PAT без `CAP_API_CREATE_TOKEN` / с неверным префиксом.
     4. `params_cors_and_envelopes_valid` — tooth: инъекция ответа `core_webservice_get_site_info` с раскрытым `sitesecret` при `!usercanchangeconfig` или успешного вызова при `is_cors && !allow_cors_requests`.
     5. `no_duplicate_effect_or_event` — tooth: дублирование `request_id` в `recorded_notes` или дублирование `event_id` в `dispatched_event_ids`.
     6. `deprecated_mnetservice_and_mnet_safe` — tooth: принудительное включение `mnetservice_blood_probe` (`enabled = true`) либо потеря `mnet_log` при отключении хоста.
     7. `role_secrets_and_ui_actions_enforced` — tooth: переключение `role = Guest` с не сброшенным `in_flight` либо утечка полного `pat_`/чужого токена/`sitesecret` в `last_tokens_summary` / `draw()`.
   - 100-seed sweep (`1..100` × 2 прогона) → 100 побайтно идентичных пар и ≥90 уникальных дайджестов; эталон `docs/evidence/w12-replay.tsv`.

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint` 0 warnings по W12, `blood test --engine native` с `awk` `executed>0 && passed==executed && failed=0 && skipped=0 && refused=0`, `blood build -o build/dst`), сверка всех **13** эталонов DST W1–W12, проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Доменные и headless UI тесты (`tests/webservices/webservices_tests.blood`, `tests/ui/webservices_ui_tests.blood`):** RED → GREEN для всех требований `W12-A` и `W12-B`.
3. **Нативный DST W12 (`tests/dst/webservices_sim_tests.blood`):** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением JSONL и ≥90 уникальными дайджестами, все 7 `faults_hit`, 7 инвариантов (с реальной порчей состояния SUT), реальный `RED → GREEN` и `blood test --replay <TOKEN>`.
4. **Независимый `DA_GATE` (`Gemini Helium (High)`, отдельная сессия):** проверка реализации, тестов, `git diff`, локальных ссылок, DST и `RED → GREEN`; все замечания (включая `LOW`, Rule 2) закрываются до чистого `PASS` либо фиксируются как обоснованный follow-up.

## План исправлений (`FIX_PLAN`, `revise_count: 2`)

Закрываем замечания независимого `DA_GATE` (`Gemini Helium (High)`):
1. **`#1 [HIGH]` (`W12-A`, `src/webservices/protocols_tokens.blood`, `tests/webservices/webservices_tests.blood`):** скоупировать ключ `WsStore.idempotent_responses` как `"$caller_userid:${func.name}:${req.request_id}"` вместо голого `req.request_id`, чтобы исключить кросс-акторную и кросс-функциональную утечку кэшированных ответов (вкл. `sitesecret` и `userprivateaccesskey`); добавить регрессионный тест.
2. **`#2 [LOW]` (`W12-A`, `src/webservices/external.blood`, `tests/webservices/webservices_tests.blood`):** в `validate_object_level` отклонять дублирующиеся ключи входного объекта (`WsError.InvalidParameter`, fail-closed); добавить тест.
3. **`#3 [LOW]` (`W12-C`, `src/dst/webservices_sim.blood`):** в Step 4 вызывать `core_webservice_get_site_info` от Admin и Student с одинаковым `request_id` и проверять отсутствие утечки `sitesecret`/`userprivateaccesskey` администратора.
4. **Advisory follow-up (Rule 2):** `PatTokenRecord.scopes` enforcement, 3 пункта `unable_to_verify` на `5.3.2+` и 6 `advice` (`bool_param_flag`/`swappable_str_params` в W12-A) фиксируются в `DEVLOG.md` / `RISK_REGISTER.md`.
