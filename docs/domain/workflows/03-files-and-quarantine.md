# 03 — Файловые области, черновики, антивирус и карантин (`03-files-and-quarantine`)

Декларативный state-machine воркфлоу для волны W5 (`pkg/ui` экран `lms.ui.files`, `ui-workflow-qa` Level 1 и File/UI DST).

```yaml
workflow_id: 03-files-and-quarantine
version: "1.0.0"
initial_state: Empty
default_unlisted_roles: read_only_or_hidden
states:
  - Empty
  - DraftUploading
  - Scanning
  - CleanReady
  - Quarantined
  - ScanError
transitions:
  - from: Empty
    event: UPLOAD_DRAFT
    to: DraftUploading
    guards: [hasRoleAuthenticated, isSafePath, isValidLicense, isMimeValid]
    effects: ["store blob by contenthash (refcount +1 on complete, 0 on interrupt)"]
  - from: DraftUploading
    event: SCAN_FILE
    to: CleanReady
    guards: [isOwnerOrAdmin]
    effects: ["mark ScanStatus.Clean"]
  - from: DraftUploading
    event: SCAN_FILE_INFECTED
    to: Quarantined
    guards: [isOwnerOrAdmin]
    effects: ["mark ScanStatus.Quarantined(reason)", "block publish/download/convert/export"]
  - from: DraftUploading
    event: SCAN_FILE_ERROR
    to: ScanError
    guards: [isOwnerOrAdmin]
    effects: ["mark ScanStatus.ScanError(reason)", "block publish/download/convert/export"]
  - from: ScanError
    event: SCAN_FILE
    to: CleanReady
    guards: [isOwnerOrAdmin]
    effects: ["retry scan -> Clean"]
  - from: CleanReady
    event: PUBLISH_DRAFT
    to: CleanReady
    guards: [isOwnerOrAdmin, isFileClean]
    effects: ["move draft to target FileArea without changing refcount"]
  - from: CleanReady
    event: DOWNLOAD_FILE
    to: CleanReady
    guards: [isFileClean, hasDownloadPermission]
    effects: ["return verified bytes"]
  - from: CleanReady
    event: CONVERT_PDF
    to: CleanReady
    guards: [isFileClean, hasDownloadPermission]
    effects: ["convert or return cached PDF by contenthash"]
  - from: CleanReady
    event: PORTFOLIO_EXPORT
    to: CleanReady
    guards: [isFileClean, hasDownloadPermission]
    effects: ["export portfolio bundle"]
  - from: CleanReady
    event: DELETE_FILE
    to: Empty
    guards: [isOwnerOrAdmin]
    effects: ["decrement blob refcount; preserve shared blob if refcount > 0; invalidate converter cache if refcount == 0"]
  - from: Quarantined
    event: QUARANTINE_PURGE
    to: Empty
    guards: [hasRoleAdmin]
    effects: ["purge quarantined record and decrement refcount"]
```

## Состав элементов форм и зависимости (`form_spec`)

```yaml
form_id: wf_w5_files_and_quarantine
elements:
  - { key: wf_w5_upload_draft, kind: button, a11y_role: button, visible_when: [state == Empty, role != Guest] }
  - { key: wf_w5_scan_file, kind: button, a11y_role: button, visible_when: [state in [DraftUploading, Scanning, ScanError], isOwnerOrAdmin] }
  - { key: wf_w5_publish_draft, kind: button, a11y_role: button, visible_when: [state == CleanReady, isDraft, isOwnerOrAdmin] }
  - { key: wf_w5_download_file, kind: button, a11y_role: button, visible_when: [state == CleanReady, hasDownloadPermission] }
  - { key: wf_w5_delete_file, kind: button, a11y_role: button, visible_when: [state in [DraftUploading, Scanning, CleanReady, ScanError], isOwnerOrAdmin] }
  - { key: wf_w5_quarantine_purge, kind: button, a11y_role: button, visible_when: [state in [Quarantined, ScanError], role == Admin] }
  - { key: wf_w5_portfolio_export, kind: button, a11y_role: button, visible_when: [state == CleanReady, hasDownloadPermission] }
  - { key: wf_w5_convert_pdf, kind: button, a11y_role: button, visible_when: [state == CleanReady, hasDownloadPermission] }
element_dependencies:
  - source: scan_status
    target: [wf_w5_publish_draft, wf_w5_download_file, wf_w5_portfolio_export, wf_w5_convert_pdf]
    rule: "when scan_status != Clean -> all read/export/publish controls hidden or disabled (fail-closed)"
  - source: role
    target: [wf_w5_quarantine_purge]
    rule: "visible/enabled only for Admin on Quarantined/ScanError; Guest and NonOwner without permission see zero mutating controls"
```
