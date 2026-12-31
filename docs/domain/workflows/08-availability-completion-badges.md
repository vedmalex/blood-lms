# 08 — Условия доступа, завершение, компетенции/планы и значки (`08-availability-completion-badges`)

Декларативный state-machine воркфлоу для волны W10 (`pkg/ui` экран `lms.ui.progress`, `ui-workflow-qa` Level 1 и Availability/Completion/Badges/UI DST).

```yaml
workflow_id: 08-availability-completion-badges
version: "1.1.0"
initial_state: Restricted
orthogonal_flags:
  - actor_valid: false                 # actor_id > 0
  - has_course: false                  # false при отсутствии курса, SITEID (=1), DeletionPending или скрытого курса для не-менеджера
  - enable_completion: false           # course.enablecompletion == true
  - is_enrolled_in_course: false       # Student активно записан в курс (enrol.is_enrolled(..., only_active=true))
  - is_self_subject: false             # actor_id == subject_user_id (для MANUAL_TOGGLE обязательно)
  - can_manage: false                  # actor_valid && (role == Admin || (role == Teacher && actor_id == course.owner_id))
  - can_ignore_restrictions: false     # has_capability("moodle/course:ignoreavailabilityrestrictions")
  - can_toggle_manual: false           # has_capability("moodle/course:togglecompletion")
  - can_override_completion: false     # has_capability("moodle/course:overridecompletion")
  - can_request_plan_review: false     # has_capability("moodle/competency:planrequestreviewown")
  - can_manage_plan: false             # can_manage && (has_capability("moodle/competency:planmanage") || has_capability("moodle/competency:planreview"))
  - can_award_badge: false             # has_capability("moodle/badges:awardbadge")
  - can_revoke_badge: false            # has_capability("moodle/badges:revokebadge")
  - is_available: false                # дерево availability пройдено на текущий момент vtime (либо empty)
  - is_totally_hidden: false           # failed && (showc[i] == false || root show_all == false) для не-менеджера
  - bypassed: false                    # доступ открыт благодаря can_ignore_restrictions при !is_available
  - tracking_mode: Manual              # None | Manual | Automatic
  - completion_passgrade: false        # модуль требует проходной балл (MDL-87084)
  - has_self_completion_crit: false    # в курсе объявлен критерий COMPLETION_CRITERIA_TYPE_SELF
  - is_override_held: false            # overrideby.is_some()
  - has_plan: false                    # выбранный учебный план существует и доступен актору
  - plan_belongs_to_actor: false       # plan.user_id == actor_id
  - plan_status: Draft                 # Draft | WaitingForReview | InReview | Active | Complete
  - plan_is_template_based: false      # template_id.is_some() (запрещает request/start/stop review, approve, unapprove)
  - has_badge: false                   # выбранный значок существует и доступен в контексте
  - badge_status: Inactive             # Inactive | Active | InactiveLocked | ActiveLocked | Archived
  - badge_is_issued_to_subject: false  # активная выдача значка (badge_issued) для subject_user_id
  - in_flight: false                   # DoubleActivateGuard: ВСЕГДА сбрасывается в false при завершении или ошибке
default_unlisted_roles: read_only_or_hidden
states:
  - Restricted
  - InProgress
  - Completed
  - CompletedPass
  - CompletedFail
  - Overridden
transitions:
  - from: [Restricted, InProgress, Completed, CompletedPass, CompletedFail, Overridden]
    event: ACTIVITY_OPEN
    to: same
    guards: [hasValidCourse, isActorValid, canOpenOrSeeRestriction, isNotInFlight]
    effects: ["canOpenOrSeeRestriction = is_available || bypassed || !is_totally_hidden", "if is_available || bypassed: open activity view (mark_viewed when eligible and trigger automatic completion); else show restriction explanation without revealing hidden grades; reset in_flight = false"]
  - from: [Restricted, InProgress, Completed, CompletedPass, CompletedFail, Overridden]
    event: EXPLAIN_TOGGLE
    to: same
    guards: [hasValidCourse, isActorValid, isExplainAllowed, isNotInFlight]
    effects: ["isExplainAllowed = !is_totally_hidden || can_ignore_restrictions", "toggle availability explanation panel (Student sees only non-hidden failed reasons; staff with can_ignore_restrictions sees full tree with hidden markers); reset in_flight = false"]
  - from: InProgress
    event: MANUAL_TOGGLE
    to: Completed
    guards: [hasValidCourse, isCompletionEnabled, isActorValid, isSelfSubject, isEnrolledOrManager, isManualTracking, isAvailableOrBypassed, canToggleManual, isNotOverrideHeld, isNotInFlight]
    effects: ["set course_modules_completion = Complete (only self; staff updating another user must use COMPLETION_OVERRIDE)", "emit course_module_completion_updated with new eval_seq", "run competency & badge observers at current now", "aggregate course completion", "reset in_flight = false"]
  - from: Completed
    event: MANUAL_TOGGLE
    to: InProgress
    guards: [hasValidCourse, isCompletionEnabled, isActorValid, isSelfSubject, isEnrolledOrManager, isManualTracking, isAvailableOrBypassed, canToggleManual, isNotOverrideHeld, isNotInFlight]
    effects: ["set course_modules_completion = Incomplete", "emit course_module_completion_updated with new eval_seq", "aggregate course completion (does not auto-revoke already issued badge)", "reset in_flight = false"]
  - from: [Restricted, InProgress, Completed, CompletedPass, CompletedFail, Overridden]
    event: COMPLETION_OVERRIDE
    to: Overridden
    guards: [hasValidCourse, isCompletionEnabled, isActorValid, canManage, canOverrideCompletion, isPassGradeOverrideValid, isNotInFlight]
    effects: ["apply override state (Incomplete | Complete | CompletePass | CompleteFail; if completion_passgrade && gradepass > 0 forbid bare Complete per MDL-87084; never store 4)", "set overrideby = actor_id", "emit course_module_completion_updated with new eval_seq", "run competency & badge observers", "aggregate course completion", "reset in_flight = false"]
  - from: [Restricted, InProgress, Completed, CompletedPass, CompletedFail, Overridden]
    event: COURSE_SELF_COMPLETE
    to: same
    guards: [hasValidCourse, isCompletionEnabled, isActorValid, hasRoleStudent, isEnrolledInCourse, hasSelfCompletionCrit, isNotInFlight]
    effects: ["course-level action (not suppressed by activity is_totally_hidden)", "mark completedself = true", "aggregate course completion", "if complete: emit course_completed with new eval_seq and run competency & badge observers", "reset in_flight = false"]
  - from: [Restricted, InProgress, Completed, CompletedPass, CompletedFail, Overridden]
    event: PLAN_REQUEST_REVIEW
    to: same
    guards: [hasValidCourse, isActorValid, hasPlan, planBelongsToActor, isPlanDraft, isPlanNotTemplateBased, canRequestPlanReview, isNotInFlight]
    effects: ["user-level action (not suppressed by activity is_totally_hidden or enrolment)", "transition plan Draft -> WaitingForReview", "emit competency_plan_review_requested", "reset in_flight = false"]
  - from: [Restricted, InProgress, Completed, CompletedPass, CompletedFail, Overridden]
    event: PLAN_APPROVE
    to: same
    guards: [hasValidCourse, isActorValid, canManagePlan, hasPlan, isPlanDraftFamily, isPlanNotTemplateBased, isNotInFlight]
    effects: ["transition plan Draft|WaitingForReview|InReview -> Active", "clear reviewer_id", "emit competency_plan_approved", "reset in_flight = false"]
  - from: [Restricted, InProgress, Completed, CompletedPass, CompletedFail, Overridden]
    event: PLAN_COMPLETE
    to: same
    guards: [hasValidCourse, isActorValid, canManagePlan, hasPlan, isPlanNotComplete, isNotInFlight]
    effects: ["archive user_competency snapshots into competency_usercompplan", "transition plan -> Complete", "emit competency_plan_completed", "reset in_flight = false"]
  - from: [Restricted, InProgress, Completed, CompletedPass, CompletedFail, Overridden]
    event: PLAN_REOPEN
    to: same
    guards: [hasValidCourse, isActorValid, canManagePlan, hasPlan, isNotInFlight]
    effects: ["if Complete: delete archived snapshots", "if duedate > 0 && duedate <= now + 600: reset duedate = 0", "transition plan -> Active", "emit competency_plan_reopened", "reset in_flight = false"]
  - from: [Restricted, InProgress, Completed, CompletedPass, CompletedFail, Overridden]
    event: BADGE_AWARD_MANUAL
    to: same
    guards: [hasValidCourse, isActorValid, canManage, canAwardBadge, hasBadge, isBadgeActiveOrLocked, isBadgeNotIssuedToSubject, isNotInFlight]
    effects: ["insert badge_manual_award + badge_issued (monotonic issued_id, deterministic uniquehash)", "transition badge Active -> ActiveLocked", "emit badge_awarded with new eval_seq & enqueue message deduped by issued_id (MDL-87859)", "reset in_flight = false"]
  - from: [Restricted, InProgress, Completed, CompletedPass, CompletedFail, Overridden]
    event: BADGE_REVOKE
    to: same
    guards: [hasValidCourse, isActorValid, canManage, canRevokeBadge, hasBadge, isBadgeIssuedToSubject, isNotInFlight]
    effects: ["use process_manual_revoke for manual awards or revoke_issued_badge for admin force-revoke; delete badge_issued (& badge_manual_award if present), keep ActiveLocked, append revocation_log", "emit badge_revoked with new eval_seq", "reset in_flight = false"]
```

