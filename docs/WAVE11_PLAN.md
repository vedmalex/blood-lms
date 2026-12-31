---
workflow: wave-coding
version: "1.0.0"
state: ARCHIVED
gate_verdict: { authority: critic, verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, at: "2026-12-31T11:41:35+03:00" }
revise_count: 2
updated_at: "2026-12-31T11:45:00+03:00"
---

# W11. Календари (`calendar`, `calendartype`), подписки, беседы (`message`), уведомления, SMS (`sms`, `smsgateway`), коммуникационные сервисы (`communication`), комментарии (`comment`), блог (`blog`), заметки (`notes`), RSS (`rss`) и Calendar/Messages/Comms/UI DST

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium (High)`, `DST: PASS`, `revise_count: 2`, `0` открытых замечаний CRITICAL/HIGH/MEDIUM/LOW). Базовая ревизия: `716b58d` (`230/230` тестов GREEN → после интеграции W11 `264/264` тестов GREEN, 12 эталонов DST W1–W11 в `scripts/check`, Blood `0.0.28`).
- **Scope** — волна W11 (in-memory/contract слой `src/comms/`, `namespace lms.comms` + декларативный UI-воркфлоу [09-calendar-messages-comms.md](domain/workflows/09-calendar-messages-comms.md) + нативный `pkg/ui` экран `src/ui/comms_view.blood` [календарь, чат и публикации, настройки каналов] + Calendar/Messages/Comms/UI DST `w11-jsonl-1` + `docs/evidence/w11-replay.tsv`) на **Blood `0.0.28`** по [CORE_PLAN.md](CORE_PLAN.md), [SPEC.md](SPEC.md), [DST_PROTOCOL.md](DST_PROTOCOL.md), [blood-ui](../skills/blood-ui/SKILL.md), [blood-ui-testing](../skills/blood-ui-testing/SKILL.md) и [ui-workflow-qa](../skills/ui-workflow-qa/SKILL.md).
- **Связанные эталонные исходники Moodle:**
  - Целевой эталон матрицы: `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`).
  - Локальное read-only дерево сверки контрактов: `/Users/vedmalex/work/Moodle/moodle` (`tag: v5.3.0`, `2026100500.00`, `42622298f`). **Примечание `unable_to_verify`:** изменение `MDL-84943` (`smsgateway_aws`, `Changed`, `release-notes.tsv:342`, `5.3.2+`) отсутствует в локальном `v5.3.0`; его точный патч фиксируется к повторной сверке на живом `5.3.2+` в W18.
  - Файлы эталона: `public/calendar/{lib.php,externallib.php,export_execute.php,classes/rrule_manager.php}`, `public/calendar/type/gregorian/classes/structure.php`, `public/message/{lib.php,classes/api.php,externallib.php}`, `public/lib/messagelib.php`, `public/lib/classes/message/manager.php`, `public/message/output/{airnotifier,email,popup,sms}/`, `public/communication/{classes/api.php,classes/processor.php,classes/hook_listener.php,provider/{customlink,matrix}/}`, `public/sms/{classes/manager.php,classes/gateway.php,classes/message_status.php,gateway/{aws,modica}/}`, `public/comment/classes/manager.php`, `public/blog/{lib.php,locallib.php,rsslib.php}`, `public/notes/{lib.php,externallib.php}`, `public/rss/file.php`, `public/lib/rsslib.php`, `public/lib/db/{install.xml,access.php,tasks.php,messages.php}`.
- **Model matrix** — по [AGENTS.md](../AGENTS.md): координатор/планирование — текущая сессия; **вся делегированная работа (`PLAN_GATE`, реализация `W11-A → W11-B → W11-C`, `DA_GATE`) — `Gemini Helium (High)`**.
- **Risks (сверено с `RISK_REGISTER.md`):** `R8`, `R10`, `R11`, `R13`, `R14`, `R16` остаются открыты (SQL DDL и живые таблицы W11 остаются в W17–W18; при интеграции W11 в `R14` будет добавлена заметка о повторной сверке `MDL-84943` на `5.3.2+`); `R12` расширяется на headless W11 (`w11-replay.tsv`); `R2`, `R7`, `R9`, `R15` не затрагиваются.

## Контракт доступа к данным и плагинам (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`; read-only сверка по локальному `v5.3.0` + `release-notes.tsv` для `MDL-84943`).
- **СУБД:** W11 реализует детерминированный in-memory/contract слой (`src/comms/`, `namespace lms.comms`) без изменения схемы БД Moodle. Все **27 логических таблиц W11 (21 core + 6 plugin)** соответствуют XMLDB:
  - **Core (21 в `public/lib/db/install.xml`):** `event`, `event_subscriptions`, `messages`, `message_conversations`, `message_conversation_members`, `message_conversation_actions`, `message_user_actions`, `notifications`, `message_contacts`, `message_contact_requests`, `message_users_blocked`, `message_providers`, `message_processors`, `communication`, `communication_user`, `sms_messages`, `sms_gateways`, `comments`, `post` (единая для `module='blog'` и `module='notes'`), `blog_association`, `blog_external` (legacy `message`/`message_read`/`messageinbound_*` учитываются как устаревшие/перенос в W17).
  - **Plugin (6):** `communication_customlink`, `matrix_room`, `message_airnotifier_devices`, `message_email_messages`, `message_popup`, `message_popup_notifications`. (`calendartype_gregorian`, `message_sms`, `smsgateway_aws`, `smsgateway_modica` собственных таблиц не имеют.)
