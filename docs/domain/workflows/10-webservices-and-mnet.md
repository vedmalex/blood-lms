# 10 — Внешние функции, веб-службы, токены/CSRF, Hub и совместимость MNet (`10-webservices-and-mnet`)

Декларативный state-machine воркфлоу для волны W12 (`pkg/ui` экран `lms.ui.webservices`, `ui-workflow-qa` Level 1 и Webservices/MNet/UI DST).

```yaml
workflow_id: 10-webservices-and-mnet
version: "1.0.0"
initial_state: ServicesView
orthogonal_flags:
  - actor_valid: false                 # actor_id > 0 && role != Guest && user.status == Active && !unconfirmed_users.contains(actor_id)
  - is_webservices_enabled: false      # cfg.enable_webservices == true && !cfg.maintenance_mode
  - is_mnet_enabled: false             # cfg.enable_mnet == true (управляет доступностью MNET_HOST_TOGGLE)
  - can_manage_services: false         # actor_valid && has_capability("moodle/site:config")
  - can_create_pat: false              # actor_valid && has_capability("moodle/api:createtoken") (НИКОГДА legacy moodle/webservice:createtoken)
  - can_manage_all_tokens: false       # derived-источник для can_revoke_selected_token: actor_valid && (has_capability("moodle/webservice:managealltokens") || has_capability("moodle/site:config"))
  - can_manage_mnet: false             # actor_valid && has_capability("moodle/site:config")
  - can_manage_hub: false              # actor_valid && has_capability("moodle/site:config")
  - has_selected_service: false        # selected_service_id.is_some()
  - has_selected_service_user: false   # selected_service_id.is_some() && selected_service_user_id.is_some()
  - has_selected_token: false          # selected_token_id.is_some() и токен видим актору (владелец или can_manage_all_tokens)
  - is_token_owner: false              # derived-источник для can_revoke_selected_token: selected_token.userid == actor_id
  - can_revoke_selected_token: false   # has_selected_token && !selected_token.revoked && (is_token_owner || can_manage_all_tokens)
  - has_selected_host: false           # selected_host_id.is_some()
  - has_selected_hub: false            # selected_hub_id.is_some()
  - in_flight: false                   # DoubleActivateGuard: ВСЕГДА сбрасывается в false при завершении или ошибке
default_unlisted_roles: read_only_or_hidden
states:
  - ServicesView
  - TokensView
  - MnetHubView
# Примечание: при !actor_valid (Guest / неактивный / неподтверждённый пользователь) экран остаётся read-only внутри wf_w12_root со всеми 13 wf_w12_* отключёнными.
# Маппинг гардов на orthogonal_flags: isActorValid->actor_valid, isNotInFlight->!in_flight,
# isWebservicesEnabled->is_webservices_enabled, isMnetEnabled->is_mnet_enabled, canManageServices->can_manage_services,
# canCreatePat->can_create_pat, canManageMnet->can_manage_mnet, canManageHub->can_manage_hub,
# hasSelectedService->has_selected_service, hasSelectedServiceUser->has_selected_service_user,
# hasSelectedToken->has_selected_token, canRevokeSelectedToken->can_revoke_selected_token,
# hasSelectedHost->has_selected_host, hasSelectedHub->has_selected_hub.
# (is_token_owner и can_manage_all_tokens — derived-источники, сворачиваемые в has_selected_token и can_revoke_selected_token.)
transitions:
  - from: [ServicesView, TokensView, MnetHubView]
    event: TAB_SERVICES
    to: ServicesView
    guards: [isActorValid, isNotInFlight]
    effects: ["switch active screen section to Services & Protocols", "reset in_flight = false"]
  - from: [ServicesView, TokensView, MnetHubView]
    event: TAB_TOKENS
    to: TokensView
    guards: [isActorValid, isNotInFlight]
    effects: ["switch active screen section to Tokens & Replay", "reset in_flight = false"]
  - from: [ServicesView, TokensView, MnetHubView]
    event: TAB_MNET_HUB
    to: MnetHubView
    guards: [isActorValid, isNotInFlight]
    effects: ["switch active screen section to MNet & Hub", "reset in_flight = false"]
  - from: ServicesView
    event: SERVICE_TOGGLE
    to: ServicesView
    guards: [isActorValid, canManageServices, hasSelectedService, isNotInFlight]
    effects: ["toggle external_services.enabled", "emit webservice_service_updated", "reset in_flight = false"]
  - from: ServicesView
    event: SERVICE_RESTRICT_TOGGLE
    to: ServicesView
    guards: [isActorValid, canManageServices, hasSelectedService, isNotInFlight]
    effects: ["toggle external_services.restrictedusers", "emit webservice_service_updated", "reset in_flight = false"]
  - from: ServicesView
    event: SERVICE_USER_REVOKE
    to: ServicesView
    guards: [isActorValid, canManageServices, hasSelectedServiceUser, isNotInFlight]
    effects: ["remove user from external_services_users", "emit webservice_service_user_removed", "reset in_flight = false"]
  - from: ServicesView
    event: PROTOCOL_TOGGLE
    to: ServicesView
    guards: [isActorValid, canManageServices, isNotInFlight]
    effects: ["toggle REST or SOAP protocol enabled flag; XML-RPC remains permanently unsupported", "reset in_flight = false"]
  - from: TokensView
    event: TOKEN_CREATE
    to: TokensView
    guards: [isActorValid, canCreatePat, isNotInFlight]
    effects: ["issue personal access token (pat_ prefix, moodle/api:createtoken strictly required, never legacy moodle/webservice:createtoken)", "emit webservice_token_created", "reset in_flight = false"]
  - from: TokensView
    event: TOKEN_REVOKE
    to: TokensView
    guards: [isActorValid, hasSelectedToken, canRevokeSelectedToken, isNotInFlight]
    effects: ["revoke selected PAT or classic WS token immediately (owner or can_manage_all_tokens); subsequent replays fail with TokenRevoked and 0 mutations", "reset in_flight = false"]
  - from: TokensView
    event: CALL_REPLAY
    to: TokensView
    guards: [isActorValid, isWebservicesEnabled, hasSelectedToken, isNotInFlight]
    effects: ["dispatch or replay selected WS request enforcing CSRF (RestApiV2 cookie writes), token expiry/revocation, protocol cap, service validuntil > now, IP, CORS, param schema; forbidden action never mutates data", "emit webservice_function_called or webservice_login_failed", "reset in_flight = false"]
  - from: MnetHubView
    event: MNET_HOST_TOGGLE
    to: MnetHubView
    guards: [isActorValid, isMnetEnabled, canManageMnet, hasSelectedHost, isNotInFlight]
    effects: ["toggle mnet_host deleted/active flag preserving historical mnet_log and mnet_sso_access_control rows; revoke active mnet_session rows on disable", "reset in_flight = false"]
  - from: MnetHubView
    event: MNETSERVICE_PROBE_ENABLE
    to: MnetHubView
    guards: [isActorValid, canManageMnet, isNotInFlight]
    effects: ["attempt to enable deprecated mnetservice_blood_probe; ALWAYS refused with DeprecatedPluginRefused while preserving plugin disabled state and stored data", "reset in_flight = false"]
  - from: MnetHubView
    event: HUB_CONFIRM
    to: MnetHubView
    guards: [isActorValid, canManageHub, hasSelectedHub, isNotInFlight]
    effects: ["confirm registration_hubs entry; if immediate full-payload update succeeds return true (0 adhoc tasks); if it fails and hub remains registered return false and queue adhoc \\core\\task\\complete_hub_registration_task", "reset in_flight = false"]
```