## Стабильные ключи интерфейса (`wf_w10_*`)

| Ключ | Область | Назначение |
|---|---|---|
| `wf_w10_root` | `region` | Корневой контейнер карты прогресса и ограничений доступа |
| `wf_w10_activity_open` | activity | Открыть выбранную активность или увидеть объяснение ограничения (`ACTIVITY_OPEN`) |
| `wf_w10_explain_toggle` | activity | Показать / скрыть объяснение условий доступа (`EXPLAIN_TOGGLE`) |
| `wf_w10_manual_toggle` | activity | Ручная отметка собственного завершения активности (`MANUAL_TOGGLE`, `is_self_subject`) |
| `wf_w10_completion_override` | activity | Ручное переопределение завершения преподавателем/админом (`COMPLETION_OVERRIDE`) |
| `wf_w10_course_self_complete` | course | Самозавершение курса студентом (`COURSE_SELF_COMPLETE`) |
| `wf_w10_plan_request_review` | user-plan | Запрос проверки личного плана (`PLAN_REQUEST_REVIEW`) |
| `wf_w10_plan_approve` | user-plan | Утверждение не-шаблонного плана обучения (`PLAN_APPROVE`) |
| `wf_w10_plan_complete` | user-plan | Завершение плана обучения с архивированием (`PLAN_COMPLETE`) |
| `wf_w10_plan_reopen` | user-plan | Повторное открытие плана обучения (`PLAN_REOPEN`) |
| `wf_w10_badge_award_manual` | badge | Ручная выдача значка (`BADGE_AWARD_MANUAL`) |
| `wf_w10_badge_revoke` | badge | Отзыв выданного значка (`BADGE_REVOKE`) |