- **Состав и версии компонентов (8 подсистем + 4 plugintypes + 9 плагинов W11, `2026100500`):**
  - подсистемы (8): `calendar`, `message`, `communication`, `sms`, `comment`, `blog`, `notes`, `rss`;
  - plugintypes (4) и 9 плагинов: `calendartype_gregorian`; `message_airnotifier`, `message_email`, `message_popup`, `message_sms`; `communication_customlink`, `communication_matrix`; `smsgateway_aws`, `smsgateway_modica` (**0 плагинов с 0 upstream-тестами** в `docs/moodle-tests.tsv`, всего 131 upstream test-файл W11).
- **Учёт 4 записей `docs/migration/release-notes.tsv` с `wave_hint=W11` (`lines 58, 108, 146, 342`) + 1 смежной строки `core_user` (`wave_hint=W4`, `line 130`, `MDL-87795`):**
  - `MDL-87426` (`5.2`, Removed, `core_calendar` и `core_message`, `lines 58, 108`): не воспроизводим удалённые `\core_external\external_api\calendar_information::prepare_for_view()`, `\core_calendar_renderer::event()`, `\core_message\helper::create_messages()`, `\core_message\helper::get_conversations_legacy_formatter()`.
  - `MDL-87795` (`5.2`, Added, `core_user` [`line 130`] / `message_airnotifier` [`line 146`]): поддержка `user_remove_user_device` по `(device_id, user_id)` и плановой задачи `message_airnotifier\task\cleanup_task` для удаления осиротевших `message_airnotifier_devices`.
  - `MDL-84943` (`5.3.2+`, Changed, `smsgateway_aws`, `line 342`): помечено `unable_to_verify` на локальном `v5.3.0`; в W11 реализуется корректный контракт `smsgateway_aws` без ошибки `isset($config->countrycode)` и `smsgateway_modica` без ошибки локальной `$config` из `v5.3.0`, а точный дифф `MDL-84943` сверяется на живом `5.3.2+` в W18.
- **Capabilities (`register_comms_capabilities(mut rbac: lms.auth.RbacStore)` — 34 штуки):**
  - Calendar (3): `moodle/calendar:manageownentries`, `moodle/calendar:managegroupentries`, `moodle/calendar:manageentries`.
  - Message (11 + 1 plugin): `moodle/site:readallmessages`, `moodle/site:manageallmessaging`, `moodle/site:deleteanymessage`, `moodle/site:sendmessage`, `moodle/site:senderrormessage`, `moodle/site:deleteownmessage`, `moodle/site:messageanyuser`, `moodle/user:editmessageprofile`, `moodle/user:editownmessageprofile`, `moodle/course:editcoursewelcomemessage`, `moodle/badges:configuremessages`, `message/airnotifier:managedevice`.
  - Communication (1 + 1 plugin): `moodle/course:configurecoursecommunication`, `communication/matrix:moderator`.
  - Comment (3 + 4 competency): `moodle/comment:view`, `moodle/comment:post`, `moodle/comment:delete`, `moodle/competency:plancomment`, `moodle/competency:plancommentown`, `moodle/competency:usercompetencycomment`, `moodle/competency:usercompetencycommentown`.
  - Blog (7): `moodle/blog:view`, `moodle/blog:search`, `moodle/blog:viewdrafts`, `moodle/blog:create`, `moodle/blog:manageentries`, `moodle/blog:manageexternal`, `moodle/user:readuserblogs`.
  - Notes (2): `moodle/notes:view`, `moodle/notes:manage`.
  - Cross-wave (1, идемпотентно): `moodle/site:accessallgroups`.
- **Ключевые `event-class` W11 (`EventKey { kind: "event-class", name, source }`):**
  - 37 ядровых классов событий: Calendar (`calendar_event_{created,deleted,updated}`, `calendar_subscription_{created,deleted,updated}` — 6), Message (`group_message_sent`, `message_contact_{added,removed}`, `message_deleted`, `message_sent`, `message_user_{blocked,unblocked}`, `message_viewed`, `notification_{sent,viewed}` — 10), Comment (`comment_{created,deleted}`, `comments_viewed`, `competency_comment_{created,deleted}` — 5), Blog (`blog_association_{created,deleted}`, `blog_comment_{created,deleted}`, `blog_entries_viewed`, `blog_entry_{created,deleted,updated}`, `blog_external_{added,removed,updated,viewed}` — 12), Notes (`note_{created,deleted,updated}`, `notes_viewed` — 4).
  - Наблюдатель `message_email\event_observers::message_viewed` на `message_viewed` удаляет доставляемую строку из `message_email_messages` по `(useridto, messageid)`.
- **Плановые и отложенные задачи W11:** `calendar_cron_task`, `blog_cron_task`, `synchronise_providers_task` (+ room adhoc tasks), `message_airnotifier\task\cleanup_task`, `message_email\task\send_email_task`, `send_sms_task`.
- **Расширенный профиль пользователя `CommsUserProfile` в `CommsStore`:**
  - `src/auth/users.blood` **не изменяется** (0 риска для W4–W10 replay digests). Поля `emailstop`, `phone2`, `message_privacy` (`CourseMember`/`OnlyContacts`/`Site`), `timezone` (`lms.ui_model.TimeZone`), `rss_token` хранятся в `CommsStore.profiles`.

## Точные контракты и граничные правила

### 1. Календарь (`calendar`) и `calendartype_gregorian`

