# 06 — Запись на курс, синхронизация и платежи (`06-enrolment-and-payments`)

Декларативный state-machine воркфлоу для волны W8 (`pkg/ui` экран `lms.ui.enrol`, `ui-workflow-qa` Level 1 и Enrolment/Payment/UI DST).

```yaml
workflow_id: 06-enrolment-and-payments
version: "1.1.0"
initial_state: NotEnrolled
orthogonal_flags:
  - actor_valid: false              # actor_id > 0
  - has_course: false               # false при отсутствии курса, SITEID (=1), DeletionPending или скрытого курса для не-менеджера
  - can_manage_course: false        # actor_valid && (role == Admin || (role == Teacher && actor_id == course.owner_id))
  - can_self_enrol: false           # has_course && actor_valid && role == Student && free self instance enabled && !existing_pair && window_open && under_customint3 && cohort_ok
  - paid_method_ready: false        # has_course && actor_valid && role == Student && paid fee/paypal instance enabled && account_enabled && gateway_enabled
  - can_self_unenrol: false         # has_course && actor_valid && role == Student && active/suspended/expired row allows unenrolself
  - has_selected_participant: false # выбрана строка участника (enrol_id, user_id) в списке менеджера
  - in_flight: false                # DoubleActivateGuard: блокирует повторное нажатие; ВСЕГДА сбрасывается в false по завершении или при ошибке
default_unlisted_roles: read_only_or_hidden
states:
  - NotEnrolled
  - PaymentPending
  - Active
  - Suspended
  - Expired
transitions:
  - from: NotEnrolled
    event: SELF_ENROL
    to: Active
    guards: [hasValidCourse, isActorValid, hasRoleStudent, canSelfEnrol, isNotInFlight]
    effects: ["insert unique (enrol_id, user_id)", "assign enrol role", "send welcome notification once", "invalidate enrol_end cache", "reset in_flight = false"]
  - from: Expired
    event: SELF_ENROL
    to: Active
    guards: [hasValidCourse, isActorValid, hasRoleStudent, canSelfEnrol, isNotInFlight]
    effects: ["enrol via another available free self instance (same enrol_id rejects duplicate pair)", "assign enrol role", "invalidate enrol_end cache", "reset in_flight = false"]
  - from: NotEnrolled
    event: PAY_START
    to: PaymentPending
    guards: [hasValidCourse, isActorValid, hasRoleStudent, isPaidMethodReady, isNotInFlight]
    effects: ["create PaymentRecord(Pending) with idempotency_key and gateway config", "reset in_flight = false"]
  - from: Expired
    event: PAY_START
    to: PaymentPending
    guards: [hasValidCourse, isActorValid, hasRoleStudent, isPaidMethodReady, isNotInFlight]
    effects: ["create new PaymentRecord(Pending) for renewal", "reset in_flight = false"]
  - from: PaymentPending
    event: PAY_CONFIRM
    to: Active
    guards: [hasValidCourse, isActorValid, hasRoleStudent, isPaymentConfirmValid, isNotInFlight]
    effects: ["transition PaymentRecord -> Completed (idempotent on duplicate confirm)", "enrol/activate unique (enrol_id, user_id)", "assign role", "invalidate enrol_end cache", "reset in_flight = false"]
  - from: PaymentPending
    event: PAY_CANCEL
    to: NotEnrolled
    guards: [hasValidCourse, isActorValid, hasRoleStudent, isNotInFlight]
    effects: ["mark pending PaymentRecord -> Failed/Cancelled without creating user_enrolments", "reset in_flight = false"]
  - from: PaymentPending
    event: PAY_FAIL
    to: NotEnrolled
    mode: api_or_gateway_callback
    guards: [hasValidCourse, isActorValid, hasRoleStudent]
    effects: ["transition PaymentRecord -> Failed without creating user_enrolments", "reset in_flight = false"]
  - from: Active
    event: PAY_CONFIRM
    to: Active
    mode: api_or_retry_only
    guards: [hasValidCourse, isActorValid, hasRoleStudent, isIdempotentDuplicatePayment]
    effects: ["return IdempotentDuplicate without second payment row, duplicate enrolment, or second notification"]
  - from: Active
    event: SELF_UNENROL
    to: NotEnrolled
    guards: [hasValidCourse, isActorValid, hasRoleStudent, canSelfUnenrol, isNotInFlight]
    effects: ["remove this enrol_id row; run final course cleanup only if no other enrol rows remain on course", "invalidate enrol_end cache", "reset in_flight = false"]
  - from: Suspended
    event: SELF_UNENROL
    to: NotEnrolled
    guards: [hasValidCourse, isActorValid, hasRoleStudent, canSelfUnenrol, isNotInFlight]
    effects: ["remove this suspended enrol_id row; preserve independent rows of other enrol instances", "invalidate enrol_end cache", "reset in_flight = false"]
  - from: Expired
    event: SELF_UNENROL
    to: NotEnrolled
    guards: [hasValidCourse, isActorValid, hasRoleStudent, canSelfUnenrol, isNotInFlight]
    effects: ["remove this expired enrol_id row; preserve independent rows of other enrol instances", "invalidate enrol_end cache", "reset in_flight = false"]
  - from: Active
    event: ENROL_SUSPEND
    to: Suspended
    mode: manager_or_system_driven
    guards: [hasValidCourse]
    effects: ["target row UserEnrolmentStatus -> Suspended; preserve sibling enrol_id rows", "invalidate enrol_end cache"]
  - from: Suspended
    event: ENROL_ACTIVATE
    to: Active
    mode: manager_or_system_driven
    guards: [hasValidCourse]
    effects: ["target row UserEnrolmentStatus -> Active", "invalidate enrol_end cache"]
  - from: Active
    event: ENROL_EXPIRE
    to: Expired
    mode: manager_or_system_driven
    guards: [hasValidCourse]
    effects: ["process_expirations when now >= timeend > 0", "invalidate enrol_end cache"]
  - from: Active
    event: PAY_REFUND
    to: Suspended
    mode: manager_or_system_driven
    guards: [hasValidCourse]
    effects: ["PaymentRecord Completed -> Refunded; suspend target paid enrolment row while preserving sibling enrol_id rows", "invalidate enrol_end cache"]
  - from: [Active, Suspended, Expired]
    event: PARTICIPANT_UNENROL_TARGET
    to: NotEnrolled
    mode: manager_or_system_driven
    guards: [hasValidCourse]
    effects: ["manager unenrols last row of subject user on course; clear has_selected_participant if selected"]
  - from: [NotEnrolled, PaymentPending, Active, Suspended, Expired]
    event: METHOD_ADD
    to: same
    guards: [hasValidCourse, canManageCourseEnrol, isNotInFlight]
    effects: ["add enrol instance (forbid second manual instance on course, forbid SITEID, forbid meta cycle)", "reset in_flight = false"]
  - from: [NotEnrolled, PaymentPending, Active, Suspended, Expired]
    event: METHOD_TOGGLE
    to: same
    guards: [hasValidCourse, canManageCourseEnrol, isNotInFlight]
    effects: ["toggle instance Enabled/Disabled without deleting user_enrolments rows", "invalidate enrol_end cache", "reset in_flight = false"]
  - from: [NotEnrolled, PaymentPending, Active, Suspended, Expired]
    event: MANUAL_ENROL
    to: same
    guards: [hasValidCourse, canManageCourseEnrol, isNotInFlight]
    effects: ["manual enrol unique (enrol_id, user_id) with timestart/timeend and role_id; keep other enrol instances independent", "reset in_flight = false"]
  - from: [NotEnrolled, PaymentPending, Active, Suspended, Expired]
    event: PARTICIPANT_SUSPEND
    to: same
    guards: [hasValidCourse, canManageCourseEnrol, hasSelectedParticipant, isNotInFlight]
    effects: ["toggle target row UserEnrolmentStatus (Active <-> Suspended) without mutating sibling enrol_id rows; sync subject_status if viewing target user", "invalidate enrol_end cache", "reset in_flight = false"]
  - from: [NotEnrolled, PaymentPending, Active, Suspended, Expired]
    event: PARTICIPANT_UNENROL
    to: same
    guards: [hasValidCourse, canManageCourseEnrol, hasSelectedParticipant, isNotInFlight]
    effects: ["unenrol target (enrol_id, user_id); keep other instances on same course intact; final cleanup only on last row; reset has_selected_participant = false", "reset in_flight = false"]
  - from: [NotEnrolled, PaymentPending, Active, Suspended, Expired]
    event: SYNC_RUN
    to: same
    guards: [hasValidCourse, canManageCourseEnrol, isNotInFlight]
    effects: ["execute cohort/category/meta/database(db_get_query bound params)/flatfile/ldap/ims/lti/expirations sync idempotently", "reset in_flight = false"]
```

