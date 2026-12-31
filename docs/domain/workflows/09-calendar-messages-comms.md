# 09 — Календарь, беседы, уведомления, SMS, коммуникации, комментарии, блог, заметки и RSS (`09-calendar-messages-comms`)

Декларативный state-machine воркфлоу для волны W11 (`pkg/ui` экран `lms.ui.comms`, `ui-workflow-qa` Level 1 и Calendar/Messages/Comms/UI DST).

```yaml
workflow_id: 09-calendar-messages-comms
version: "1.0.0"
initial_state: CalendarView
orthogonal_flags:
  - actor_valid: false                 # actor_id > 0 && role != Guest && user.status == Active
  - has_course: false                  # false при отсутствии курса, SITEID (=1), DeletionPending или скрытого курса для не-менеджера
  - is_enrolled_in_course: false       # Student активно записан в курс (enrol.is_enrolled(..., only_active=true))
  - can_manage_course: false           # actor_valid && (role == Admin || (role == Teacher && actor_id == course.owner_id))
  - can_manage_calendar: false         # actor_valid && (has_capability("moodle/calendar:manageentries") || has_capability("moodle/calendar:managegroupentries") || has_capability("moodle/calendar:manageownentries"))
  - has_selected_event: false          # selected_event_id.is_some() и видимость события для актора подтверждена
  - can_edit_selected_event: false     # calendar_edit_event_allowed для выбранного события (запрещено для module/component/url-subscription без callback)
  - has_selected_subscription: false   # selected_subscription_id.is_some() и подписка доступна актору
  - is_calendar_scope_allowed: false   # scope (Site/Category/Course/Group/User) разрешён актору по правам calendar:manage*
  - can_manage_selected_subscription: false # подписка существует и актор имеет права на её управление/опрос (owner для User, can_manage_course для Course, Admin для Site)
  - has_conversation: false            # selected_conv_id.is_some() и актор является участником (или readallmessages для Staff read-only)
  - is_conversation_member: false      # актор активен в message_conversation_members (для Group с group_id также courses.is_group_member)
  - can_send_message: false            # actor_valid && has_capability("moodle/site:sendmessage") && has_conversation && is_conversation_member && (!is_individual || can_contact_user)
  - has_pending_delivery: false        # в очереди message_email / sms / dispatch есть ожидающая запись
  - can_retry_selected_delivery: false # актор является отправителем/получателем/участником беседы ожидающей доставки ИЛИ Admin с manageallmessaging
  - has_target_user: false             # target_user_id > 0 && target_user_id != actor_id
  - can_configure_prefs: false         # actor_valid && (has_capability("moodle/user:editownmessageprofile") || has_capability("moodle/user:editmessageprofile"))
  - can_configure_comm: false          # can_manage_course && has_capability("moodle/course:configurecoursecommunication")
  - can_manage_sms_gateway: false      # actor_valid && role == Admin && has_capability("moodle/site:manageallmessaging")
  - can_post_social: false             # actor_valid и для выбранного pending_social_kind (Blog | Note | Comment) выполнено соответствующее право (blog:create / notes:manage + scope / comment:post + area view)
  - is_rss_enabled: false              # enable_rss_feeds && actor_valid && has_valid_rss_token
  - in_flight: false                   # DoubleActivateGuard: ВСЕГДА сбрасывается в false при завершении или ошибке
default_unlisted_roles: read_only_or_hidden
states:
  - CalendarView
  - ChatView
  - ChannelPrefsView
# Примечание: при !actor_valid (Guest / неактивный пользователь) экран остаётся read-only внутри wf_w11_root со всеми 14 wf_w11_* отключёнными.
# Маппинг гардов на orthogonal_flags: isActorValid->actor_valid, hasCourse->has_course, isNotInFlight->!in_flight,
# canManageCalendar->can_manage_calendar, isCalendarScopeAllowed->is_calendar_scope_allowed,
# hasSelectedEvent->has_selected_event, canEditSelectedEvent->can_edit_selected_event,
# hasSelectedSubscription->has_selected_subscription, canManageSelectedSubscription->can_manage_selected_subscription,
# hasConversation->has_conversation, isConversationMember->is_conversation_member, canSendMessage->can_send_message,
# hasPendingDelivery->has_pending_delivery, canRetrySelectedDelivery->can_retry_selected_delivery,
# hasTargetUser->has_target_user, canConfigurePrefs->can_configure_prefs, canConfigureComm->can_configure_comm,
# canManageSmsGateway->can_manage_sms_gateway, canPostSocial->can_post_social, isRssEnabled->is_rss_enabled.
transitions:
  - from: [CalendarView, ChatView, ChannelPrefsView]
    event: TAB_CALENDAR
    to: CalendarView
    guards: [isActorValid, isNotInFlight]
    effects: ["switch active screen section to Calendar", "reset in_flight = false"]
  - from: [CalendarView, ChatView, ChannelPrefsView]
    event: TAB_CHAT
    to: ChatView
    guards: [isActorValid, isNotInFlight]
    effects: ["switch active screen section to Chat & Social", "reset in_flight = false"]
  - from: [CalendarView, ChatView, ChannelPrefsView]
    event: TAB_CHANNELS
    to: ChannelPrefsView
    guards: [isActorValid, isNotInFlight]
    effects: ["switch active screen section to Channel Preferences & Gateways", "reset in_flight = false"]
  - from: CalendarView
    event: EVENT_CREATE_REPEAT
    to: CalendarView
    guards: [isActorValid, canManageCalendar, isCalendarScopeAllowed, isNotInFlight]
    effects: ["create DST-preserving weekly repeating series (repeat_id = parent.id, local time across spring_forward/fall_back)", "emit calendar_event_created", "reset in_flight = false"]
  - from: CalendarView
    event: EVENT_DELETE_SINGLE
    to: CalendarView
    guards: [isActorValid, hasSelectedEvent, canEditSelectedEvent, isNotInFlight]
    effects: ["delete single event; if deleting repeat parent (id == repeat_id), promote next ascending sibling to new repeat_id and emit calendar_event_updated", "emit calendar_event_deleted", "reset in_flight = false"]
  - from: CalendarView
    event: SUBSCRIPTION_POLL
    to: CalendarView
    guards: [isActorValid, hasSelectedSubscription, canManageSelectedSubscription, isNotInFlight]
    effects: ["poll iCal subscription, deduplicate by (uuid, subscription_id), normalize all-day DAY_SECS->0", "emit calendar_subscription_updated", "reset in_flight = false"]
  - from: ChatView
    event: MESSAGE_SEND
    to: ChatView
    guards: [isActorValid, hasConversation, isConversationMember, canSendMessage, isNotInFlight]
    effects: ["append message (<=4096 chars, sanitized), evaluate recipients & preferences dynamically at send time, enqueue email/sms/popup/airnotifier per provider state", "emit message_sent or group_message_sent", "reset in_flight = false"]
  - from: [ChatView, ChannelPrefsView]
    event: MESSAGE_RETRY_DELIVER
    to: same
    guards: [isActorValid, hasPendingDelivery, canRetrySelectedDelivery, isNotInFlight]
    effects: ["re-verify group membership, enrolment, block list, mute status & channel preferences at retry time now before delivery; skip revoked/removed/blocked/muted recipients; deduplicate by delivery_id", "reset in_flight = false"]
  - from: ChatView
    event: USER_BLOCK_TOGGLE
    to: ChatView
    guards: [isActorValid, hasTargetUser, isNotInFlight]
    effects: ["toggle message_users_blocked(actor_id, target_user_id)", "emit message_user_blocked or message_user_unblocked", "reset in_flight = false"]
  - from: ChatView
    event: SOCIAL_POST
    to: ChatView
    guards: [isActorValid, canPostSocial, isNotInFlight]
    effects: ["dispatch strictly per pending_social_kind (Blog->blog:create, Note->notes:manage & strict author_id isolation on Personal, Comment->comment:post & area view check)", "emit blog_entry_created / note_created / comment_created", "reset in_flight = false"]
  - from: ChatView
    event: RSS_FETCH
    to: ChatView
    guards: [isActorValid, isRssEnabled, isNotInFlight]
    effects: ["validate active user private RSS token & enablerssfeeds; render only items actor has permission to view (never leak personal notes or foreign drafts)", "reset in_flight = false"]
  - from: ChannelPrefsView
    event: PREF_TOGGLE
    to: ChannelPrefsView
    guards: [isActorValid, canConfigurePrefs, isNotInFlight]
    effects: ["toggle user message provider preference (email/popup/airnotifier/sms) respecting Forced/Disallowed locks", "reset in_flight = false"]
  - from: ChannelPrefsView
    event: COMM_CONFIGURE
    to: ChannelPrefsView
    guards: [isActorValid, hasCourse, canConfigureComm, isNotInFlight]
    effects: ["configure communication provider (None/CustomLink/Matrix), deactivate old room & remove old members on switch, queue current group/course members sync", "reset in_flight = false"]
  - from: ChannelPrefsView
    event: SMS_GATEWAY_TOGGLE
    to: ChannelPrefsView
    guards: [isActorValid, canManageSmsGateway, isNotInFlight]
    effects: ["enable/disable SMS gateway (Aws/Modica) with pre-hook check; fail-closed if no enabled gateway remains", "reset in_flight = false"]
```