- **Григорианский тип (`calendartype_gregorian`):** год строго в диапазоне `1900..=2050`, високосные годы и длины месяцев через `lms.ui_model.{is_leap_year, days_in_month}` + обратная конвертация `unix_ts <-> LocalDateTime` в `TimeZone` (`Utc`, `EuropeMoscow`, `AmericaNewYork` с `resolve_utc_offset_minutes`, включая `spring_forward` и `fall_back`).
- **Типы событий (`CalendarEventType` — внутренние теги Blood; в БД Moodle хранятся `event.type` ∈ `{0=Standard, 1=Action}` и строковый `event.eventtype` `'site'/'course'/'category'/'group'/'user'`):** `Site(1)`, `Course(2)`, `Category(16)`, `Group(4)`, `User(8)`, `ModuleAction` (связь с `modulename` и `instance_id`).
- **Повторяющиеся события (`repeat_id`) и детерминированный DST-контракт:**
  - При `create_event(..., repeats >= 1)` (`MAX_REPEAT_COUNT = 260`): родитель получает `repeat_id = parent.id`. Если исходное локальное время родителя попадает в несуществующий час `spring_forward` (`02:00..02:59` в `America/New_York`), создание немедленно отклоняется с `CommsError.DstNonExistentLocalTime`. Для последующих экземпляров `i = 1..repeats-1` прибавляются `7 * i` календарных дней **в локальной таймзоне пользователя** (`add_local_days`); при попадании отдельного повторения на `spring_forward` `02:xx` это конкретное повторение сдвигается на `+1` час (`03:xx`), тогда как остальные недели сохраняют исходный локальный час; для `fall_back` (`01:00..01:59`) фиксируется первый проход **`fold = 0u8` (EDT)**!
  - `update_event(..., edit_all_repeats)`: при `edit_all_repeats == true && repeat_id > 0` обновляет серию (`name`, `description_sanitized`, `timeduration`, `group_id`, `course_id`) и сдвигает каждое событие серии **в локальном времени** (`LocalTimePreserve`: добавление локальной дельты дней/минут и повторное разрешение через `resolve_utc_offset_minutes` с `fold = 0u8`, что осознанно улучшает поведение Moodle `calendar/lib.php:647-649`, исключая сдвиг локального часа на ±1ч через DST).
  - `delete_event(id, delete_all_repeats)`: если `delete_all_repeats == false` и удаляется родитель (`id == repeat_id`), следующее по возрастанию `id` событие в серии повышается до нового `repeat_id` и публикует `calendar_event_updated`; при `delete_all_repeats == true` удаляются все события серии по одному.
- **Видимость, права и приватность (`can_view_event` / `can_edit_event` / `can_delete_event` / `query_events`):**
  - `Site` видят все (вкл. активных и гостя при `visible == true`).
  - `Category`: категория существует и эффективно видима (или у актора `manageentries`).
  - `Course`: курс не `DeletionPending` и видим актору (`courses.is_course_visible_to`) + (`manageentries` или `enrol.is_enrolled(..., only_active=true)`).
  - `Group`: `manageentries` или `managegroupentries` (с `accessallgroups` или членством) или активный записанный студент являющийся членом `group_id` (`courses.is_group_member(group_id, actor_id)`).
  - `User`: только владелец (`event.user_id == actor_id`) или `manageentries` (не чужой приватный для обычных пользователей).
  - `ModuleAction`: `visible` и активный доступ; ручное редактирование/удаление событий из `component` или внешней `subscription_id` запрещено (`AccessDenied`).
  - `query_events` при пустом фильтре работает **fail-closed** (возвращает пустой список, а не все события) и скрывает скрытые события/курсы от не-менеджеров.
- **Подписки iCal (`event_subscriptions`) и экспорт:**
  - `run_calendar_cron_task(now)` опрашивает подписки с `pollinterval > 0 && lastupdated + pollinterval < now`.
  - Дедупликация по `(uuid, subscription_id)`; `timeduration == DAY_SECS` с `00:00:00` в локальном времени нормализуется в `0` (`all-day` quirk).
  - При пересинхронизации поддерживаем явный `SyncPruneMode`: `MoodleCountHeuristic` (удаляет отсутствующие UUID только при `old_uuids.len() > incoming.len()`) и `StrictDiff` (по умолчанию в UI/подписках с полным перечнем, чтобы не зависеть от совпадения количества).
  - `get_calendar_export_token` требует `enable_calendar_export == true` и генерирует детерминированный `BLAKE3` токен по `(user_id, salt)`; `export_calendar_events` фильтрует события курса через актуальный `is_enrolled` и текущее пересечение групп (`MDL-74915`).

### 2. Беседы, уведомления и 4 плагина доставки (`message` + `airnotifier/email/popup/sms`)