## Состав элементов форм и зависимости (`form_spec`)

```yaml
form_id: wf_w8_enrolment_and_payments
root_container: { key: wf_w8_root, kind: region, a11y_role: region }
elements:
  - { key: wf_w8_method_add, kind: button, a11y_role: button, visible_when: [has_course, can_manage_course, !in_flight] }
  - { key: wf_w8_method_toggle, kind: button, a11y_role: button, visible_when: [has_course, can_manage_course, !in_flight] }
  - { key: wf_w8_manual_enrol, kind: button, a11y_role: button, visible_when: [has_course, can_manage_course, !in_flight] }
  - { key: wf_w8_participant_suspend, kind: button, a11y_role: button, visible_when: [has_course, can_manage_course, has_selected_participant, !in_flight] }
  - { key: wf_w8_participant_unenrol, kind: button, a11y_role: button, visible_when: [has_course, can_manage_course, has_selected_participant, !in_flight] }
  - { key: wf_w8_sync_run, kind: button, a11y_role: button, visible_when: [has_course, can_manage_course, !in_flight] }
  - { key: wf_w8_self_enrol, kind: button, a11y_role: button, visible_when: [has_course, actor_valid, role == Student, can_self_enrol, status in [NotEnrolled, Expired], !in_flight] }
  - { key: wf_w8_pay_start, kind: button, a11y_role: button, visible_when: [has_course, actor_valid, role == Student, paid_method_ready, status in [NotEnrolled, Expired], !in_flight] }
  - { key: wf_w8_pay_confirm, kind: button, a11y_role: button, visible_when: [has_course, actor_valid, role == Student, status == PaymentPending, !in_flight] }
  - { key: wf_w8_pay_cancel, kind: button, a11y_role: button, visible_when: [has_course, actor_valid, role == Student, status == PaymentPending, !in_flight] }
  - { key: wf_w8_self_unenrol, kind: button, a11y_role: button, visible_when: [has_course, actor_valid, role == Student, can_self_unenrol, status in [Active, Suspended, Expired], !in_flight] }
element_dependencies:
  - source: has_course
    target: [wf_w8_method_add, wf_w8_method_toggle, wf_w8_manual_enrol, wf_w8_participant_suspend, wf_w8_participant_unenrol, wf_w8_sync_run, wf_w8_self_enrol, wf_w8_pay_start, wf_w8_pay_confirm, wf_w8_pay_cancel, wf_w8_self_unenrol]
    rule: "when has_course == false (SITEID=1, DeletionPending, or Hidden for Student/Guest/non-owner Teacher) -> ALL 11 mutating controls hidden/disabled"
  - source: actor_valid_and_role
    target: [wf_w8_method_add, wf_w8_method_toggle, wf_w8_manual_enrol, wf_w8_participant_suspend, wf_w8_participant_unenrol, wf_w8_sync_run, wf_w8_self_enrol, wf_w8_pay_start, wf_w8_pay_confirm, wf_w8_pay_cancel, wf_w8_self_unenrol]
    rule: "can_manage_course := actor_valid && (role == Admin || (role == Teacher && actor_id == course.owner_id)); actor_id <= 0, Guest and non-owner Teacher see zero mutating controls (Guest sees only read-only enrol_guest availability)"
  - source: in_flight
    target: [wf_w8_method_add, wf_w8_method_toggle, wf_w8_manual_enrol, wf_w8_participant_suspend, wf_w8_participant_unenrol, wf_w8_sync_run, wf_w8_self_enrol, wf_w8_pay_start, wf_w8_pay_confirm, wf_w8_pay_cancel, wf_w8_self_unenrol]
    rule: "when in_flight == true -> ALL 11 mutating controls blocked by DoubleActivateGuard until completion or failure (in_flight ALWAYS resets to false)"
  - source: participant_list_visibility
    target: [participants_section]
    rule: "participant list (including multiple independent enrol rows per user) is rendered ONLY when has_course && can_manage_course; never leaked on SITEID/DeletionPending or to Student/Guest/non-owner Teacher"
  - source: payment_status_visibility
    target: [payment_section]
    rule: "payment details are rendered ONLY when has_course && actor_valid && (can_manage_course || (role == Student && actor_id == payment.user_id)); cross-user or Guest/invalid-actor payment details are masked"
```
