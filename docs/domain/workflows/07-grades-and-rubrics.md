# 07 — Журнал оценок, рубрики и просмотр оценки (`07-grades-and-rubrics`)

Декларативный state-machine воркфлоу для волны W9 (`pkg/ui` экран `lms.ui.grades`, `ui-workflow-qa` Level 1 и Grades/UI DST).

```yaml
workflow_id: 07-grades-and-rubrics
version: "1.1.0"
initial_state: Ungraded
orthogonal_flags:
  - actor_valid: false               # actor_id > 0
  - has_course: false                # false при отсутствии курса, SITEID (=1), DeletionPending или скрытого курса для не-менеджера
  - course_showgrades: false         # course.showgrades == true (для Student обязательно для просмотра собственных оценок и вкладок отчётов)
  - is_enrolled_in_course: false     # Student активно записан в курс (enrol.is_enrolled(..., only_active=true))
  - is_gradable_item: false          # item.gradetype == Value || item.gradetype == Scale (ложно для None и Text)
  - is_overridable_item: false       # true для Mod / Calculated / Category|Course (при override_cat_enabled); false для Manual / Outcome
  - is_selected_grade_visible: false # !(item.hidden == 1 || (item.hidden > 1 && now < item.hidden)) && !(grade.hidden == 1 || (grade.hidden > 1 && now < grade.hidden))
  - can_grade: false                 # actor_valid && (role == Admin || (role == Teacher && actor_id == course.owner_id))
  - can_view_own_grade: false        # has_course && actor_valid && role == Student && is_enrolled_in_course && course_showgrades && is_selected_grade_visible
  - item_locked: false               # item.locked || (item.locktime > 0 && now >= item.locktime)
  - grade_locked: false              # grade.locked || (grade.locktime > 0 && now >= grade.locktime)
  - grade_overridden: false          # grade.overridden > 0
  - has_rubric_ready: false          # активный метод Rubric/Guide и definition.status == Ready
  - import_preview_ready: false      # подготовлена валидированная партия импорта grade_import_values
  - in_flight: false                 # DoubleActivateGuard: блокирует повторное нажатие; ВСЕГДА сбрасывается в false по завершении или при ошибке
default_unlisted_roles: read_only_or_hidden
states:
  - Ungraded
  - GradingDraft
  - Graded
  - Overridden
  - Locked
transitions:
  - from: Ungraded
    event: GRADE_SAVE
    to: Graded
    guards: [hasValidCourse, isActorValid, canGrade, isGradableItem, isNotOverridableItem, isItemUnlocked, isGradeUnlocked, isNotInFlight]
    effects: ["UI direct save for non-overridable item (Manual: overridden stays 0)", "store bounded grade (5-decimal scaled i64)", "append grade_grades_history(Insert)", "regrade dependent category/course/formula totals", "reset in_flight = false"]
  - from: Ungraded
    event: GRADE_SAVE
    to: Overridden
    guards: [hasValidCourse, isActorValid, canGrade, isGradableItem, isOverridableItem, isItemUnlocked, isGradeUnlocked, isNotInFlight]
    effects: ["UI final save for overridable item routes through update_final_grade (sets overridden > 0)", "store bounded grade (5-decimal scaled i64)", "append grade_grades_history(Insert)", "regrade dependent category/course/formula totals", "reset in_flight = false"]
  - from: GradingDraft
    event: GRADE_SAVE
    to: Graded
    guards: [hasValidCourse, isActorValid, canGrade, isGradableItem, isNotOverridableItem, isItemUnlocked, isGradeUnlocked, isNotInFlight]
    effects: ["finalize non-overridable grade from input or complete rubric/guide instance", "append grade_grades_history", "regrade dependents", "reset in_flight = false"]
  - from: GradingDraft
    event: GRADE_SAVE
    to: Overridden
    guards: [hasValidCourse, isActorValid, canGrade, isGradableItem, isOverridableItem, isItemUnlocked, isGradeUnlocked, isNotInFlight]
    effects: ["finalize overridable grade via update_final_grade (sets overridden > 0)", "append grade_grades_history", "regrade dependents", "reset in_flight = false"]
  - from: Graded
    event: GRADE_SAVE
    to: Graded
    guards: [hasValidCourse, isActorValid, canGrade, isGradableItem, isItemUnlocked, isGradeUnlocked, isNotOverridden, isNotInFlight]
    effects: ["update Manual/direct grade if changed at 5-decimal precision (note: domain API update_raw_grade can still refresh rawgrade when Overridden without overwriting finalgrade)", "append grade_grades_history(Update)", "regrade dependents", "reset in_flight = false"]
  - from: [Ungraded, GradingDraft, Graded]
    event: RUBRIC_APPLY
    to: Graded
    guards: [hasValidCourse, isActorValid, canGrade, isGradableItem, hasRubricReady, isItemUnlocked, isGradeUnlocked, isNotOverridden, isNotInFlight]
    effects: ["score rubric/guide fillings into bounded [grademin, grademax]", "mark grading_instance Complete", "apply penalty if configured and eligible", "update grade and regrade dependents", "reset in_flight = false"]
  - from: [Ungraded, GradingDraft, Graded]
    event: PENALTY_APPLY
    to: same
    guards: [hasValidCourse, isActorValid, canGrade, isGradableItem, isItemUnlocked, isGradeUnlocked, isNotOverridden, isNotInFlight]
    effects: ["skip if diff <= 0 or rawgrade == None or rawgrade <= grademin or finalgrade <= grademin", "resolve module->course->system gradepenalty_duedate_rule (first diff <= overdueby, else last)", "set deductedmark and clamp max(grademin, rawgrade - deductedmark) before multfactor/plusfactor", "regrade dependents", "reset in_flight = false"]
  - from: [Ungraded, GradingDraft, Graded, Overridden]
    event: GRADE_OVERRIDE
    to: Overridden
    guards: [hasValidCourse, isActorValid, canGrade, isGradableItem, isOverridableItem, isItemUnlocked, isGradeUnlocked, isNotInFlight]
    effects: ["set overridden = (now > 0 ? now : 1)", "store bounded finalgrade", "preserve manual value on subsequent regrade", "append grade_grades_history", "regrade parent totals", "reset in_flight = false"]
  - from: Overridden
    event: GRADE_OVERRIDE_CLEAR
    to: Graded
    guards: [hasValidCourse, isActorValid, canGrade, isGradableItem, isItemUnlocked, isGradeUnlocked, isNotInFlight]
    effects: ["set overridden = 0", "recompute finalgrade from rawgrade/penalty/aggregation", "append grade_grades_history", "regrade parent totals", "reset in_flight = false"]
  - from: [Ungraded, GradingDraft, Graded, Overridden]
    event: GRADE_LOCK
    to: Locked
    guards: [hasValidCourse, isActorValid, canGrade, isNotInFlight]
    effects: ["set grade.locked = true (and locktime if specified)", "forbid raw/final/rubric/import/regrade mutation while locked", "reset in_flight = false"]
  - from: Locked
    event: GRADE_UNLOCK
    to: Overridden
    guards: [hasValidCourse, isActorValid, canGrade, isItemUnlocked, isGradeOverridden, isNotInFlight]
    effects: ["clear grade.locked = false and expired locktime = 0", "restore Overridden state since grade.overridden > 0", "regrade if needsupdate", "reset in_flight = false"]
  - from: Locked
    event: GRADE_UNLOCK
    to: Graded
    guards: [hasValidCourse, isActorValid, canGrade, isItemUnlocked, isNotOverridden, hasStoredGradeValue, isNotInFlight]
    effects: ["clear grade.locked = false and expired locktime = 0", "restore Graded state since grade has stored rawgrade/finalgrade", "regrade if needsupdate", "reset in_flight = false"]
  - from: Locked
    event: GRADE_UNLOCK
    to: Ungraded
    guards: [hasValidCourse, isActorValid, canGrade, isItemUnlocked, isNotOverridden, hasNoStoredGradeValue, isNotInFlight]
    effects: ["clear grade.locked = false and expired locktime = 0", "restore Ungraded state since neither rawgrade nor finalgrade is present", "regrade if needsupdate", "reset in_flight = false"]
  - from: [Ungraded, GradingDraft, Graded, Overridden, Locked]
    event: REGRADE
    to: same
    guards: [hasValidCourse, isActorValid, canGrade, isNotInFlight]
    effects: ["recompute non-locked non-overridden items, formulas, categories, course totals", "preserve locked and overridden grades byte-for-byte", "reset in_flight = false"]
  - from: [Ungraded, GradingDraft, Graded, Overridden, Locked]
    event: IMPORT_COMMIT
    to: same
    guards: [hasValidCourse, isActorValid, canGrade, hasImportPreviewReady, isNotInFlight]
    effects: ["validate staged grade_import_values", "always skip locked rows even when override_existing == true", "respect override_existing and importonlyfeedback", "append history and regrade", "reset in_flight = false"]
  - from: [Ungraded, GradingDraft, Graded, Overridden, Locked]
    event: EXPORT_RUN
    to: same
    guards: [hasValidCourse, isActorValid, canGrade, isNotInFlight]
    effects: ["emit CSV/XML/ODS/XLS payload with formula-injection neutralization on text cells only (preserving numeric negative grades)", "update grade_grades.exported = now without touching finalgrade/timemodified", "publish grade_exported event", "reset in_flight = false"]
  - from: [Ungraded, GradingDraft, Graded, Overridden, Locked]
    event: REPORT_SWITCH
    to: same
    guards: [hasValidCourse, isActorValid, isReportVisibleForRole, isNotInFlight]
    effects: ["switch report tab (Grader/User/Overview/SingleView/History/Outcomes/Summary for manager; User/Overview only when is_enrolled_in_course && course_showgrades for Student)", "emit grade_report_viewed for the 6 Moodle plugins that declare it (not summary)", "suppress hidden grades/items for Student", "reset in_flight = false"]
  - from: [Ungraded, GradingDraft, Graded, Overridden, Locked]
    event: VIEW_OWN_GRADE
    to: same
    guards: [hasValidCourse, isActorValid, hasRoleStudent, canViewOwnGrade, isNotInFlight]
    effects: ["display own grade, percentage, letter, feedback and rubric breakdown only (no other students' data)", "emit grade_report_viewed(user)", "reset in_flight = false"]
```

