# 05 — Категории, курсы, секции, группы, когорты, теги и избранное (`05-courses-and-groups`)

Декларативный state-machine воркфлоу для волны W7 (`pkg/ui` экран `lms.ui.courses`, `ui-workflow-qa` Level 1 и Course/UI DST).

```yaml
workflow_id: 05-courses-and-groups
version: "1.0.0"
initial_state: Active
orthogonal_flags:
  - has_course: false
  - selected_section_num: 0 # 0 — общая секция (SectionZeroImmutable); > 0 — переносимая/удаляемая секция
default_unlisted_roles: read_only_or_hidden
states:
  - Active
  - Hidden
  - DeletionPending
transitions:
  - from: Active
    event: CATEGORY_CREATE
    to: Active
    guards: [hasRoleAdmin, noCategoryCycle]
    effects: ["create or move category with recalculated depth/path and coursecount"]
  - from: Hidden
    event: CATEGORY_CREATE
    to: Hidden
    guards: [hasRoleAdmin, noCategoryCycle]
    effects: ["create or move category while keeping current selected course state"]
  - from: Active
    event: COURSE_CREATE
    to: Active
    guards: [hasRoleAdmin, hasUniqueShortname]
    effects: ["create visible course + Section 0..N, increment category coursecount, set has_course = true"]
  - from: Hidden
    event: COURSE_CREATE
    to: Active
    guards: [hasRoleAdmin, hasUniqueShortname]
    effects: ["create and select new visible course + Section 0..N, increment category coursecount, set has_course = true"]
  - from: Active
    event: COURSE_SAVE
    to: Active
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting]
    effects: ["sanitize summary/fields, validate custom fields (locked -> Admin only, unique_value), increment cacherev"]
  - from: Active
    event: COURSE_TOGGLE_VIS
    to: Hidden
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting]
    effects: ["set course.visible = false, set visibleold = false (explicit hide)"]
  - from: Hidden
    event: COURSE_TOGGLE_VIS
    to: Active
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting]
    effects: ["set course.visible = true"]
  - from: Hidden
    event: COURSE_SAVE
    to: Hidden
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting]
    effects: ["sanitize summary/fields, validate custom fields, increment cacherev"]
  - from: Active
    event: SECTION_MOVE
    to: Active
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting, isMovableSection, isRevisionExact]
    effects: ["reorder sections 0..N-1 contiguously without loss or gaps, update course.marker, increment cacherev"]
  - from: Hidden
    event: SECTION_MOVE
    to: Hidden
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting, isMovableSection, isRevisionExact]
    effects: ["reorder sections 0..N-1 contiguously without loss or gaps, update course.marker, increment cacherev"]
  - from: Active
    event: SECTION_DELETE
    to: Active
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting, isMovableSection, isRevisionExact]
    effects: ["delete section > 0, renumber 0..N-2 contiguously, update/reset course.marker, purge section format options, increment cacherev"]
  - from: Hidden
    event: SECTION_DELETE
    to: Hidden
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting, isMovableSection, isRevisionExact]
    effects: ["delete section > 0, renumber 0..N-2 contiguously, update/reset course.marker, purge section format options, increment cacherev"]
  - from: Active
    event: GROUP_MANAGE
    to: Active
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting, isSameCourseGrouping]
    effects: ["manage course groups, unique (group_id, user_id) members, and same-course groupings"]
  - from: Hidden
    event: GROUP_MANAGE
    to: Hidden
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting, isSameCourseGrouping]
    effects: ["manage course groups, unique (group_id, user_id) members, and same-course groupings"]
  - from: Active
    event: COHORT_ASSIGN
    to: Active
    guards: [hasRoleAdmin, isCohortContextValid]
    effects: ["create cohort in System/Category or assign unique (cohort_id, user_id)"]
  - from: Hidden
    event: COHORT_ASSIGN
    to: Hidden
    guards: [hasRoleAdmin, isCohortContextValid]
    effects: ["create cohort in System/Category or assign unique (cohort_id, user_id)"]
  - from: Active
    event: TAG_TOGGLE
    to: Active
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting, isTagAreaEnabled]
    effects: ["normalize tag name, deduplicate tag_instance, maintain contiguous ordering"]
  - from: Hidden
    event: TAG_TOGGLE
    to: Hidden
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting, isTagAreaEnabled]
    effects: ["normalize tag name, deduplicate tag_instance, maintain contiguous ordering"]
  - from: Active
    event: FAVOURITE_TOGGLE
    to: Active
    guards: [hasCourse, hasRoleAuthenticated, isNotDeleting, isSelfFavouriteActor]
    effects: ["toggle unique per-user favourite with strict user isolation"]
  - from: Hidden
    event: FAVOURITE_TOGGLE
    to: Hidden
    guards: [hasCourse, canManageSelectedCourse, isNotDeleting, isSelfFavouriteActor]
    effects: ["toggle unique per-user favourite (only Admin/owner Teacher when course is Hidden)"]
  - from: Active
    event: COURSE_DELETE
    to: DeletionPending
    guards: [hasCourse, hasRoleAdmin, isNotDeleting]
    effects: ["set deletioninprogress = true; lock screen against all mutating UI controls until COMPLETE_DELETE"]
  - from: Hidden
    event: COURSE_DELETE
    to: DeletionPending
    guards: [hasCourse, hasRoleAdmin, isNotDeleting]
    effects: ["set deletioninprogress = true; lock screen against all mutating UI controls until COMPLETE_DELETE"]
  - from: DeletionPending
    event: COMPLETE_DELETE
    to: Active
    guards: [hasCourse, hasRoleAdmin, isDeletionPending]
    effects: ["API/system-driven atomic purge (sections, format_options, customfield_data, groups, groupings, tag_instances, favourites); decrement coursecount; set has_course = false"]
```