## Стабильные ключи интерфейса (`wf_w11_*`)

| Ключ | Область | Назначение |
|---|---|---|
| `wf_w11_root` | `region` | Корневой контейнер экрана календаря, чата и настроек каналов |
| `wf_w11_tab_calendar` | nav | Переключение на вкладку «Календарь» (`TAB_CALENDAR`) |
| `wf_w11_tab_chat` | nav | Переключение на вкладку «Чат и публикации» (`TAB_CHAT`) |
| `wf_w11_tab_channels` | nav | Переключение на вкладку «Настройки каналов» (`TAB_CHANNELS`) |
| `wf_w11_event_create_repeat` | calendar | Создание серии повторяющихся событий с сохранением локального времени через DST (`EVENT_CREATE_REPEAT`) |
| `wf_w11_event_delete_single` | calendar | Удаление выбранного события / переназначение родителя серии (`EVENT_DELETE_SINGLE`) |
| `wf_w11_subscription_poll` | calendar | Синхронизация подписки iCal (`SUBSCRIPTION_POLL`) |
| `wf_w11_message_send` | chat | Отправка сообщения в беседу с проверкой разрешений и предпочтений (`MESSAGE_SEND`) |
| `wf_w11_message_retry_deliver` | chat/channels | Повторная доставка очереди с динамической перепроверкой группы, блокировок и предпочтений (`MESSAGE_RETRY_DELIVER`) |
| `wf_w11_user_block_toggle` | chat | Блокировка / разблокировка собеседника (`USER_BLOCK_TOGGLE`) |
| `wf_w11_social_post` | chat/social | Публикация записи блога, заметки или комментария (`SOCIAL_POST`) |
| `wf_w11_rss_fetch` | chat/rss | Чтение RSS-ленты по токену с проверкой приватности (`RSS_FETCH`) |
| `wf_w11_pref_toggle` | channels | Переключение пользовательского предпочтения канала доставки (`PREF_TOGGLE`) |
| `wf_w11_comm_configure` | channels | Настройка коммуникационного сервиса курса (`CustomLink`/`Matrix`/`None`) (`COMM_CONFIGURE`) |
| `wf_w11_sms_gateway_toggle` | channels | Включение / отключение SMS-шлюза (`Aws`/`Modica`) (`SMS_GATEWAY_TOGGLE`) |