## Стабильные ключи интерфейса (`wf_w9_*`)

| Ключ | Действие / элемент | Назначение |
|---|---|---|
| `wf_w9_root` | `region` | Корневой контейнер экрана журнала оценок и рубрик |
| `wf_w9_grade_save` | кнопка | Сохранение введённой оценки преподавателем (`GRADE_SAVE`; для UI-прямой оценки — `Manual`, для переопределяемых элементов — `GRADE_OVERRIDE`) |
| `wf_w9_rubric_apply` | кнопка | Применение заполненной рубрики / marking guide (`RUBRIC_APPLY`) |
| `wf_w9_grade_override` | кнопка | Ручное переопределение итоговой оценки на `is_overridable_item` (`GRADE_OVERRIDE`) |
| `wf_w9_override_clear` | кнопка | Снятие переопределения (`GRADE_OVERRIDE_CLEAR`) |
| `wf_w9_grade_lock` | кнопка | Блокировка оценки (`GRADE_LOCK`) |
| `wf_w9_grade_unlock` | кнопка | Разблокировка оценки (`GRADE_UNLOCK`) |
| `wf_w9_penalty_apply` | кнопка | Применение штрафа за просрочку (`PENALTY_APPLY`) |
| `wf_w9_regrade` | кнопка | Пересчёт категорий, формул и итогов курса (`REGRADE`) |
| `wf_w9_import_commit` | кнопка | Подтверждение импорта `grade_import_values` (`IMPORT_COMMIT`) |
| `wf_w9_export_run` | кнопка | Выгрузка отчёта (`EXPORT_RUN`) |
| `wf_w9_report_switch` | кнопка | Переключение представления отчёта (`REPORT_SWITCH`) |
| `wf_w9_view_own_grade` | кнопка | Просмотр собственной оценки студентом (`VIEW_OWN_GRADE`) |