## Состав элементов форм и зависимости (`form_spec`)

```yaml
form_id: wf_w7_courses_and_groups
root_container: { key: wf_w7_root, kind: region, a11y_role: region }
elements:
  - { key: wf_w7_category_create, kind: button, a11y_role: button, visible_when: [status != DeletionPending, role == Admin] }
  - { key: wf_w7_course_create, kind: button, a11y_role: button, visible_when: [status != DeletionPending, role == Admin] }
  - { key: wf_w7_course_save, kind: button, a11y_role: button, visible_when: [has_course, status in [Active, Hidden], canManageSelectedCourse] }
  - { key: wf_w7_course_toggle_vis, kind: button, a11y_role: button, visible_when: [has_course, status in [Active, Hidden], canManageSelectedCourse] }
  - { key: wf_w7_section_move, kind: button, a11y_role: button, visible_when: [has_course, status in [Active, Hidden], canManageSelectedCourse, selected_section_num > 0] }
  - { key: wf_w7_section_delete, kind: button, a11y_role: button, visible_when: [has_course, status in [Active, Hidden], canManageSelectedCourse, selected_section_num > 0] }
  - { key: wf_w7_group_manage, kind: button, a11y_role: button, visible_when: [has_course, status in [Active, Hidden], canManageSelectedCourse] }
  - { key: wf_w7_cohort_assign, kind: button, a11y_role: button, visible_when: [status != DeletionPending, role == Admin] }
  - { key: wf_w7_tag_toggle, kind: button, a11y_role: button, visible_when: [has_course, status in [Active, Hidden], canManageSelectedCourse] }
  - { key: wf_w7_favourite_toggle, kind: button, a11y_role: button, visible_when: [has_course, ((status == Active && role != Guest) || (status == Hidden && canManageSelectedCourse))] }
  - { key: wf_w7_course_delete, kind: button, a11y_role: button, visible_when: [has_course, status in [Active, Hidden], role == Admin] }
element_dependencies:
  - source: status
    target: [wf_w7_category_create, wf_w7_course_create, wf_w7_course_save, wf_w7_course_toggle_vis, wf_w7_section_move, wf_w7_section_delete, wf_w7_group_manage, wf_w7_cohort_assign, wf_w7_tag_toggle, wf_w7_favourite_toggle, wf_w7_course_delete]
    rule: "when status == DeletionPending -> ALL 11 mutating controls hidden/disabled (fail-closed screen deletion lock until COMPLETE_DELETE)"
  - source: selected_section_num
    target: [wf_w7_section_move, wf_w7_section_delete]
    rule: "when selected_section_num == 0 -> section move/delete hidden/disabled (SectionZeroImmutable)"
  - source: role
    target: [wf_w7_course_save, wf_w7_course_toggle_vis, wf_w7_section_move, wf_w7_section_delete, wf_w7_group_manage, wf_w7_tag_toggle]
    rule: "canManageSelectedCourse := role == Admin || (role == Teacher && actor_id == course.owner_id); Student, Guest and non-owner Teacher see zero management controls"
  - source: visibility_for_favourite
    target: [wf_w7_favourite_toggle]
    rule: "when status == Hidden -> hidden for Student, Guest and non-owner Teacher; Guest never sees wf_w7_favourite_toggle"
```