- **Типы бесед (`ConversationType`):** `Individual=1`, `Group=2`, `r#Self=3`; `MESSAGE_MAX_LENGTH = 4096`; `MessagePrivacy` (`CourseMember=0`, `OnlyContacts=1`, `Site=2`).
- **Контакты и блокировки:** `create_contact_request`, `confirm_contact_request` (взаимно добавляет контакт и удаляет запрос), `decline_contact_request`, `delete_contact`, `block_user`, `unblock_user`.
- **`can_contact_user(sender_id, recipient_id, now)` (точный приоритет Moodle `message/classes/api.php:2441-2504`):**
  1. Активный `sender_id` с `moodle/site:sendmessage` (system) и активный не-удалённый `recipient_id` (иначе `false`). (`moodle/site:readallmessages` и `moodle/site:manageallmessaging` **НЕ** дают байпас `can_contact_user`!)
  2. Если `sender_id == recipient_id` или `rbac.has_capability(sender_id, "moodle/site:messageanyuser", SYSTEM_CONTEXT_ID)` → `true`.
  3. Если `is_blocked(recipient_id, sender_id)` → проверяются общие активные курсы: **только если** в одном из общих курсов у `sender_id` есть `moodle/site:messageanyuser` в контексте этого курса (`api.php:2492-2501`), возвращается `true`; иначе блокировка даёт жёсткий отказ `false`.
  4. Иначе (не заблокирован): если `recipient.privacy == Site` и `!cfg.messaging_all_users`, эффективная приватность понижается до **`CourseMember`** (не до `OnlyContacts`!).
  5. Если эффективная приватность == `Site` (при `messaging_all_users == true`) → `true`; если `is_contact(sender, recipient)` → `true`; если эффективная приватность == `CourseMember` и у пользователей есть хотя бы один общий активный курс (`enrol.get_users_courses(..., only_active=true)`) → `true`; иначе проверяется course-level `moodle/site:messageanyuser` в общем активном курсе → `true` / `false`.
- **Групповые беседы и динамическая перепроверка получателей при доставке и повторе (ключевой инвариант W11 и DST!):**
  - Беседа `Group` может быть привязана к `(course_id, group_id)` (`component = "core_course"`, `item_type = "groups"`).
  - **В отличие от бага снапшота в Moodle `manager.php` / `send_email_task.php`:**
    1. Отправка сообщения (`send_message_to_conversation`) и уведомления (`send_notification`) ставит в очередь записи доставки (`DeliveryItem { delivery_id, conv_id, msg_id, notif_id, recipient_id, processor, status, attempts }`) для участников на момент `t0` с уникальным `delivery_id` (идемпотентность: повтор того же `delivery_id` не создаёт дубль). **Новые участники, добавленные в группу позже (`t1 > t0`), не получают ретроактивно старые сообщения (сохраняется приватность переписки до вступления), но синхронизируются в `CommUserSync` комнаты и получают новые сообщения (`t2 > t1`).**
    2. При фактической доставке и **при каждом повторе (`retry_delivery` / `run_send_email_task`)** на текущий момент `now` заново вычисляется `verify_delivery_eligibility(store, users, courses, enrol, item, now)`:
       - получатель существует, `UserStatus.Active`, и для non-`Forced` `!profile.emailstop`;
       - для `Individual` беседы: `!is_blocked(recipient, sender)` (и `can_contact_user`);
       - для `Group` беседы с `course_id > 0`: получатель всё ещё в `message_conversation_members`, активно записан в курс (`enrol.is_enrolled(courses, users, course_id, recipient_id, true, now)`) **и** если `group_id > 0` — состоит в актуальной группе (`courses.is_group_member(group_id, recipient_id)`)! При несоответствии получатель исключается (`SkippedRevokedPermission`, без доставки) и аудируется в журнале доставки;
       - проверка `is_muted` (`CONVERSATION_ACTION_MUTED` — при `muted` пропускаются все процессоры, включая `Forced`!) и актуального разрешения канала: `MessagePermitted` (`Disallowed`, `Permitted`, `Forced`) + user preference (`email` / `popup` / `airnotifier` / `sms`).
- **4 плагина доставки (`message_*`):**
  - **`message_popup`:** пишет `message_popup_notifications` **только** для `notification == true` (и `from != to` или `anonymous`); обычные чат-сообщения при этом доставляются в историю беседы через `force_process_messages()` (`message_output_popup.php:113`); `mark_notification_read` / `mark_all_notifications_read`.
  - **`message_email`:** индивидуальные сообщения и уведомления доставляются сразу (если разрешено); групповые сообщения ставятся в `message_email_messages` и обрабатываются `run_send_email_task(now)` с полной динамической перепроверкой группы/прав/предпочтений! Наблюдатель `on_message_viewed(user_id, message_id)` удаляет ожидающую строку из `message_email_messages`.
  - **`message_airnotifier`:** регистрация устройства `UserDevice`, включение/отключение (`message/airnotifier:managedevice`), `remove_user_device(device_id, user_id)` (`MDL-87795`), `run_airnotifier_cleanup_task()` удаляет осиротевшие `message_airnotifier_devices` без родительского `UserDevice`.
  - **`message_sms`:** требует `UserStatus.Active`, непустой `phone2`, `!no_sms_ever` (исправлен баг Moodle отсутствующего `global $CFG`) и делегирует в `sms.send_sms`.

### 3. Коммуникационные сервисы (`communication` + `customlink`/`matrix`) и SMS (`sms` + `aws`/`modica`)

- **`communication` (`CommProvider` = `r#None` | `CustomLink` | `Matrix`):**
  - `configure_communication` проверяет `moodle/course:configurecoursecommunication` (или `can_manage_course`). Для `CustomLink` валидирует `http://`/`https://` URL (<= 255 символов, без управляющих символов).
  - При смене провайдера: переводит старую комнату в `active = false`, помечает всех текущих `CommUserSync` как `deleted = true`, создаёт/активирует новый провайдер и добавляет актуальных участников курса/группы.
  - `sync_room_membership(course_id, group_id)` и `run_synchronise_providers_task`: синхронизирует участников с актуальными `enrol.is_enrolled` и `courses.is_group_member` — удалённые из группы пользователи помечаются `deleted = true` и отключаются от комнаты.
  - `communication_matrix`: расчёт уровней прав (`Default=0`, `Moderator=50`, `MoodleModerator=51` по `communication/matrix:moderator`, `SiteAdmin=90`, `Maximum=100`).