## Матрица `UI_ACTIONS` (`default_unlisted_roles: read_only_or_hidden`)

| Условие | Роль | `required_actions` | `forbidden_actions` |
|---|---|---|---|
| `!has_course` (`None` / `SITEID` / `DeletionPending` / скрытый курс для не-менеджера) или `!actor_valid` | Любая | — | все 12 `wf_w9_*` |
| `has_course`, `in_flight == true` | Любая | — | все 12 `wf_w9_*` |
| `has_course`, `!in_flight`, `Locked` (`grade_locked`) | `Admin` / владелец `Teacher` | `wf_w9_grade_unlock` (if `!item_locked`), `wf_w9_regrade`, `wf_w9_import_commit` (if `import_preview_ready`), `wf_w9_export_run`, `wf_w9_report_switch` | `wf_w9_grade_save`, `wf_w9_rubric_apply`, `wf_w9_grade_override`, `wf_w9_override_clear`, `wf_w9_penalty_apply`, `wf_w9_grade_lock`, `wf_w9_view_own_grade` |
| `has_course`, `!in_flight`, `item_locked && !grade_locked` | `Admin` / владелец `Teacher` | `wf_w9_grade_lock`, `wf_w9_regrade`, `wf_w9_import_commit` (if `import_preview_ready`), `wf_w9_export_run`, `wf_w9_report_switch` | `wf_w9_grade_save`, `wf_w9_rubric_apply`, `wf_w9_grade_override`, `wf_w9_override_clear`, `wf_w9_penalty_apply`, `wf_w9_grade_unlock`, `wf_w9_view_own_grade` |
| `has_course`, `!in_flight`, `!item_locked && !grade_locked`, `!is_gradable_item` (`None`/`Text`) | `Admin` / владелец `Teacher` | `wf_w9_grade_lock`, `wf_w9_regrade`, `wf_w9_import_commit` (if `import_preview_ready`), `wf_w9_export_run`, `wf_w9_report_switch` | `wf_w9_grade_save`, `wf_w9_rubric_apply`, `wf_w9_grade_override`, `wf_w9_override_clear`, `wf_w9_penalty_apply`, `wf_w9_grade_unlock`, `wf_w9_view_own_grade` |
| `has_course`, `!in_flight`, `!item_locked && !grade_locked`, `is_gradable_item`, `Ungraded` / `GradingDraft` / `Graded` | `Admin` / владелец `Teacher` | `wf_w9_grade_save`, `wf_w9_rubric_apply` (if `has_rubric_ready`), `wf_w9_grade_override` (if `is_overridable_item`), `wf_w9_penalty_apply`, `wf_w9_grade_lock`, `wf_w9_regrade`, `wf_w9_import_commit` (if `import_preview_ready`), `wf_w9_export_run`, `wf_w9_report_switch` | `wf_w9_override_clear`, `wf_w9_grade_unlock`, `wf_w9_view_own_grade` |
| `has_course`, `!in_flight`, `!item_locked && !grade_locked`, `is_gradable_item`, `Overridden` | `Admin` / владелец `Teacher` | `wf_w9_grade_override` (if `is_overridable_item`), `wf_w9_override_clear`, `wf_w9_grade_lock`, `wf_w9_regrade`, `wf_w9_import_commit` (if `import_preview_ready`), `wf_w9_export_run`, `wf_w9_report_switch` | `wf_w9_grade_save`, `wf_w9_rubric_apply`, `wf_w9_penalty_apply`, `wf_w9_grade_unlock`, `wf_w9_view_own_grade` |
| `has_course`, `!in_flight`, `is_enrolled_in_course && course_showgrades` | `Student` (`actor_valid`) | `wf_w9_view_own_grade` (if `is_selected_grade_visible`), `wf_w9_report_switch` (только `User`/`Overview` для собственных оценок) | все 10 мутирующих действий преподавателя/импорта/экспорта |
| `has_course`, `!in_flight`, `!(is_enrolled_in_course && course_showgrades)` | `Student` (`actor_valid`) | — | все 12 `wf_w9_*` |
| `has_course` | не-владелец `Teacher` / `Guest` | — | все 12 `wf_w9_*` |