## Матрица `UI_ACTIONS` (`1:1` с `transitions`; `default_unlisted_roles: read_only_or_hidden`)

| Условие | Роль | Доступные действия (`required_actions` — каждое строго при выполнении его условия) | Запрещённые действия (`forbidden_actions`) |
|---|---|---|---|
| `!actor_valid` или `in_flight == true` | `Guest` / неактивный / `in_flight` | — | все 14 `wf_w11_*` |
| `actor_valid`, `!in_flight` | `Student` | **nav:** `wf_w11_tab_calendar`, `wf_w11_tab_chat`, `wf_w11_tab_channels`; **CalendarView:** `wf_w11_event_create_repeat` (if `can_manage_calendar && is_calendar_scope_allowed`), `wf_w11_event_delete_single` (if `has_selected_event && can_edit_selected_event`), `wf_w11_subscription_poll` (if `has_selected_subscription && can_manage_selected_subscription`); **ChatView:** `wf_w11_message_send` (if `can_send_message`), `wf_w11_message_retry_deliver` (if `has_pending_delivery && can_retry_selected_delivery`), `wf_w11_user_block_toggle` (if `has_target_user`), `wf_w11_social_post` (if `can_post_social`), `wf_w11_rss_fetch` (if `is_rss_enabled`); **ChannelPrefsView:** `wf_w11_pref_toggle` (if `can_configure_prefs`), `wf_w11_message_retry_deliver` (if `has_pending_delivery && can_retry_selected_delivery`) | `wf_w11_comm_configure`, `wf_w11_sms_gateway_toggle` |
| `actor_valid`, `!in_flight` | владелец `Teacher` (`can_manage_course`) | все действия `Student` на соответствующих вкладках + **ChannelPrefsView:** `wf_w11_comm_configure` (if `has_course && can_configure_comm`) | `wf_w11_sms_gateway_toggle` |
| `actor_valid`, `!in_flight` | `Admin` | все действия `Teacher` + **ChannelPrefsView:** `wf_w11_sms_gateway_toggle` (if `can_manage_sms_gateway`) | — |
| `actor_valid`, `!in_flight` | не-владелец `Teacher` (не записанный / чужой курс) | **nav:** `wf_w11_tab_calendar`, `wf_w11_tab_chat`, `wf_w11_tab_channels`; **CalendarView:** `wf_w11_event_create_repeat` (if `can_manage_calendar && is_calendar_scope_allowed`), `wf_w11_event_delete_single` (if `has_selected_event && can_edit_selected_event`), `wf_w11_subscription_poll` (if `has_selected_subscription && can_manage_selected_subscription`); **ChatView:** `wf_w11_message_send` (if `can_send_message`), `wf_w11_message_retry_deliver` (if `has_pending_delivery && can_retry_selected_delivery`), `wf_w11_user_block_toggle` (if `has_target_user`), `wf_w11_social_post` (if `can_post_social` для собственного блога/комментария), `wf_w11_rss_fetch` (if `is_rss_enabled`); **ChannelPrefsView:** `wf_w11_pref_toggle` (if `can_configure_prefs`), `wf_w11_message_retry_deliver` (if `has_pending_delivery && can_retry_selected_delivery`) | `wf_w11_comm_configure`, `wf_w11_sms_gateway_toggle` |