- **`sms` (`smsgateway_aws`, `smsgateway_modica`):**
  - `format_sms_number(raw, country_code)`: удаляет `[ ()-]`, убирает ведущий `0`, добавляет `+$country_code`.
  - Ограничение длины `SMS_MESSAGE_LENGTH_LIMIT = 480`: при превышении вырезает `https?://...` ссылки; если всё ещё `> 480`, возвращает `SmsStatus.MessageOverSize` (или явный reject, не молчаливую порчу!).
  - `is_sensitive == true && is_async == true` → `CommsError.InvalidInput` в **обоих** входах (`send_sms` и `send_sms_message`, закрывая пропуск в Moodle `manager.php:95-115`). При `is_sensitive == true` в сохранённом аудите `sms_messages` поле `content` очищается (`""`, маппинг на nullable `TEXT NULL` в XMLDB для W17–W18) и номер маскируется (видны только последние 4 цифры; осознанное усиление Blood относительно Moodle `manager.php:225-231`).
  - Выбор шлюза: фильтрует **только `enabled == true`** (в т.ч. при явном `gateway_id`, закрывая quirk `manager.php:L149-154`), берёт максимальный `priority`, при равном `priority` (`50` у `aws` и `modica`) детерминированный tie-break по **возрастанию `gateway.id`** (никогда порядок `Map`), fail-closed `SmsStatus.GatewayNotAvailable`, если нет включённого шлюза. `set_gateway_status` и `delete_gateway` проверяют pre-hook отмену.

### 4. Социальные подсистемы: `comment`, `blog`, `notes`, `rss`

- **`comment`:** области `BlogEntry`, `CompetencyPlan`, `UserCompetency`, `CourseModule`; `add_comment` требует `moodle/comment:post`, не-`Guest`, санитизирует `content`, проверяет право доступа к целевому объекту через area-валидацию (для `BlogEntry` вызывает `blog_comment_permissions` / `can_view_blog_entry`, запрещая гостю и постороннему комментировать не-`Public` / `Draft` пост); `delete_comment` требует `moodle/comment:delete` или авторство при действующем `comment:post`.
- **`blog` (`module='blog'`):** уровни `Draft`, `Site`, `Public`; создание/правка требуют `enable_blogs` + `moodle/blog:create` (или `blog:manageentries`); просмотр (`can_view_blog_entry`): автор или `blog:manageentries` видят всё; чужой `Draft` требует `moodle/blog:viewdrafts`; `Site` запрещён для `Guest`; `User`-level контекст проверяет `moodle/user:readuserblogs`; `run_blog_cron_task(now)` проверяет флаги конфигурации `use_external_blogs` и `use_blog_associations`, синхронизирует `BlogExternal` при `timefetched == 0 || timefetched < now - external_blog_cron_time` и удаляет осиротевшие `BlogAssociation` (чей `context_id` отсутствует в `RbacStore`).
- **`notes` (`module='notes'`):** уровни `Personal` (`draft`), `Course` (`public`), `Site` (`site`). В `NoteRecord` явно разделены **`subject_user_id` (`post.userid` — пользователь, о котором заметка)** и **`author_id` (`post.usermodified` — автор заметки)**. `Course`-заметки требуют `enable_notes`, `moodle/notes:view` / `moodle/notes:manage` и существующий не-`SITEID` курс; `Site`-заметки требуют `course_id == SITEID (1)` и `moodle/notes:manage`/`notes:view` в `SYSTEM_CONTEXT_ID`. **Строго fail-closed изоляция (закрытие дыры Moodle `notes/externallib.php` `get_notes`/`delete_notes`):** заметки уровня `Personal` доступны на чтение, изменение и удаление **исключительно автору (`note.author_id == actor_id`)** при наличии прав в контексте курса — они никогда не утекают ни `subject_user_id`, ни другим преподавателям курса!
- **`rss`:** `issue_rss_token(user_id)` / `revoke_rss_token(user_id)`; `get_rss_feed(context_id, token, component, item_id, now)` — fail-closed при `!enable_rss_feeds` (`CommsError.RssDisabled`), **явно отклоняет legacy Moodle 1.9 числовые токены** (без guest-редиректа из `rss/file.php:65-104`) и любые невалидные/не-`Active` токены (`CommsError.AccessDenied`); фильтрует выдачу строго через права пользователя (`can_view_blog_entry` / `can_view_event` / `is_enrolled`), никогда не утекая личными заметками или чужими черновиками.

## Out of scope (явный перенос; `docs/migration/coverage.tsv` остаётся `blocked`)

- **85 external services W11** (`core_blog_*` 7, `core_calendar_*` 17, `core_comment_*` 3, `core_message_*` 45, `core_notes_*` 6, `core_sms_set_gateway_status` 1, `message_airnotifier_*` 4, `message_popup_*` 2) — **W12**.
- **Блоки W15:** `block_blog_menu`, `block_blog_recent`, `block_blog_tags`, `block_calendar_month`, `block_calendar_upcoming`, `block_comments`, `block_rss_client`.
- **Админ-инструменты W17:** `tool_messageinbound` (`cleanup_task`, `pickup_task`, `messageinbound_*` таблицы).
- **Реальные внешние транспорты (SMTP/AWS SNS/Modica HTTP/Matrix Homeserver/FCM/APNS)**, **SQL DDL и живые таблицы 21+6 таблиц W11**, **131 upstream PHPUnit/Behat тест**, повторная сверка `MDL-84943` на живом `5.3.2+` — **W17–W18**.
- Реальные устройства UI (Desktop/Web/iOS/Android) — за пределами headless `pkg/ui`.