## Стабильные ключи интерфейса (`wf_w12_*`)

| Ключ | Область | Назначение |
|---|---|---|
| `wf_w12_root` | `region` | Корневой контейнер экрана управления веб-службами, токенами, MNet и Hub |
| `wf_w12_tab_services` | nav | Переключение на вкладку «Службы и протоколы» (`TAB_SERVICES`) |
| `wf_w12_tab_tokens` | nav | Переключение на вкладку «Токены и повтор запроса» (`TAB_TOKENS`) |
| `wf_w12_tab_mnet_hub` | nav | Переключение на вкладку «MNet и Hub» (`TAB_MNET_HUB`) |
| `wf_w12_service_toggle` | services | Включение / отключение внешней службы (`SERVICE_TOGGLE`) |
| `wf_w12_service_restrict_toggle` | services | Переключение режима `restrictedusers` выбранной службы (`SERVICE_RESTRICT_TOGGLE`) |
| `wf_w12_service_user_revoke` | services | Отзыв допуска пользователя к ограниченной службе (`SERVICE_USER_REVOKE`) |
| `wf_w12_protocol_toggle` | services | Включение / отключение протокола `webservice_rest` / `webservice_soap` (`PROTOCOL_TOGGLE`) |
| `wf_w12_token_create` | tokens | Выпуск personal access token (`moodle/api:createtoken`, `TOKEN_CREATE`) |
| `wf_w12_token_revoke` | tokens | Отзыв токена (`TOKEN_REVOKE`) |
| `wf_w12_call_replay` | tokens | Вызов / повтор запроса по выбранному токену с перепроверкой полномочий (`CALL_REPLAY`) |
| `wf_w12_mnet_host_toggle` | mnet/hub | Включение / отключение узла MNet с сохранением журналов (`MNET_HOST_TOGGLE`) |
| `wf_w12_mnetservice_probe_enable` | mnet/hub | Попытка включения устаревшего `mnetservice` (штатный отказ и сохранность данных, `MNETSERVICE_PROBE_ENABLE`) |
| `wf_w12_hub_confirm` | mnet/hub | Подтверждение регистрации Hub (с условной постановкой adhoc-задачи при сбое немедленной отправки, `HUB_CONFIRM`) |

