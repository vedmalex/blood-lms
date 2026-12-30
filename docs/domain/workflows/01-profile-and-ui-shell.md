# 01 — Профиль БД, оболочка UI, формы и таблицы (`01-profile-and-ui-shell`)

Декларативный state-machine воркфлоу для волны W3 (нативный `pkg/ui`, `ui-workflow-qa` Level 1 и UI DST).

```yaml
workflow_id: 01-profile-and-ui-shell
version: "1.0.0"
initial_state: Installing
states:
  - Installing
  - Ready
  - Incompatible
transitions:
  - from: Installing
    event: PROFILE_VERIFIED
    to: Ready
    guards: []
    effects: ["enable role-based UI actions per UI_ACTIONS.md"]
  - from: Installing
    event: PROFILE_MISMATCH
    to: Incompatible
    guards: []
    effects: ["block all mutating actions for all roles", "show diagnostic error"]
  - from: Incompatible
    event: RETRY_PROFILE
    to: Installing
    guards: [isProfileIncompatible]
    effects: ["re-run verify_profile without auto-fallback"]
  - from: Ready
    event: NEXT_THEME
    to: Ready
    guards: [isProfileReady]
    effects: ["cycle Light -> Dark -> HighContrast"]
  - from: Ready
    event: NEXT_LOCALE
    to: Ready
    guards: [isProfileReady]
    effects: ["cycle En(Ltr) -> Ru(Ltr) -> Ar(Rtl)"]
  - from: Ready
    event: NEXT_MOTION
    to: Ready
    guards: [isProfileReady]
    effects: ["cycle Full -> Reduced -> Instant"]
  - from: Ready
    event: SUBMIT_FORM
    to: Ready
    guards: [isProfileReady, hasRoleTeacherOrAdmin]
    effects: ["if !isFormValid -> focus first invalid field; else increment submitted_count"]
  - from: Ready
    event: ADMIN_MUTATE
    to: Ready
    guards: [isProfileReady, hasRoleAdmin]
    effects: ["apply admin mutation"]
  - from: Ready
    event: TOGGLE_SORT
    to: Ready
    guards: [isProfileReady, hasRoleAuthenticated]
    effects: ["stable sort Asc <-> Desc with id tie-breaker"]
  - from: Ready
    event: APPLY_RESPONSE
    to: Ready
    guards: [isLatestResponseSeq]
    effects: ["update state; stale seq dropped without mutation"]
```

## Канонические пользовательские последовательности (для `blood-ui-testing` и `ui-workflow-qa`)

1. **Запуск и диагностика профиля:** `Installing → Incompatible` (проверка блокировки `wf_w3_form_submit`/`wf_w3_admin_mutate` даже для `Admin`) → `RETRY_PROFILE` → `Installing → Ready` → post-transition re-check появления `required_actions`.
2. **Клавиатурная настройка оболочки и RTL:** `Ready` → `NEXT_THEME` (`Light → Dark → HighContrast`) → `NEXT_LOCALE` (`En → Ru → Ar`, проверка `Direction.Rtl`) → `NEXT_MOTION` (`Full → Reduced → Instant`).
3. **Валидация формы и возврат фокуса:** `Ready` (`Teacher`/`Admin`) → отправка пустой формы (`SUBMIT_FORM`) → проверка ошибки и возврата фокуса на `wf_w3_form_field_title` → заполнение валидных данных → `SUBMIT_FORM` → успех.
4. **Ролевой отказ (fail-closed):** `Ready` (`Student`/`Guest`) → попытка `wf_w3_admin_mutate` / `wf_w3_form_submit` → отказ без мутации состояния.
5. **Таблица и пустое состояние:** пустая таблица (`Admin`/`Teacher` видят CTA, `Student`/`Guest` read-only) → заполненная таблица → `TOGGLE_SORT` + пагинация.

## Состав элементов форм и зависимости между элементами (`form_spec`)

```yaml
form_id: wf_w3_course_entry_form
visible_when: [isProfileReady, hasRoleTeacherOrAdmin]
elements:
  - key: wf_w3_form_field_title
    kind: text_input
    required: true
    validation: "len(trim(value)) >= 3"
    error_focus_priority: 1
    a11y_role: textbox
    depends_on: []
  - key: wf_w3_form_field_email
    kind: text_input
    required: true
    validation: "contains('@') && contains('.')"
    error_focus_priority: 2
    a11y_role: textbox
    depends_on: []
  - key: wf_w3_form_submit
    kind: button
    a11y_role: button
    enabled_when: [isProfileReady, hasRoleTeacherOrAdmin]
    on_invalid: "focus first field by error_focus_priority (wf_w3_form_field_title -> wf_w3_form_field_email)"
    on_valid: "clear field errors, increment submitted_count, append/refresh table"
element_dependencies:
  - source: profile_state
    target: [wf_w3_form_field_title, wf_w3_form_field_email, wf_w3_form_submit, wf_w3_admin_mutate]
    rule: "when profile != Ready -> all form/mutating controls hidden or disabled (fail-closed)"
  - source: role
    target: [wf_w3_form_submit]
    rule: "visible/enabled only for Admin and Teacher; hidden/disabled for Student and Guest"
  - source: role
    target: [wf_w3_admin_mutate]
    rule: "visible/enabled only for Admin when profile == Ready"
  - source: locale
    target: [wf_w3_root]
    rule: "Locale.Ar -> Direction.Rtl; Locale.En | Locale.Ru -> Direction.Ltr"
  - source: motion
    target: [scroll_container]
    rule: "Full -> smooth inertia interpolation; Reduced | Instant -> 1-step snap, velocity == 0"
  - source: table_rows.is_empty
    target: [wf_w3_table_sort, wf_w3_table_next_page, wf_w3_table_prev_page]
    rule: "empty table -> pagination disabled, CTA shown per empty_state_rules"
```