## Порядок треков (строго последовательно `W11-A → W11-B → W11-C`)

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `docs/WAVE11_PLAN.md`, `docs/domain/workflows/09-calendar-messages-comms.md`, `main.blood`, `scripts/check`, `docs/evidence/w11-replay.tsv`, `docs/CORE_PLAN.md`, `docs/MIGRATION.md`, `DEVLOG.md`, `RISK_REGISTER.md` | План и спецификация `09-calendar-messages-comms.md`, координация `PLAN_GATE`, интеграция `DST_MODE=w11` / `w11-sweep` в `main.blood`, сверка `docs/evidence/w11-replay.tsv` в `scripts/check`, полная регрессия W1–W11 (12 эталонов), архивация, коммиты. |
| W11-A | `src/comms/**`, `tests/comms/**` | После `PLAN_GATE PASS` реализовать `lms.comms` (`types.blood`, `calendar.blood`, `messaging.blood`, `communication_sms.blood`, `social.blood`, `dispatch.blood`) + `tests/comms/comms_tests.blood` (RED → GREEN, `blood test --replay bt1_...`). Не трогать остальные `src/*`. |
| W11-B | `src/ui/comms_view.blood`, `tests/ui/comms_ui_tests.blood` | После W11-A реализовать нативный `pkg/ui` MVU-экран `lms.ui.comms` (`wf_w11_root` + 14 `wf_w11_*`, `CommsUiPerms`) + headless Level 1 тесты (RED → GREEN: 3 вкладки, повторяющиеся события, чат/блокировка, смена группы при повторе, настройки каналов/SMS, изоляция `Personal` notes и `Guest`, `DoubleActivateGuard`, RTL, `Reduced`/`Instant`, `Tab`/`Shift+Tab`, `a11y`, `d2 == d1` на redraw). Не трогать остальные `src/ui/*`. |
| W11-C | `src/dst/comms_sim.blood`, `tests/dst/comms_sim_tests.blood` | После W11-B реализовать нативный DST W11 (`w11-jsonl-1`, `DST_W11_PROFILE = "comms-ui"`, 7 fault-маркеров, 7 шаговых инвариантов с реальной порчей состояния, 100-seed sweep `1..100` × 2 с ≥90 уникальными дайджестами) + RED → GREEN с `blood test --replay bt1_...`. Не трогать остальные `src/dst/*`. |

### Детализация треков

1. **Трек `W11-A` (`src/comms/**`, `tests/comms/comms_tests.blood`):**
   - `types.blood`: `CommsError`, 34 capabilities + `register_comms_capabilities`, `CommsUserProfile`, `EventKey` и `make_event_id`, структуры и `CommsStore`.
   - `calendar.blood`: `calendartype_gregorian` (`1900..=2050`), DST-сохраняющие повторяющиеся события (`spring_forward` reject/shift + `fall_back` `fold=0u8`), редактирование (`LocalTimePreserve`)/удаление серии с переназначением `repeat_id`, права/видимость/приватность событий и скрытых курсов, `event_subscriptions` (`calendar_cron_task`, `uuid` dedup, all-day `DAY_SECS->0` quirk, `SyncPruneMode`), экспорт-токен и фильтрация по группам (`MDL-74915`).
   - `messaging.blood`: беседы `Individual`/`Group`/`Self`, контакты/запросы/блокировки, `can_contact_user` (без байпаса `readallmessages`/`manageallmessaging`, course `site:messageanyuser` поверх блока, `Site->CourseMember` при `!messaging_all_users`), **динамическая перепроверка получателей (членство в группе `courses.is_group_member`, активный enrol, блокировки, `ismuted`, `MessagePermitted` + предпочтения, `emailstop`) при отправке и каждом повторе доставки**, `message_popup`, `message_email` (`send_email_task` + `on_message_viewed`), `message_airnotifier` (`cleanup_task` `MDL-87795`), `message_sms`.
   - `communication_sms.blood`: `communication` + `customlink`/`matrix` (смена провайдера, синхронизация участников при смене группы, power levels `0/50/51/90/100`), `sms` + `smsgateway_{aws,modica}` (форматирование номера, лимит 480 + вырезание URL, `is_sensitive && is_async` в обоих входах, маскирование, детерминированный tie-break по `gateway.id`, fail-closed выбор только `enabled` шлюза).
   - `social.blood`: `comment` (с делегированием `blog_comment_permissions`), `blog` (`Draft`/`Site`/`Public`, `blog_cron_task` синк внешних лент и очистка осиротевших `blog_association`), `notes` (`Personal`/`Course`/`Site`, разделение `subject_user_id` и `author_id` + **строгая авторская изоляция `Personal`**), `rss` (валидация токена + отказ на legacy 1.9 числовых токенах + `enablerssfeeds` + права).
   - `dispatch.blood`: регистрация в `EventBus`, конвейер событий W11, обработчик смены группы/отчисления (`sync_room_membership` + отметка/переоценка очередей).
   - `tests/comms/comms_tests.blood`: покрытие всех правил, включая `calendar_cron_task` (`DAY_SECS`, `SyncPruneMode`), `blog_cron_task` (очистка осиротевших `blog_association`), `message_airnotifier\task\cleanup_task` (`MDL-87795`), `Site` notes, отказ legacy 1.9 RSS токенов, `Personal` note `author_id != subject_user_id`.