## Матрица `UI_ACTIONS` (`1:1` с `transitions`; `default_unlisted_roles: read_only_or_hidden`)

| Условие | Роль | Доступные действия (`required_actions` — каждое строго при выполнении его условия) | Запрещённые действия (`forbidden_actions`) |
|---|---|---|---|
| `!actor_valid` или `in_flight == true` | `Guest` / неактивный / `in_flight` | — | все 13 `wf_w12_*` |
| `actor_valid`, `!in_flight` | `Student` | **nav:** `wf_w12_tab_services`, `wf_w12_tab_tokens`, `wf_w12_tab_mnet_hub`; **TokensView:** `wf_w12_token_create` (if `can_create_pat`), `wf_w12_token_revoke` (if `has_selected_token && can_revoke_selected_token`, только собственный токен), `wf_w12_call_replay` (if `is_webservices_enabled && has_selected_token`, только собственный токен) | `wf_w12_service_toggle`, `wf_w12_service_restrict_toggle`, `wf_w12_service_user_revoke`, `wf_w12_protocol_toggle`, `wf_w12_mnet_host_toggle`, `wf_w12_mnetservice_probe_enable`, `wf_w12_hub_confirm` |
| `actor_valid`, `!in_flight` | `Teacher` | **nav:** `wf_w12_tab_services`, `wf_w12_tab_tokens`, `wf_w12_tab_mnet_hub`; **TokensView:** `wf_w12_token_create` (if `can_create_pat`), `wf_w12_token_revoke` (if `has_selected_token && can_revoke_selected_token`, только собственный токен), `wf_w12_call_replay` (if `is_webservices_enabled && has_selected_token`, только собственный токен) | `wf_w12_service_toggle`, `wf_w12_service_restrict_toggle`, `wf_w12_service_user_revoke`, `wf_w12_protocol_toggle`, `wf_w12_mnet_host_toggle`, `wf_w12_mnetservice_probe_enable`, `wf_w12_hub_confirm` |
| `actor_valid`, `!in_flight` | `Admin` (`can_manage_services`) | все действия `Teacher` + **ServicesView:** `wf_w12_service_toggle` (if `can_manage_services && has_selected_service`), `wf_w12_service_restrict_toggle` (if `can_manage_services && has_selected_service`), `wf_w12_service_user_revoke` (if `can_manage_services && has_selected_service_user`), `wf_w12_protocol_toggle` (if `can_manage_services`); **TokensView:** `wf_w12_token_revoke` (if `has_selected_token && can_revoke_selected_token`, любой токен при `can_manage_all_tokens`); **MnetHubView:** `wf_w12_mnet_host_toggle` (if `is_mnet_enabled && can_manage_mnet && has_selected_host`), `wf_w12_mnetservice_probe_enable` (if `can_manage_mnet`), `wf_w12_hub_confirm` (if `can_manage_hub && has_selected_hub`) | — |

