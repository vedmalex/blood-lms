# Канонический контракт доступности UI-действий (`UI_ACTIONS`)

> Машиночитаемый контракт для `ui-workflow-qa` Level 1 (`tests/ui/ui_tests.blood`) и UI DST (`src/dst/ui_sim.blood`).
> Источники истины: [`01-profile-and-ui-shell.md`](01-profile-and-ui-shell.md), [`GUARDS.md`](GUARDS.md), [`ENTITIES.md`](ENTITIES.md).

## Общие правила

1. **Конвенция ключей `ui.key`:** `wf_w3_<action_snake_case>` (проектное отображение `wf_<NN>_<action>`).
2. **Политика для неперечисленных ролей:** `default_unlisted_roles: read_only_or_hidden` (ноль мутирующих кнопок).
3. **Семантика `when:` + `guard`:** действие из `required_actions` обязано быть отрендерено и активно **тогда и только тогда**, когда выполняются `when:` и все `guard`; при нарушении — скрыто или `disabled`.

---

## 01-profile-and-ui-shell

```yaml
workflow_id: 01-profile-and-ui-shell
default_unlisted_roles: read_only_or_hidden
empty_state_rules:
  admin:
    blocking_placeholder_allowed: false
    required_actions: [wf_w3_form_submit, wf_w3_admin_mutate]
    note: "Пустая таблица при Ready показывает CTA создания/инициализации."
  teacher:
    blocking_placeholder_allowed: false
    required_actions: [wf_w3_form_submit]
    note: "Пустая таблица при Ready показывает CTA добавления записи."
  student:
    blocking_placeholder_allowed: true
    required_actions: []
    note: "Пустая таблица показывает read-only сообщение."
  guest:
    blocking_placeholder_allowed: true
    required_actions: []
    note: "Гость видит read-only подсказку без мутирующих кнопок."

role_ui_matrix:
  Ready:
    admin:
      required_actions:
        - { key: wf_w3_theme_next, event: NEXT_THEME, guards: [isProfileReady] }
        - { key: wf_w3_locale_next, event: NEXT_LOCALE, guards: [isProfileReady] }
        - { key: wf_w3_motion_next, event: NEXT_MOTION, guards: [isProfileReady] }
        - { key: wf_w3_form_submit, event: SUBMIT_FORM, guards: [isProfileReady, hasRoleTeacherOrAdmin] }
        - { key: wf_w3_table_sort, event: TOGGLE_SORT, guards: [isProfileReady, hasRoleAuthenticated] }
        - { key: wf_w3_table_next_page, event: TABLE_NEXT_PAGE, guards: [isProfileReady, hasRoleAuthenticated] }
        - { key: wf_w3_table_prev_page, event: TABLE_PREV_PAGE, guards: [isProfileReady, hasRoleAuthenticated] }
        - { key: wf_w3_admin_mutate, event: ADMIN_MUTATE, guards: [isProfileReady, hasRoleAdmin] }
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_profile_retry]
    teacher:
      required_actions:
        - { key: wf_w3_theme_next, event: NEXT_THEME, guards: [isProfileReady] }
        - { key: wf_w3_locale_next, event: NEXT_LOCALE, guards: [isProfileReady] }
        - { key: wf_w3_motion_next, event: NEXT_MOTION, guards: [isProfileReady] }
        - { key: wf_w3_form_submit, event: SUBMIT_FORM, guards: [isProfileReady, hasRoleTeacherOrAdmin] }
        - { key: wf_w3_table_sort, event: TOGGLE_SORT, guards: [isProfileReady, hasRoleAuthenticated] }
        - { key: wf_w3_table_next_page, event: TABLE_NEXT_PAGE, guards: [isProfileReady, hasRoleAuthenticated] }
        - { key: wf_w3_table_prev_page, event: TABLE_PREV_PAGE, guards: [isProfileReady, hasRoleAuthenticated] }
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_admin_mutate, wf_w3_profile_retry]
    student:
      required_actions:
        - { key: wf_w3_theme_next, event: NEXT_THEME, guards: [isProfileReady] }
        - { key: wf_w3_locale_next, event: NEXT_LOCALE, guards: [isProfileReady] }
        - { key: wf_w3_motion_next, event: NEXT_MOTION, guards: [isProfileReady] }
        - { key: wf_w3_table_sort, event: TOGGLE_SORT, guards: [isProfileReady, hasRoleAuthenticated] }
        - { key: wf_w3_table_next_page, event: TABLE_NEXT_PAGE, guards: [isProfileReady, hasRoleAuthenticated] }
        - { key: wf_w3_table_prev_page, event: TABLE_PREV_PAGE, guards: [isProfileReady, hasRoleAuthenticated] }
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_form_submit, wf_w3_admin_mutate, wf_w3_profile_retry]
    guest:
      required_actions:
        - { key: wf_w3_theme_next, event: NEXT_THEME, guards: [isProfileReady] }
        - { key: wf_w3_locale_next, event: NEXT_LOCALE, guards: [isProfileReady] }
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_motion_next, wf_w3_table_sort, wf_w3_table_next_page, wf_w3_table_prev_page, wf_w3_form_submit, wf_w3_admin_mutate, wf_w3_profile_retry]
  Installing:
    admin:
      required_actions:
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_theme_next, wf_w3_locale_next, wf_w3_motion_next, wf_w3_table_sort, wf_w3_table_next_page, wf_w3_table_prev_page, wf_w3_form_submit, wf_w3_admin_mutate, wf_w3_profile_retry]
    teacher:
      required_actions:
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_theme_next, wf_w3_locale_next, wf_w3_motion_next, wf_w3_table_sort, wf_w3_table_next_page, wf_w3_table_prev_page, wf_w3_form_submit, wf_w3_admin_mutate, wf_w3_profile_retry]
    student:
      required_actions:
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_theme_next, wf_w3_locale_next, wf_w3_motion_next, wf_w3_table_sort, wf_w3_table_next_page, wf_w3_table_prev_page, wf_w3_form_submit, wf_w3_admin_mutate, wf_w3_profile_retry]
    guest:
      required_actions:
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_theme_next, wf_w3_locale_next, wf_w3_motion_next, wf_w3_table_sort, wf_w3_table_next_page, wf_w3_table_prev_page, wf_w3_form_submit, wf_w3_admin_mutate, wf_w3_profile_retry]
  Incompatible:
    admin:
      required_actions:
        - { key: wf_w3_profile_retry, event: RETRY_PROFILE, guards: [isProfileIncompatible] }
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_theme_next, wf_w3_locale_next, wf_w3_motion_next, wf_w3_table_sort, wf_w3_table_next_page, wf_w3_table_prev_page, wf_w3_form_submit, wf_w3_admin_mutate]
    teacher:
      required_actions:
        - { key: wf_w3_profile_retry, event: RETRY_PROFILE, guards: [isProfileIncompatible] }
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_theme_next, wf_w3_locale_next, wf_w3_motion_next, wf_w3_table_sort, wf_w3_table_next_page, wf_w3_table_prev_page, wf_w3_form_submit, wf_w3_admin_mutate]
    student:
      required_actions:
        - { key: wf_w3_profile_retry, event: RETRY_PROFILE, guards: [isProfileIncompatible] }
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_theme_next, wf_w3_locale_next, wf_w3_motion_next, wf_w3_table_sort, wf_w3_table_next_page, wf_w3_table_prev_page, wf_w3_form_submit, wf_w3_admin_mutate]
    guest:
      required_actions:
        - { key: wf_w3_profile_retry, event: RETRY_PROFILE, guards: [isProfileIncompatible] }
        - { key: wf_w3_help_toggle, event: TOGGLE_HELP, guards: [] }
      forbidden_actions: [wf_w3_theme_next, wf_w3_locale_next, wf_w3_motion_next, wf_w3_table_sort, wf_w3_table_next_page, wf_w3_table_prev_page, wf_w3_form_submit, wf_w3_admin_mutate]
```