2. **Трек `W11-B` (`src/ui/comms_view.blood`, `tests/ui/comms_ui_tests.blood`):**
   - `CommsUiPerms` (0 `bool_param_flag`, 0 lint warnings) `1:1` с `orthogonal_flags` в `09-calendar-messages-comms.md`.
   - Стабильные ключи `wf_w11_root` + 14 `wf_w11_*`, 3 вкладки (`CalendarView`, `ChatView`, `ChannelPrefsView`), проверка всех ролей (`Admin`, владелец `Teacher`, не-владелец `Teacher`, `Student`, `Guest`), `DoubleActivateGuard` со сбросом `in_flight` при ошибках, изоляция `Personal` notes, скрытых курсов/событий и чувствительных SMS, `d2 == d1` на redraw, headless Level 1 тесты.
3. **Трек `W11-C` (`src/dst/comms_sim.blood`, `tests/dst/comms_sim_tests.blood`):**
   - Нативный Calendar/Messages/Comms/UI DST поверх **реальных** `lms.comms.*`, `lms.ui.comms.*`, `ui.Scene.open`, `lms.auth.*`, `lms.courses.*`, `lms.enrol.*`, `lms.core.EventBus`.
   - Канонический JSONL **`w11-jsonl-1`** (`std.json.Writer`, отсортированные ключи, без wall-clock и `0x`).
   - **7 обязательных `faults_hit` маркеров:**
     1. `group_change_during_delivery_retry` (смена группы курса между постановкой сообщения/комнаты в очередь и повтором доставки — исключённый не получает доставку; вновь добавленный синхронизируется в `CommUserSync` и получает последующие, но не ретроактивные старые сообщения)
     2. `duplicate_delivery_and_event_deduped`
     3. `blocked_or_muted_or_disallowed_skipped`
     4. `dst_repeat_calendar_boundary` (повторяющиеся события через границу DST `spring_forward`/`fall_back` + удаление родителя серии + `calendar_cron_task` `DAY_SECS`)
     5. `privacy_personal_note_or_draft_leak_blocked` (вкл. `author_id != subject_user_id` для `Personal` notes, `Draft` блоги, legacy RSS отказ и очистка осиротевших `blog_association`/`airnotifier` устройств)
     6. `sms_sensitive_and_gateway_fail_closed`
     7. `unauthorized_or_cross_user_ui_blocked`
   - **7 именованных шаговых инвариантов (`step.invariants`) и реальные teeth-порчи в `comms_sim_tests.blood`:**
     1. `recipients_match_verified_permissions` — каждый фактически доставленный получатель группового/личного сообщения и участник `CommUserSync` прошёл проверку `courses.is_group_member` (для group-scoped), `enrol.is_enrolled`, `!is_blocked` (с учётом course `site:messageanyuser`), `!ismuted` и `MessagePermitted`; tooth: реальная запись доставки удалённому из группы пользователю в `s.ui.store.deliveries`.
     2. `no_duplicate_delivery_or_event` — уникальность `delivery_id` в `s.ui.store.deliveries` и идемпотентный дедуп `event_id` на `CommsStore.dispatched_event_ids` / публичном `EventBus.dispatch` (так как поля `EventBus` — `priv`); tooth: реальная вставка дублирующего `DeliveryItem` с тем же `delivery_id` в `s.ui.store.deliveries` (и повторного `event_id` в `s.ui.store.deliveries`/`dispatched_events`).
     3. `preferences_and_channels_enforced` — `Disallowed` / `ismuted` / `emailstop` (кроме `Forced`) никогда не доставляются; disabled SMS gateway не используется; tooth: доставка при `ismuted == true` или disabled SMS gateway.
     4. `calendar_recurrence_and_visibility_valid` — повторяющиеся события сохраняют валидные даты (`1900..=2050`), корректный `repeat_id` после удаления родителя, скрытые/чужие события не утекают в видимый календарь студента; tooth: осиротевший `repeat_id` на удалённый id или раскрытие чужого `User` события в `last_calendar_summary`.
     5. `privacy_notes_blog_rss_enforced` — `Personal` notes видны строго `author_id` (не `subject_user_id`!), `Draft` блоги и невалидный/отключённый/legacy RSS не утекают, `is_sensitive` SMS с пустым `content`; tooth: вставка чужой `Personal` заметки (или утечка `subject_user_id`) в `last_social_summary` или непустого `content` для `is_sensitive` SMS.
     6. `comm_room_membership_synced` — при смене провайдера старый неактивен, исключённые из группы пользователи имеют `deleted == true` в `CommUserSync`, а осиротевшие `blog_association`/`airnotifier_devices` очищаются cron-задачами; tooth: активный `CommUserSync` (`deleted == false`) для пользователя, удалённого из группы.
     7. `role_and_ui_actions_enforced` — строгое соответствие `09-calendar-messages-comms.md`, `a11y`, `DoubleActivateGuard`; tooth: переключение `role = Guest` с не сброшенным `in_flight` или утечкой приватных буферов в `draw()`.
   - 100-seed sweep (`1..100` × 2 прогона) → 100 побайтно идентичных пар и ≥90 уникальных дайджестов; эталон `docs/evidence/w11-replay.tsv`.

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint` 0 warnings, `blood test --engine native` с `awk` `executed>0 && passed==executed && failed=0 && skipped=0 && refused=0`, `blood build -o build/dst`), сверка всех **12** эталонов DST W1–W11, проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Доменные и headless UI тесты (`tests/comms/comms_tests.blood`, `tests/ui/comms_ui_tests.blood`):** RED → GREEN для всех требований `W11-A` и `W11-B`.
3. **Нативный DST W11 (`tests/dst/comms_sim_tests.blood`):** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением JSONL и ≥90 уникальными дайджестами, все 7 `faults_hit`, 7 инвариантов (с реальной порчей состояния), реальный `RED → GREEN` и `blood test --replay <TOKEN>`.
4. **Независимый `DA_GATE` (`Gemini Helium (High)`, отдельная сессия):** проверка реализации, тестов, `git diff`, локальных ссылок, DST и `RED → GREEN`; все замечания (включая `LOW`, Rule 2) закрываются до чистого `PASS` либо фиксируются как обоснованный follow-up.

## План исправлений (`FIX_PLAN`, `revise_count: 2`)

Закрываем все `2 HIGH`, `5 MEDIUM` и `5 LOW` замечания независимого `DA_GATE` (`Gemini Helium (High)`):

1. **`#1 [HIGH]` (`W11-B`, `src/ui/comms_view.blood`):** показывать `sms_gateways` и глобальный аудит `sms_messages` в `ChannelPrefsView` (`draw()`) и `refresh_channels_summary()` **только** при `perms.can_manage_sms_gateway` (`role == Admin && CAP_SITE_MANAGE_ALL_MESSAGING`), полностью скрывая их от `Student` / `Teacher` / `Guest`.
2. **`#2 [HIGH]` (`W11-A`, `src/comms/calendar.blood`):** в `update_event` валидировать допустимость `patch.course_id`/`patch.group_id` для `existing.event_type` и проверять права актора в целевом `patch.course_id`/`patch.group_id` (не только на старом событии).
3. **`#3 [MEDIUM]` (`W11-A`, `src/comms/messaging.blood`):** в `verify_delivery_eligibility` для `ConversationType.Individual` перепроверять `can_contact_user` при отправке и повторе доставки (с различением `SkippedBlocked` vs `SkippedRevokedPermission`).
4. **`#4 [MEDIUM]` (`W11-A`, `src/comms/messaging.blood`):** в `send_notification` проверять идемпотентность по `delivery_id` **до** вставки `NotificationRecord` и записи события `notification_sent` (возвращать существующую запись через `delivery_notification_ids` при повторе).
5. **`#5 [MEDIUM]` (`W11-A`, `src/comms/social.blood`):** в `get_rss_feed` проверять `context_id > 0 && rbac.get_context(context_id).is_some()` (и права курса для non-system контекста); возвращать `CommsError.NotFound` при несуществующем контексте.
6. **`#6 [MEDIUM]` (`W11-B`, `src/ui/comms_view.blood`, `tests/ui/comms_ui_tests.blood`):** в `on(.RssFetch)` проверять `action_allowed(perms, s.view, s.role, KEY_RSS_FETCH)` как у всех остальных 13 экшенов (`action_forbidden` при `!is_rss_enabled`); тест `legacy_rss_token_rejected` проверять напрямую через `lms.comms.get_rss_feed`.
7. **`#7 [MEDIUM]` (`W11-C`, `src/dst/comms_sim.blood`):** убрать потерю проверки `sms_sens`/`msg_sms` в инварианте #3 из-за сдвига `s.vtime += 1i64` до `finish_step` — разделить Step 6 на два шага (`sms_sensitive_tiebreak` до отключения шлюза и `sms_gateway_toggle_fail_closed` после сдвига `vtime`) и/или проверять каждую созданную SMS-строку против шлюза на момент отправки.
8. **`#8 [LOW]` (`W11-A`, `src/comms/communication_sms.blood`):** считать лимит `SMS_MESSAGE_LENGTH_LIMIT = 480` по UTF-8 символам (`(b & 0xC0u8) != 0x80u8`), а не по байтам (+ тест с кириллицей).
9. **`#9 [LOW]` (`W11-A`, `src/comms/{types,communication_sms}.blood`, `W11-C`, `src/dst/comms_sim.blood`):** добавить явное поле `is_site_admin: bool` в `CommsUserProfile` (`set_site_admin`) для Matrix power level `90` вместо эвристики по `CAP_CALENDAR_MANAGE`.
10. **`#10 [LOW]` (`W11-A`, `src/comms/calendar.blood`):** в `run_calendar_cron_task` проверять точное время `00:00:00` (`sec == 0u8`) для all-day quirk `DAY_SECS -> 0`.
11. **`#11 [LOW]` (`W11-A`, `src/comms/messaging.blood`):** в `send_message_to_conversation` при идемпотентном повторе возвращать `ChatMessage` именно этого `delivery_id_prefix` (`prefix_message_ids`), а не последнее сообщение беседы.
12. **`#12 [LOW]` (`W11-B`, `tests/ui/comms_ui_tests.blood`):** убрать устаревший комментарий про баг duplicate UUID в `calendar.blood` и добавить явную проверку same-batch duplicate UUID в `SUBSCRIPTION_POLL`.