## Обязательная изоляция приватности, получателей и повторной доставки

- **Смена группы при повторе доставки (`MESSAGE_RETRY_DELIVER`):** при повторной доставке сообщения в групповую беседу или комнату коммуникаций система **обязана** повторно проверить текущее членство в группе курса (`CourseStore.is_group_member`), активную запись на курс (`EnrolStore.is_enrolled(..., only_active=true)`), список блокировок, флаг `ismuted`, предпочтения канала и `emailstop`/`status == Active`. Исключённый из группы или заблокированный пользователь **не получает** сообщение при повторе, а изменённые настройки канала немедленно учитываются; вновь добавленный в группу не получает ретроактивно старые сообщения (но синхронизируется в `CommUserSync` комнаты и получает последующие).
- **Личные заметки (`Personal`) и черновики блогов (`Draft`):** в структуре заметки разделены `subject_user_id` (`post.userid` — субъект, о котором заметка) и `author_id` (`post.usermodified` — автор заметки). Личные заметки (`Personal`) видны, редактируются и удаляются **только автором (`note.author_id == actor_id`)** при наличии прав `notes:view`/`notes:manage` — они никогда не утекают ни субъекту заметки, ни другим преподавателям. Чужие черновики блогов скрыты без `moodle/blog:viewdrafts`.
- **Скрытые курсы и групповые события календаря:** события скрытого курса или чужой группы не раскрываются студенту в списке календаря и при экспорте iCal (`MDL-74915`).
- **Чувствительные SMS (`is_sensitive`) и RSS-токены:** в журнале/UI содержимое `is_sensitive` SMS занулено (`""`) и номер маскируется; невалидный RSS-токен или отключённый `enablerssfeeds` скрывает ленту.
- **`DoubleActivateGuard`:** при любой ошибке, отказе прав или невалидном вводе `in_flight` безусловно сбрасывается в `false`.
- **Доступность (`a11y`):** все вкладки, кнопки, поля ввода, списки событий, сообщений и каналов имеют осмысленные `a11y` имена/роли; `Tab`/`Shift+Tab` следует порядку чтения; при `Reduced`/`Instant` анимация не является единственным каналом обратной связи; `d2 == d1` на прогретых redraw-кадрах.