## Матрица `UI_ACTIONS` (`1:1` с `transitions`; `default_unlisted_roles: read_only_or_hidden`)

| Условие | Роль | Доступные действия (`required_actions` — каждое строго при выполнении его условия) | Запрещённые действия (`forbidden_actions`) |
|---|---|---|---|
| `!has_course` или `!actor_valid` или `in_flight == true` | Любая | — | все 11 `wf_w10_*` |
| `has_course`, `!in_flight` | `Student` | **activity:** `wf_w10_activity_open` (if `is_available \|\| bypassed \|\| !is_totally_hidden`), `wf_w10_explain_toggle` (if `!is_totally_hidden \|\| can_ignore_restrictions`), `wf_w10_manual_toggle` (if `enable_completion && is_self_subject && is_enrolled_in_course && tracking_mode == Manual && (is_available \|\| bypassed) && can_toggle_manual && !is_override_held`); **course:** `wf_w10_course_self_complete` (if `enable_completion && is_enrolled_in_course && has_self_completion_crit`); **user-plan:** `wf_w10_plan_request_review` (if `has_plan && plan_belongs_to_actor && can_request_plan_review && plan_status == Draft && !plan_is_template_based`) | `wf_w10_completion_override`, `wf_w10_plan_approve`, `wf_w10_plan_complete`, `wf_w10_plan_reopen`, `wf_w10_badge_award_manual`, `wf_w10_badge_revoke` |
| `has_course`, `!in_flight` | `Admin` / владелец `Teacher` (`can_manage`) | **activity:** `wf_w10_activity_open` (if `is_available \|\| bypassed \|\| !is_totally_hidden`), `wf_w10_explain_toggle` (if `!is_totally_hidden \|\| can_ignore_restrictions`), `wf_w10_manual_toggle` (if `enable_completion && is_self_subject && tracking_mode == Manual && (is_available \|\| bypassed) && can_toggle_manual && !is_override_held`), `wf_w10_completion_override` (if `enable_completion && can_override_completion`); **user-plan:** `wf_w10_plan_approve` (if `can_manage_plan && has_plan && plan_status in {Draft, WaitingForReview, InReview} && !plan_is_template_based`), `wf_w10_plan_complete` (if `can_manage_plan && has_plan && plan_status != Complete`), `wf_w10_plan_reopen` (if `can_manage_plan && has_plan`); **badge:** `wf_w10_badge_award_manual` (if `can_award_badge && has_badge && badge_status in {Active, ActiveLocked} && !badge_is_issued_to_subject`), `wf_w10_badge_revoke` (if `can_revoke_badge && has_badge && badge_is_issued_to_subject`) | `wf_w10_course_self_complete`, `wf_w10_plan_request_review` |
| `has_course`, `!in_flight` | не-владелец `Teacher` / `Guest` | — | все 11 `wf_w10_*` |