## Обязательная изоляция секретов и отказ при истечении полномочий

1. **Маскирование секретов в `draw()` и summary-буферах:** полные значения `external_tokens.token`, `privatetoken`, `rest_api_tokens.token`, `registration_hubs.secret` и `sitesecret` **никогда** не выводятся не-администраторам или чужим пользователям; в списках токенов показывается только маска (`pat_****<last4>` / `tok_****<last4>`). `sitesecret` возвращается из `core_webservice_get_site_info` и отображается **только** при `usercanchangeconfig == true` (`moodle/site:config`).
2. **Изоляция чужих токенов:** `Student` и `Teacher` видят и могут отзывать исключительно собственные токены (`userid == actor_id`). `selected_token_id`, указывающий на чужой токен, даёт `has_selected_token = false` для не-менеджеров.
3. **Запрет мутации при истечении/отзыве полномочий:** `CALL_REPLAY` проверяет `enable_webservices`, `!maintenance_mode`, `Csrf` (для `RestApiV2` cookie writes), актуальный срок и статус токена (`!revoked && (validuntil == 0 || now < validuntil)`), `webservice/{rest|soap}:use`, `service.enabled`, `restrictedusers` (`validuntil == 0 || validuntil > now`), IP и `capabilities` **до** любой мутации и до возврата дедуплицированного кэшированного ответа `request_id`.
4. **Сохранность данных `mnetservice` и MNet:** `MNETSERVICE_PROBE_ENABLE` всегда завершается `DeprecatedPluginRefused`, не меняя `enabled == false` и не стирая `PluginRegistry.get_data`; отключение узла `MNET_HOST_TOGGLE` отзывает активные `mnet_session`, но сохраняет `mnet_log` и `mnet_sso_access_control`.
5. **Состав `form_spec` и `element_dependencies`:**
   - **`form_spec` (`wf_w12_inputs`):**
     - `pending_pat_name: str`, `pending_pat_expiry_days: u64` (пресеты `[7, 30, 60, 90, 365]`, default `30`), `pending_pat_scopes: str`
     - `pending_protocol: WsProtocol` (`Rest` | `Soap`; `XmlRpc` всегда отклонён)
     - `pending_replay_request_id: str`, `pending_replay_method: HttpMethod`, `pending_replay_csrf: Option<str>`, `pending_replay_ip: str`
     - `pending_hub_full_payload_sent: bool` (моделирует обе ветки `confirm_registration`)
   - **`element_dependencies` (1:1 с `orthogonal_flags`):**
     - `source: actor_valid` → все 13 `wf_w12_*`: при `false` все элементы скрыты/отключены (fail-closed).
     - `source: in_flight` → все 13 `wf_w12_*`: при `true` повторная активация блокируется (`DoubleActivateGuard`), а на каждом завершении или ошибке `in_flight` безусловно сбрасывается в `false`.
     - `source: can_manage_services` → `wf_w12_service_toggle`, `wf_w12_service_restrict_toggle`, `wf_w12_service_user_revoke`, `wf_w12_protocol_toggle`.
     - `source: has_selected_service` → `wf_w12_service_toggle`, `wf_w12_service_restrict_toggle`; `source: has_selected_service_user` → `wf_w12_service_user_revoke`.
     - `source: can_create_pat` → `wf_w12_token_create`.
     - `source: has_selected_token`, `can_revoke_selected_token` (derived из `is_token_owner || can_manage_all_tokens`) → `wf_w12_token_revoke`.
     - `source: is_webservices_enabled`, `has_selected_token` → `wf_w12_call_replay`.
     - `source: is_mnet_enabled`, `can_manage_mnet`, `has_selected_host` → `wf_w12_mnet_host_toggle`; `source: can_manage_mnet` → `wf_w12_mnetservice_probe_enable`.
     - `source: can_manage_hub`, `has_selected_hub` → `wf_w12_hub_confirm`.