## Обязательная изоляция видимости и доступности

- Студент видит **исключительно** собственные строки в `User`/`Overview` и только когда `is_enrolled_in_course && course.showgrades == true` (чужие `user_id` никогда не попадают в `draw()` даже если `subject_user_id` указывает на другого студента).
- Формула скрытия Moodle (`grade_grade.php:631`): сущность скрыта, если `hidden == 1 || (hidden > 1 && now < hidden)` (`hidden == 0` — видимо; при `now == hidden` — уже видимо). Скрытые элементы оценивания (`item.hidden`) и скрытые оценки (`grade.hidden`) подавляются для `Student` и не раскрывают значение, процент, букву или обратную связь.
- При переключении ролей (`set_actor`) или курса `subject_user_id` сбрасывается на `actor_id` для всех ролей без `can_grade` (включая не-владельца `Teacher`).
- При ошибке сохранения, блокировке, конфликте переопределения или отказе `in_flight` безусловно сбрасывается в `false`.
- Доменный API `update_raw_grade` может обновлять `rawgrade` даже при `grade.overridden > 0` (не перезаписывая `finalgrade`), тогда как UI-действие `wf_w9_grade_save` представляет прямую правку и в состоянии `Overridden` заблокировано (в `Overridden` используются `wf_w9_grade_override` и `wf_w9_override_clear`).
- Все кнопки и поля имеют осмысленные `a11y` имена/роли, порядок фокуса `Tab`/`Shift+Tab` соответствует порядку чтения; при `Reduced`/`Instant` анимация не используется как единственный канал обратной связи.