## Обязательная изоляция видимости и доступности

- Студент видит **исключительно** собственный прогресс, собственные планы и собственные значки (`subject_user_id` сбрасывается на `actor_id` для всех ролей без `can_manage`, включая не-владельца `Teacher`, при `set_actor` и `select_course`).
- Для `is_totally_hidden && !can_ignore_restrictions` подавляются **только activity-scoped элементы** (строка активности, условия, даты, группы, оценки); `course`- и `user-plan`-уровневые действия продолжают оцениваться по собственным гардам.
- `course_modules_completion.completionstate` нормализуется в `{0, 1, 2, 3}` (внутренний `CompleteFailHidden = 4` никогда не сохраняется и не утекает через парные условия `Complete`/`Incomplete`).
- Уведомления о выдаче значка (`MDL-87859`) используют `firstname`/`lastname` исключительно фактического получателя с санитизацией `lms.content.sanitize_markup`.
- При любой ошибке, отказе `availability`, конфликте override (`MDL-87084`), недопустимом переходе плана или запрете роли `in_flight` безусловно сбрасывается в `false`.
- Все кнопки и панели имеют осмысленные `a11y` имена/роли; порядок `Tab`/`Shift+Tab` соответствует порядку чтения; при `Reduced`/`Instant` анимация не является единственным каналом обратной связи.
