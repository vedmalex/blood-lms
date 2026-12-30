# 04 — Банк контента, редакторы, H5P и xAPI (`04-content-and-h5p`)

Декларативный state-machine воркфлоу для волны W6 (`pkg/ui` экран `lms.ui.content`, `ui-workflow-qa` Level 1 и Content/UI DST).

```yaml
workflow_id: 04-content-and-h5p
version: "1.0.0"
initial_state: Draft
orthogonal_flags:
  - preview_open: false # ортогональный флаг предпросмотра; не меняет ContentStatus и не открывает мутации для Archived
default_unlisted_roles: read_only_or_hidden
states:
  - Draft
  - Published
  - Archived
transitions:
  - from: Draft
    event: EDIT_SAVE
    to: Draft
    guards: [canEditContent, isNotPreviewOpen, isVersionExact, areFileLinksClean]
    effects: ["sanitize_markup(allowlist)", "increment version"]
  - from: Draft
    event: PUBLISH
    to: Published
    guards: [canEditContent, areFileLinksClean]
    effects: ["status = Published", "re-validate all linked_file_ids as Clean"]
  - from: Published
    event: EDIT_SAVE
    to: Published
    guards: [canEditContent, isNotPreviewOpen, isVersionExact, areFileLinksClean]
    effects: ["sanitize_markup(allowlist)", "increment version"]
  - from: Published
    event: ARCHIVE
    to: Archived
    guards: [canEditContent]
    effects: ["status = Archived", "block all future mutations (ArchivedImmutable)"]
  - from: Published
    event: XAPI_EMIT
    to: Published
    guards: [isPublished, hasRoleAuthenticated]
    effects: ["record_xapi_statement with version_snapshot == item.version (dedup by statement_id)"]
```

## Состав элементов форм и зависимости (`form_spec`)

```yaml
form_id: wf_w6_content_and_h5p
elements:
  - { key: wf_w6_edit_save, kind: button, a11y_role: button, visible_when: [status in [Draft, Published], canEditContent, !preview_open] }
  - { key: wf_w6_preview_toggle, kind: button, a11y_role: button, visible_when: [(status in [Draft, Published] && canEditContent) || (status == Archived && role == Admin)] }
  - { key: wf_w6_publish, kind: button, a11y_role: button, visible_when: [status == Draft, canEditContent] }
  - { key: wf_w6_archive, kind: button, a11y_role: button, visible_when: [status == Published, canEditContent] }
  - { key: wf_w6_h5p_play, kind: button, a11y_role: button, visible_when: [(status == Draft && canEditContent && preview_open) || status == Published] }
  - { key: wf_w6_xapi_emit, kind: button, a11y_role: button, visible_when: [status == Published, role != Guest] }
  - { key: wf_w6_filter_toggle, kind: button, a11y_role: button, visible_when: [status in [Draft, Published], canEditContent] }
element_dependencies:
  - source: status
    target: [wf_w6_edit_save, wf_w6_publish, wf_w6_archive, wf_w6_h5p_play, wf_w6_xapi_emit, wf_w6_filter_toggle]
    rule: "when status == Archived -> all mutating/play/xapi controls hidden/disabled (fail-closed ArchivedImmutable), even when preview_open == true"
  - source: preview_open
    target: [wf_w6_edit_save]
    rule: "when preview_open == true -> wf_w6_edit_save hidden/disabled"
  - source: role
    target: [wf_w6_edit_save, wf_w6_publish, wf_w6_archive]
    rule: "canEditContent := role == Admin || (role == Teacher && actor_id == item.owner_id)"
```
