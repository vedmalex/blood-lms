# 02 — Аутентификация, роли/контексты, токены, CSRF и приватность (`02-auth-roles-privacy`)

Декларативный state-machine воркфлоу для волны W4 (`pkg/ui` экран `lms.ui.auth`, `ui-workflow-qa` Level 1 и Auth/UI DST).

```yaml
workflow_id: 02-auth-roles-privacy
version: "1.0.0"
initial_state: LoggedOut
default_unlisted_roles: read_only_or_hidden
states:
  - LoggedOut
  - Authenticated
  - ReauthRequired
transitions:
  - from: LoggedOut
    event: LOGIN_SUBMIT
    to: Authenticated
    guards: [isUserActive, isPasswordValidArgon2]
    effects: ["create session via lms.core.SessionContract + sesskey", "enable role-based wf_w4_* actions"]
  - from: Authenticated
    event: LOGOUT
    to: LoggedOut
    guards: []
    effects: ["revoke session immediately", "clear form and sensitive state"]
  - from: Authenticated
    event: SESSION_OR_ROLE_REVOKED_MID_FORM
    to: ReauthRequired
    guards: []
    effects: ["block pending write without mutation", "require wf_w4_reauth_confirm"]
  - from: ReauthRequired
    event: REAUTH_CONFIRM
    to: Authenticated
    guards: [isUserActive, isPasswordValidArgon2]
    effects: ["issue fresh session + sesskey", "re-check current capabilities"]
  - from: ReauthRequired
    event: LOGOUT
    to: LoggedOut
    guards: []
    effects: ["clear session"]
  - from: Authenticated
    event: PROFILE_SAVE
    to: Authenticated
    guards: [isSessionValid, isCsrfValid, hasRoleAuthenticated]
    effects: ["update user profile"]
  - from: Authenticated
    event: ROLE_ASSIGN
    to: Authenticated
    guards: [isSessionValid, isCsrfValid, hasRoleAdmin]
    effects: ["assign role in target context"]
  - from: Authenticated
    event: ROLE_REVOKE
    to: Authenticated
    guards: [isSessionValid, isCsrfValid, hasRoleAdmin]
    effects: ["revoke role in target context"]
  - from: Authenticated
    event: TOKEN_CREATE
    to: Authenticated
    guards: [isSessionValid, isCsrfValid, hasCapApiCreateToken]
    effects: ["issue RestApiToken with sanitized service"]
  - from: Authenticated
    event: TOKEN_REVOKE
    to: Authenticated
    guards: [isSessionValid, isCsrfValid, hasRoleAuthenticated]
    effects: ["revoke active RestApiToken"]
  - from: Authenticated
    event: PRIVACY_EXPORT
    to: Authenticated
    guards: [isSessionValid, hasRoleAuthenticated]
    effects: ["export user JSON without 5 secrets"]
  - from: Authenticated
    event: PRIVACY_DELETE
    to: LoggedOut
    guards: [isSessionValid, isCsrfValid, hasRoleAuthenticated]
    effects: ["anonymize PII", "revoke all sessions, tokens, consents", "mark user Deleted"]
```

## Состав элементов форм и зависимости (`form_spec`)

```yaml
form_id: wf_w4_auth_and_profile
elements:
  - key: wf_w4_login_submit
    kind: button
    a11y_role: button
    visible_when: [state == LoggedOut]
  - key: wf_w4_reauth_confirm
    kind: button
    a11y_role: button
    visible_when: [state == ReauthRequired]
  - key: wf_w4_profile_save
    kind: button
    a11y_role: button
    visible_when: [state == Authenticated, role != Guest]
  - key: wf_w4_role_assign
    kind: button
    a11y_role: button
    visible_when: [state == Authenticated, role == Admin]
  - key: wf_w4_role_revoke
    kind: button
    a11y_role: button
    visible_when: [state == Authenticated, role == Admin]
  - key: wf_w4_token_create
    kind: button
    a11y_role: button
    visible_when: [state == Authenticated, hasCapApiCreateToken]
  - key: wf_w4_token_revoke
    kind: button
    a11y_role: button
    visible_when: [state == Authenticated, role != Guest]
  - key: wf_w4_privacy_export
    kind: button
    a11y_role: button
    visible_when: [state == Authenticated, role != Guest]
  - key: wf_w4_privacy_delete
    kind: button
    a11y_role: button
    visible_when: [state == Authenticated, role != Guest]
element_dependencies:
  - source: auth_state
    target: [wf_w4_profile_save, wf_w4_role_assign, wf_w4_role_revoke, wf_w4_token_create, wf_w4_token_revoke, wf_w4_privacy_export, wf_w4_privacy_delete]
    rule: "when state != Authenticated (LoggedOut or ReauthRequired) -> all mutating controls hidden/disabled (fail-closed)"
  - source: role
    target: [wf_w4_role_assign, wf_w4_role_revoke]
    rule: "visible/enabled only for Admin; Guest (unlisted) has zero mutating controls"
```
