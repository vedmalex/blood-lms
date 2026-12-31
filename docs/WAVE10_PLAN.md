---
workflow: wave-coding
version: "1.0.0"
state: ARCHIVED
gate_verdict: { authority: critic, verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, at: "2026-12-31T10:37:04+03:00" }
revise_count: 2
updated_at: "2026-12-31T10:38:00+03:00"
---

# W10. Условия доступа (`availability` / `availability_*`), завершение (`completion`), компетенции (`competency`), планы обучения (learning plans), значки (`badges`) и Availability/Completion/Badges/UI DST

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium (High)`, `DST: PASS`, `revise_count: 2`, 0 `CRITICAL`/`HIGH`/`MEDIUM`, 1 non-blocking oracle-only `LOW` зафиксирован в `DEVLOG.md` как follow-up). Базовая ревизия: `8992265` (пре-трековый коммит поверх `134c29a`; `230/230` тестов GREEN, 11 эталонов DST W1–W10 в `scripts/check`).
- **Scope** — волна W10 (in-memory/contract слой `src/progress/` + декларативный UI-воркфлоу + нативный `pkg/ui` + Availability/Completion/Badges/UI DST `w10-jsonl-1`) на **Blood `0.0.28`** по [CORE_PLAN.md](CORE_PLAN.md), [SPEC.md](SPEC.md), [DST_PROTOCOL.md](DST_PROTOCOL.md), [blood-ui](../skills/blood-ui/SKILL.md), [blood-ui-testing](../skills/blood-ui-testing/SKILL.md) и [ui-workflow-qa](../skills/ui-workflow-qa/SKILL.md).
- **Связанные эталонные исходники Moodle:**
  - Целевой эталон матрицы: `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`).
  - Локальное read-only дерево сверки контрактов: `/Users/vedmalex/work/Moodle/moodle` (`tag: v5.3.0`, `2026100500.00`, `42622298f`). **Примечание `unable_to_verify`:** точный upstream-патч `MDL-87084` (`5.3.1`/`5.3.2+`) отсутствует в локальном `v5.3.0` (`completionlib.php:641-647`), поэтому контракт `MDL-87084` ниже зафиксирован по описанию Moodle Tracker / `docs/migration/release-notes.tsv` и подлежит повторной сверке на живом `5.3.2+` в W18.
  - Файлы эталона: `public/availability/classes/{tree,condition,info}.php`, `public/availability/condition/{completion,date,grade,group,grouping,profile}/classes/condition.php`, `public/lib/completionlib.php`, `public/completion/{completion_completion.php,UPGRADING.md,criteria/*}`, `public/competency/classes/{api,plan,user_competency,course_competency,course_module_competency,evidence,course_competency_settings}.php`, `public/lib/badgeslib.php`, `public/badges/classes/{badge,award_manager}.php`, `public/badges/criteria/*`, `public/badges/classes/event/observer.php`, `public/badges/UPGRADING.md`, `public/lib/db/events.php`, `public/lib/classes/task/{completion_regular_task,completion_daily_task,badges_cron_task,badges_message_task}.php`.
- **Model matrix** — по [AGENTS.md](../AGENTS.md): координатор/планирование — текущая сессия; **вся делегированная работа (`PLAN_GATE`, реализация `W10-A → W10-B → W10-C`, `DA_GATE`) — `Gemini Helium (High)`**.
- **Risks:** `R8`, `R10`, `R11`, `R13`, `R14`, `R16` остаются открыты (SQL DDL и live-таблицы W10 остаются в W17–W18); `R12` расширяется на headless W10 (`w10-replay.tsv`); `R2`, `R7`, `R9`, `R15` не затрагиваются.

## Контракт доступа к данным и плагинам (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`; read-only сверка по локальному `v5.3.0` + `release-notes.tsv` для `MDL-87084`).
- **СУБД:** W10 реализует детерминированный in-memory/contract слой (`src/progress/`, `namespace lms.progress`) без изменения схемы БД Moodle. Все 37 логических таблиц ядра W10 соответствуют XMLDB:
  - `badges` (14): `badge`, `badge_alignment`, `badge_backpack`, `badge_backpack_oauth2`, `badge_criteria`, `badge_criteria_met`, `badge_criteria_param`, `badge_endorsement`, `badge_external`, `badge_external_backpack`, `badge_external_identifier`, `badge_issued`, `badge_manual_award`, `badge_related`;
  - `competency` (17): `competency`, `competency_coursecomp`, `competency_coursecompsetting`, `competency_evidence`, `competency_framework`, `competency_modulecomp`, `competency_plan`, `competency_plancomp`, `competency_relatedcomp`, `competency_template`, `competency_templatecohort`, `competency_templatecomp`, `competency_usercomp`, `competency_usercompcourse`, `competency_usercompplan`, `competency_userevidence`, `competency_userevidencecomp`;
  - `completion` (6): `course_completion_aggr_methd`, `course_completion_crit_compl`, `course_completion_criteria`, `course_completion_defaults`, `course_completions`, `course_modules_completion`.
- **Состав и версии компонентов (4 подсистемы + 1 plugintype + 6 плагинов W10, `2026100500`):**
  - подсистемы: `availability`, `completion`, `competency`, `badges`;
  - `plugintype`: `availability` → 6 плагинов: `availability_completion`, `availability_date`, `availability_grade`, `availability_group`, `availability_grouping`, `availability_profile` (**0 плагинов с 0 upstream-тестами** в `docs/moodle-tests.tsv`, всего 120 upstream test-файлов W10).
- **Учёт 8 записей `docs/migration/release-notes.tsv` для W10:**
  - `MDL-87425` (5.2, Removed): не воспроизводим удалённые `availability/renderer.php`, `availability_more.js`, 4 метода `core_badges_renderer`, `edit_default_completion()`.
  - `MDL-86332` (5.2, Changed): `clear_criteria(course_id, removetypecriteria: bool = true)` — при `true` каскадно удаляет `Course`-критерии в других курсах, ссылающиеся на `course_id`.
  - `MDL-83902` (5.2, Added): ручная выдача и отзыв через `process_manual_award` / `process_manual_revoke` (с `issuer_role`).
  - `MDL-85621` / `MDL-84323` (5.2, Changed/Deprecated): `core_badges_assertion` / `endorsement.php` не переносим в публичные API; модель готова к `achievement_credential` (внешние OpenBadges/backpack вызовы остаются вне объёма W10).
  - `MDL-87859` (5.3, Changed): `render_badge_award_message` (соответствие `badge_message_from_template()`, `badges/UPGRADING.md:7`) подставляет `firstname`/`lastname` получателя (с экранированием через `lms.content.sanitize_markup`, без утечки чужих данных).
  - `MDL-87084` (5.3.1/5.3.2+, Fixed — *Activity completion override ignores passing grade*): при `override_activity_completion` для активности с `completion_passgrade == true && gradepass.micros5 >= 1i64` запрещаем запись неоднозначного голого `Complete (1)` (`ProgressError.PassGradeStateRequired`); требуется явно задать `CompletePass (2)`, `CompleteFail (3)` или `Incomplete (0)` (`CompleteFailHidden (4)` вручную задавать запрещено → `InvalidInput`). (В W18 перепроверить точное соответствие upstream-патчу `5.3.2+`.)
- **Capabilities (`register_progress_capabilities(mut rbac: lms.auth.RbacStore)`):**
  - **49 core capabilities W10** из `moodle-inventory.tsv`:
    - `moodle/badges:*` (13): `awardbadge`, `configurecriteria`, `configuredetails`, `configuremessages`, `createbadge`, `deletebadge`, `earnbadge`, `manageglobalsettings`, `manageownbadges`, `revokebadge`, `viewawarded`, `viewbadges`, `viewotherbadges`;
    - `moodle/competency:*` (32): `competencygrade`, `competencymanage`, `competencyview`, `coursecompetencyconfigure`, `coursecompetencygradable`, `coursecompetencymanage`, `coursecompetencyview`, `evidencedelete`, `plancomment`, `plancommentown`, `planmanage`, `planmanagedraft`, `planmanageown`, `planmanageowndraft`, `planrequestreview`, `planrequestreviewown`, `planreview`, `planview`, `planviewdraft`, `planviewown`, `planviewowndraft`, `templatemanage`, `templateview`, `usercompetencycomment`, `usercompetencycommentown`, `usercompetencyrequestreview`, `usercompetencyrequestreviewown`, `usercompetencyreview`, `usercompetencyview`, `userevidencemanage`, `userevidencemanageown`, `userevidenceview`;
    - `moodle/course:*` (4): `ignoreavailabilityrestrictions`, `isincompletionreports`, `overridecompletion`, `togglecompletion`.
  - **1 кросс-волновая core capability** для `availability_group` / `availability_grouping`: `moodle/site:accessallgroups`.
- **Ключевые `event-class` W10 (`EventKey { kind: "event-class", name, source }`):**
  - В `moodle-inventory.tsv` проиндексированы 60 строк (`badge_*` 14, `competency_*` 42, `completion_defaults_updated`, `course_completion_updated`, `course_module_completion_updated` — 59 классов событий + `public/badges/classes/event/observer.php`) плюс `course_completed` (`public/lib/classes/event/course_completed.php`) и внешние триггеры `user_updated` / `cohort_member_added` (`public/lib/classes/event/*.php`).
  - Конвейер вторичных действий (`public/lib/db/events.php`) использует `\core_badges\event\observer` (актуальное имя класса в Moodle 5.3) и `core_competency\api::observe_*`.
- **Каноническая схема `event_id` (дедупликация vs повторная оценка на границе даты):**
  - Формат: `<event_name>:<scope_id>:<entity_id>:<user_id>:<eval_seq>`.
  - Повторная доставка **того же самого** события (ретрай, дубликат в сети) переиспользует **тот же `event_id`** и идемпотентно отсеивается `EventBus.seen_event_ids`.
  - Новое логическое событие (переход виртуальных часов `vtime` через границу даты `t - 1 → t`, новое изменение состояния, повторная выдача после отзыва) получает **новый** монотонный `eval_seq` (счётчик `next_eval_seq` в `ProgressStore`).
- **4 плановые задачи (`public/lib/db/tasks.php`):** `completion_daily_task`, `completion_regular_task`, `badges_cron_task`, `badges_message_task`.
- **Пре-трековые минимальные read-only правки координатора (0 изменений существующего поведения W1–W9):**
  - `src/courses/groups_cohorts.blood`: добавить `list_group_members(group_id)`, `is_group_member(group_id, user_id)`, `list_user_group_ids_in_course(course_id, user_id)`, `is_user_in_grouping(grouping_id, user_id)`, `is_cohort_member(cohort_id, user_id)` (pure read, детерминированная сортировка).
  - `src/auth/rbac.blood`: добавить `list_users_with_role_in_context(role_id, context_id) -> Vec<i64>` (отсортированный `Vec<i64>`).
  - `src/auth/users.blood` **не изменяется** (0 риска для W4–W9 replay digests); `firstname`, `lastname`, `email` читаются напрямую из `lms.auth.UserStore`, а 8 остальных стандартных полей профиля (`city`, `country`, `idnumber`, `institution`, `department`, `phone1`, `phone2`, `address`) и кастомные `user_info_field`/`user_info_data` хранятся в `ProgressStore`.

## Точные контракты и граничные правила

### 1. Условия доступа (`availability` + 6 плагинов `availability_*`)

- **Операторы дерева (`AvailOp`):** `And` (`&`), `Or` (`|`), `NotAnd` (`!&`), `NotOr` (`!|`).
  - `And` / `NotOr` используют `showc: Vec<bool>` (длина должна совпадать с `children.len()`, иначе `InvalidAvailabilityTree`); `Or` / `NotAnd` используют `show_all: bool`. Поддеревья не имеют собственного `show` (`show = true`).
  - `get_logic_flags(not)`: `negative = op in {NotAnd, NotOr}`; `inner_not = negative ? !not : not`; `and_op = op in {And, NotAnd}`; если `inner_not`, инвертировать `and_op` (закон Де Моргана).
  - **Partial vs full evaluation:** для `and_op == true` вычисляем **все** дочерние узлы (без short-circuit), собираем все `failed_children`, ставим `totally_hide = true`, если у любого failed child `showc[i] == false`; для `and_op == false` останавливаемся на первом прошедшем узле (`allowed = true`).
  - **Отсутствующий/отключённый плагин (`UnknownCondition`):** при `lax == true` (по умолчанию) молча пропускается без инверсии `not`; при `lax == false` возвращает `ProgressError.InvalidAvailabilityTree`.
  - **Общий отказ:** если `allowed == false` и `totally_hide == true` (или корневой `show_all == false` для `Or`/`NotAnd`), возвращается `AvailableResult { available: false, totally_hidden: true, bypassed: false, failed_reasons: [] }` — **студенту не раскрывается ни сам факт, ни текст условия**. Для пользователя с `moodle/course:ignoreavailabilityrestrictions` доступ разрешён (`bypassed: true`), и `explain_full` показывает все условия с пометкой скрытых.
  - **Пустое дерево (`children.is_empty()`):** всегда `available = true`. Максимальная глубина вложенности — `16` (иначе `InvalidAvailabilityTree`).
  - **Циклы `availability_completion`:** запрещены самоссылка и циклы `A -> B -> A` при прикреплении дерева к модулю (`ProgressError.CycleDetected`), причём `OPTION_PREVIOUS = -1` **сначала** разрешается в конкретный `prev_cm_id` (см. ниже).
- **6 condition plugins (точные граничные операторы Moodle 5.3):**
  1. **`availability_completion`:** `cm_id` (либо `OPTION_PREVIOUS = -1` — ближайший предыдущий модуль в курсе по `sortorder`, **пропуская модули с `deleting == true` или `tracking == CompletionTracking.None`**, `condition.php:270-310`), `expected` ∈ `{Incomplete=0, Complete=1, CompletePass=2, CompleteFail=3}` (**`CompleteFailHidden=4` отклоняется как `InvalidAvailabilityTree`!**). Отсутствующий/удаляемый `cm_id` (или отсутствие предыдущего для `OPTION_PREVIOUS`) → **всегда `false` независимо от `not`**. Хранимое состояние `course_modules_completion.completionstate` всегда нормализовано в `{0, 1, 2, 3}` (см. раздел 2 — нет oracle leak!). Сопоставление: `expected == Complete(1)` матчит `{1, 2}`; `expected == Incomplete(0)` матчит `{0, 3}`; `{2, 3}` требуют точного совпадения; затем `if (not) allow = !allow`. (Защитно: если в повреждённом хранилище встретилось сырое значение `4`, оно нормализуется перед сравнением по `cm.completion_passgrade` и **никогда** не даёт отдельного третьего ответа `false/false`!)
  2. **`availability_date`:** `DateDirection.From` (`>=`) → `now >= timestamp` (включительно); `DateDirection.Until` (`<`) → `now < timestamp` (строго исключительно). Затем `if (not) allow = !allow`.
  3. **`availability_grade`:** ссылка на `grade_item.id`, `min: Option<ScaledNum>`, `max: Option<ScaledNum>` (`0..=100`, 5 знаков). **Точное 128-битное перекрёстное сравнение без округления** (через `std.u64.Wide`, `num = (final - rawmin) * 100 * GRADE_SCALE`, `den = rawmax - rawmin`): при `final < rawmin` (отрицательный процент) явно обрабатываем знак до `std.u64.Wide` (для неотрицательных `min`/`max` проверка `min` даёт `false`, `max` — `true`), а для `final >= rawmin` сравниваем беззнаково `num >= min * den` (включительно) и `num < max * den` (строго исключительно) — исключает преждевременный доступ от округления `69.999996% → 70.00000%`! Если `finalgrade == None` или `rawgrademax <= rawgrademin` → `false`; затем `if (not) allow = !allow`. **Обратите внимание:** конструктор не отклоняет `min > max` (по Moodle — такое условие естественно вернёт `false` для любого балла). **Защита от утечки:** при `is_hidden_at(item.hidden, now)` или `is_hidden_at(grade.hidden, now)` объяснение для студента не раскрывает оценку/процент.
  4. **`availability_group`:** `group_id: Option<i64>` (`None` / `0` = любая группа курса). Если у пользователя есть `moodle/site:accessallgroups` в контексте курса → **всегда `true`, даже когда `not == true`** (обходит инверсию!). Иначе проверка через `CourseStore.is_group_member` / `list_user_group_ids_in_course`, затем `if (not) allow = !allow`.
  5. **`availability_grouping`:** `grouping_id: i64` либо `activity_grouping: bool` (использует `cm.grouping_id`). Тот же `moodle/site:accessallgroups` байпас оборачивает `not`. Иначе `CourseStore.is_user_in_grouping`, затем `if (not) allow = !allow`.
  6. **`availability_profile`:** `op` ∈ `{Contains, DoesNotContain, IsEqualTo, StartsWith, EndsWith, IsEmpty, IsNotEmpty}`:
     - `IsEmpty`/`IsNotEmpty`: `value` обязан быть `.None` (иначе `InvalidAvailabilityTree`);
     - `Contains`/`IsEqualTo`/`StartsWith`/`EndsWith`: `value` обязан быть `.Some(non_empty)`;
     - `DoesNotContain`: `value` допускает любой `.Some(str)` — при `v == ""` или `v == "0"` (точное соответствие PHP `empty($v)` в `condition.php:290`) возвращает `true` без поиска подстроки.
     - Ровно одно из `Standard(StdProfileField)` (11 полей: `firstname`, `lastname`, `email` из `UserStore`; `city`, `country`, `idnumber`, `institution`, `department`, `phone1`, `phone2`, `address` из `UserProfileExt`) или `Custom(shortname)` (с fallback на `defaultdata`).
     - Сравнение case-sensitive. PHP `empty` для значения поля: `""` и `"0"` считаются пустыми (`IsEmpty == true`, `IsNotEmpty == false`).
     - **Осознанное fail-closed усиление:** `Guest`, несуществующий или не-`Active` пользователь → **жёсткий `false` ПОСЛЕ `not`** (т.е. отрицание профильного условия никогда не даёт доступ гостю или заблокированному аккаунту, в отличие от Moodle `condition.php:176-182`; явно проверяется unit-тестом!).

### 2. Завершение (`completion`)

- **Режимы отслеживания:** `None = 0`, `Manual = 1`, `Automatic = 2`.
- **Состояния (`CompletionState`):** `Incomplete = 0`, `Complete = 1`, `CompletePass = 2`, `CompleteFail = 3`, `CompleteFailHidden = 4` (внутренний результат `internal_get_grade_state` — **никогда не записывается в `course_modules_completion`!**).
- **Разделение `internal_get_grade_state` и сохраняемого `completionstate` (устраняет oracle leak, паритет Moodle `completionlib.php:728-737,1167-1174,1599-1612`):**
  - `internal_get_grade_state(item, grade, return_pass_fail, now)`:
    - Если `gradepass.micros5 >= 1i64` (эквивалент `> 0.000009` в 5-значной точке) **и** `(return_pass_fail || !is_hidden_at(item.hidden, now))`: `score = finalgrade ?? rawgrade`; при `score >= gradepass` → `CompletePass(2)`; иначе при `is_hidden_at(item.hidden, now)` → `CompleteFailHidden(4)`; иначе → `CompleteFail(3)`.
    - Иначе (без проверки `passgrade`): наличие оценки → `Complete(1)`, отсутствие → `Incomplete(0)`.
    - **Важно:** при `completion_passgrade == false`, но `gradepass.micros5 >= 1i64 && !is_hidden_at(item.hidden, now)`, также возвращаются `CompletePass(2)` / `CompleteFail(3)`!
  - `normalize_core_completion_state(raw, require_pass_grade)`:
    - `CompleteFailHidden(4)` маппится как в `get_core_completion_state()`: `completiongrade = Complete(1)`, `passgrade = Incomplete(0)` — следовательно, при `require_pass_grade == true` сохраняется **`Incomplete(0)`**, а при `require_pass_grade == false` — **`Complete(1)`**!
    - Таким образом, в `course_modules_completion.completionstate` **хранятся исключительно `{0, 1, 2, 3}`**, и пара условий `availability_completion` (`Complete` vs `Incomplete`) не образует oracle leak скрытого провала!
- **Агрегация критериев курса:** `All = 1`, `Any = 2`; 8 типов критериев (`Self=1`, `Date=2`, `Unenrol=3`, `Activity=4`, `Duration=5`, `Grade=6`, `Role=7`, `Course=8`).
- **Гарды мутаций:** `SITEID=1` → `SiteCourseForbidden`; `course.deletioninprogress` → `CourseDeletionInProgress`; `!course.enablecompletion` → `CompletionDisabled`; удаляемый или недоступный для студента модуль → отказ `AccessDenied` / `AvailabilityBlocked` (для `update_manual_completion` и `mark_viewed` обязательна проверка `is_available`). Для `update_manual_completion` при `actor_id != subject_user_id` → отказ `AccessDenied` (чужое завершение меняется **только** через `override_activity_completion`!).
- **Override hold и `MDL-87084`:**
  - В `Automatic` при `overrideby.is_some() && current.state == Complete && !is_override`, автоматический пересчёт удерживает override (а override на `Incomplete` может быть заново перезаписан автоматическим триггером).
  - При `override_activity_completion` (`moodle/course:overridecompletion`) для модуля с `completion_passgrade == true && gradepass.micros5 >= 1i64` запрещаем запись неоднозначного голого `Complete (1)` (`ProgressError.PassGradeStateRequired`, `MDL-87084`): нужно явно задать `CompletePass (2)`, `CompleteFail (3)` или `Incomplete (0)` (`CompleteFailHidden (4)` вручную задавать запрещено → `InvalidInput`).
- **Агрегация и задачи:**
  - `mark_course_in_progress`: ставит `timestarted` только если `timestarted == 0`, всегда обновляет `reaggregate = now`.
  - `mark_course_self_completed`: устанавливает `completedself = true` и вызывает агрегацию/завершение (при наличии критерия `Self`).
  - `mark_complete`: **не** перезаписывает существующий `timecompleted > 0`; публикует `course_completed` с новым `eval_seq`.
  - `aggregate_course_completion`: агрегирует отдельно каждый присутствующий тип по методу типа (`All`/`Any`), затем сворачивает в `overall` по `overall_method` (`All`/`Any`), сбрасывает `reaggregate = 0`.
  - `clear_criteria(course_id, removetypecriteria: bool = true)` (`MDL-86332`): очищает критерии курса и при `true` удаляет `Course`-критерии в других курсах, ссылающиеся на `course_id`.
  - `run_completion_daily_task(now)`: создаёт отсутствующие `course_completions` для активных записей (`course.enablecompletion == true`, `ue.timestart < now && (ue.timeend > now || ue.timeend == 0)` — строгие неравенства!).
  - `run_completion_regular_task(now)`: оценивает критерии: `Date` (`now >= criterion_date`), `Duration` (`now >= timeenrolled + duration`), **`Unenrol` (только если у пользователя уже есть `course_completions` или историческая enrol-строка `is_enrolled(only_active: false)`, и сейчас `!is_enrolled(only_active: true)` — никогда не срабатывает для никогда не записанного пользователя!)**, `Role` (`has_role_assignment`), `Course` (`completed` в целевом курсе), затем запускает `aggregate_course_completion`.

### 3. Компетенции (`competency`) и планы обучения (learning plans)

- **Статусы плана (`PlanStatus`):** `Draft = 0`, `Active = 1`, `Complete = 2`, `WaitingForReview = 3`, `InReview = 4`; `DUEDATE_THRESHOLD = 600i64`.
- **Полная SM переходов плана (строгая проверка прав, состояний и `!is_based_on_template()` — `api.php:2911,2948,2983,3018,3053`):**
  - `plan_request_review`: `Draft → WaitingForReview` (запрещено при `template_id.is_some()` → `InvalidTransition`).
  - `plan_cancel_review_request`: `WaitingForReview → Draft`.
  - `plan_start_review`: `WaitingForReview → InReview` (запрещено при `template_id.is_some()`; записывает `reviewer_id = actor_id`).
  - `plan_stop_review`: `InReview → Draft` (запрещено при `template_id.is_some()`; сбрасывает `reviewer_id = None`).
  - `approve_plan`: `{Draft, WaitingForReview, InReview} → Active` (запрещено при `template_id.is_some()`; сбрасывает `reviewer_id = None`).
  - `unapprove_plan`: `Active → Draft` (запрещено при `template_id.is_some()`).
  - `complete_plan`: любое состояние != `Complete` → архивирует `user_competency` снимки в `competency_usercompplan` → `Complete`.
  - `reopen_plan`: любое состояние → `Active`; если было `Complete`, удаляет архивные снимки `competency_usercompplan`; если `duedate > 0 && duedate <= now + 600`, сбрасывает `duedate = 0`.
  - `unlink_plan_from_template`: очищает `template_id = None`, сохраняет `orig_template_id`.
- **`UserCompetencyStatus`:** `Idle = 0`, `WaitingForReview = 1`, `InReview = 2`.
- **`RuleOutcome`:** `r#None = 0`, `Evidence = 1`, `Recommend = 2`, `Complete = 3` (+ `override_grade: bool` на `competency_modulecomp`).
- **`EvidenceAction`:** `Log = 0`, `Complete = 2`, `Override = 3` (**значение `1` не существует в Moodle 5.3!** Точный контракт input vs persisted по `evidence.php:254-260`, `api.php:4333-4410`):
  - `Log (0)`: вход `grade` обязан быть `.None`, в БД сохраняется `grade = None`, `proficiency = None`.
  - `Complete (2)`: вход `grade` обязан быть `.None` (иначе `InvalidInput`); из компетенции берутся непустые дефолтные `(grade, proficiency)` и сохраняются в строку свидетельства. В контексте курса/модуля пишет `competency_usercompcourse` (если нет оценки или `override_grade == true`); пробрасывает в `competency_usercomp` (пользовательский план) **только если `coursecompsetting.pushratingstouserplans == true`** и (`uc.grade.is_none() || override_grade`).
  - `Override (3)`: вход `Some(g)` → сохраняет `grade = Some(g)` и вычисленный `proficiency` по шкале компетенции; вход `.None` → сбрасывает `grade = None` и `proficiency = None` (снятие оценки/отзыв подтверждения).
- **Циклы и иерархия:** запрет циклов `parent_id` в `competency` (`CycleDetected`).
- **Свидетельства пользователя (`UserEvidence`):** `create_user_evidence` → `link_user_evidence_competency` → `request_review_of_user_evidence_linked_competencies` (переводит все связанные `Idle` в `WaitingForReview`).
- **Синхронизация `template → cohort`:** отвергает скрытый шаблон (`!template.visible`), создаёт `Active` планы с `template_id` для отсутствующих участников когорты (`CourseStore.list_cohort_members`), повтор идемпотентен (учитывая `recreate_unlinked`).
- **Наблюдатели событий:** `observe_course_module_completion_updated` и `observe_course_completed` запускают `ruleoutcome` **только** для успешного завершения `{Complete, CompletePass}` (для `Incomplete`, `CompleteFail`, сырого `CompleteFailHidden` компетенция **не** засчитывается!).

### 4. Значки (`badges`) и наблюдатель `\core_badges\event\observer`

- **Типы:** `Site = 1`, `Course = 2`.
- **Статусы:** `Inactive = 0`, `Active = 1`, `InactiveLocked = 2`, `ActiveLocked = 3`, `Archived = 4`.
- **Агрегация критериев:** `All = 1`, `Any = 2`.
- **9 реализуемых типов критериев Moodle 5.3** (без несуществующего `Role`; историческая константа `Social = 3` не имеет реализации и отклоняется как `InvalidInput`): `Overall=0`, `Activity=1`, `Manual=2`, `Course=4`, `Courseset=5`, `Profile=6`, `Badge=7`, `Cohort=8`, `Competency=9`.
  - Допустимость по типу значка (`badge.php:189-215`): `Course` принимает `{Overall, Manual, Course, Badge, Activity, Competency}`; `Site` принимает `{Overall, Manual, Courseset, Badge, Profile, Cohort, Competency}`. Иная комбинация → `InvalidInput`.
  - Защита от циклов в критериях `Badge` (`A -> B -> A` и `A -> A`) → `CycleDetected`.
  - **`award_criteria_activity::review()` (`award_criteria_activity.php:211-217`):** если у модуля `completion_passgrade == true`, принимаются **только `{Complete(1), CompletePass(2)}`** (`CompleteFail(3)` отклоняется!); если `completion_passgrade == false`, принимаются `{Complete(1), CompletePass(2), CompleteFail(3)}`. `Incomplete(0)` и сырой `CompleteFailHidden(4)` отклоняются всегда!
- **Срок действия (`ExpiryInput { fixed_date: Option<i64>, relative_period: Option<i64> }` → `resolve_expiry()` → `ExpiryKind`):** `Never`, `Fixed(expiredate)`, `Relative(expireperiod)`; при обоих заданных полях `Fixed` имеет приоритет. Просрочка: `expires_at > 0 && now >= expires_at`.
- **Выдача (`issue_badge`):**
  - Разрешена только при `status ∈ {Active, ActiveLocked}`, активном пользователе с `moodle/badges:earnbadge`, непросроченном значке (`!is_expired(now)`), и выполненных критериях.
  - **Идемпотентность:** если `is_issued(badge_id, user_id)` уже `true` — no-op (не создаёт второй `badge_issued`, не отправляет повторное `badge_awarded` и второе сообщение!).
  - При первой выдаче: выделяется монотонный **`issued_id`**, `uniquehash` вычисляется детерминированно от `(issued_id, badge_id, user_id, issued_at)` (без `rand()`!), вставка в `badge_issued`, линковка `badge_criteria_met`, переход `Active → ActiveLocked`, публикация `badge_awarded` (с новым `eval_seq`), каскадная проверка зависимых `Badge`-критериев (с `visited` set от циклов), постановка уведомления в `badge_message_queue` (dedup по **`issued_id`**, что исключает коллизию при `issue → revoke → re-issue` на одном `vtime`!).
  - `render_badge_award_message` (контракт `badge_message_from_template()`, `MDL-87859`): подставляет `firstname`/`lastname` получателя (через `lms.content.sanitize_markup`), запрещая утечку чужого имени.
- **Два явных метода отзыва (разделение ручного и административного отзыва):**
  - `process_manual_revoke(badge_id, user_id, issuer_id, issuer_role, ...)` — точный паритет `award_manager::process_manual_revoke()` (`MDL-83902`, `award_manager.php:76-116`): требует `moodle/badges:revokebadge` и существующую запись `badge_manual_award` (иначе `NotFound`).
  - `revoke_issued_badge(badge_id, user_id, actor_id, ...)` — административный отзыв любой активной выдачи (в т.ч. автоматической) с `moodle/badges:revokebadge`.
  - Оба удаляют `badge_issued` (и связанную `badge_manual_award` при наличии), добавляют запись в `revocation_log`, **сохраняют статус `ActiveLocked`**, публикуют `badge_revoked` (с новым `eval_seq`). Автоматический повтор старого `event_id` отсеивается `EventBus`.
- **`\core_badges\event\observer`:**
  - `course_module_completion_updated`: обрабатывает **ТОЛЬКО `{Complete(1), CompletePass(2), CompleteFail(3)}`**, **игнорирует `CompleteFailHidden(4)` и `Incomplete(0)`!** Перепроверяет `availability` (включая `date` границу `now >= from && now < until`), `completion_passgrade` (для `award_criteria_activity`) и критерии на момент `now` — **никакой преждевременной выдачи при `now == t - 1`!**
  - `course_completed`, `badge_awarded`, `user_updated`, `cohort_member_added`, `competency_evidence_created`: аналогичная идемпотентная перепроверка.
- **Задачи значков:**
  - `badges_cron_task(now)`: оценивает `Active`/`ActiveLocked` значки (не `Inactive`/`Archived`); для **курсовых** значков дополнительно требует `course.visible == true && course.startdate < now && !course.deletioninprogress` (`badges_cron_task.php:57-61`); выдаёт только при непросроченном сроке и отмечает `is_issued_expired(now)`.
  - `badges_message_task`: упрощённый контракт W10 для очереди уведомлений о выдаче (в Moodle она обслуживает отложенные дайджесты `notification > BADGE_MESSAGE_ALWAYS`); отправляет ожидающие уведомления из `badge_message_queue` ровно один раз (dedup по `issued_id`).

## Архитектура треков (`src/progress/` — строго последовательно `W10-A → W10-B → W10-C`)

### Трек `W10-A` (`src/progress/**`, `tests/progress/**`, `namespace lms.progress`)

| Файл | Ответственность |
|---|---|
| `src/progress/types.blood` | `ProgressError` (вкл. `PassGradeStateRequired`, `AvailabilityBlocked`, `CompletionDisabled`, `InvalidAvailabilityTree`, `CycleDetected`, `InvalidTransition`, `SiteCourseForbidden`, `CourseDeletionInProgress`), константы 49+1 capabilities, `EventKey` и helper `make_event_id`, перечисления и структуры сущностей, `UserProfileExt`, `CustomProfileFieldDef`/`Data`, `ExpiryInput`, `ProgressStore`. |
| `src/progress/availability.blood` | `AvailOp`, `AvailNode`, `AvailCondition` (все 6 плагинов), `get_logic_flags`, `resolve_previous_cm` (пропуск `deleting`/`None`), `evaluate_availability` (partial vs full, `lax`/`strict`, `totally_hide`, `ignoreavailabilityrestrictions` bypass, 128-битное перекрёстное сравнение `availability_grade` без float/округления, `accessallgroups` bypass после `not`, fail-closed `Guest`/не-`Active` для `profile`, PHP `empty` для `""`/`"0"`), `explain_availability`, `check_availability_cycles`, `is_activity_accessible`. |
| `src/progress/completion.blood` | `CourseModuleDef`, `CourseModuleCompletion`, `CourseCompletionCriterion` (8 типов), `CourseCompletion`, `internal_get_grade_state` (с `completion_passgrade || !is_hidden_at(item.hidden, now)` и `CompleteFailHidden=4`), `normalize_core_completion_state` (в `{0, 1, 2, 3}` до сохранения), `mark_viewed`, `update_manual_completion` (только `actor_id == subject_user_id`), `update_activity_completion_from_grade`, `override_activity_completion` (override hold + `MDL-87084`), `mark_course_in_progress`, `mark_course_self_completed`, `aggregate_course_completion`, `clear_criteria` (`MDL-86332`), `run_completion_daily_task`, `run_completion_regular_task` (`Unenrol` только для ранее записанных!). |
| `src/progress/competency.blood` | Рамки, компетенции (без циклов, `relatedcomp`, `ScaleConfig`), привязка к курсам/модулям (`RuleOutcome`, `override_grade`, `pushratingstouserplans`), `EvidenceAction` (`0/2/3`, точный контракт input vs persisted), `UserEvidence` + запрос проверки, `CompetencyTemplate` + `templatecohort` sync, полная SM `CompetencyPlan` (`0..=4`, `DUEDATE_THRESHOLD=600`, `!is_based_on_template()` на всех 5 переходах, архивирование при `complete`, сброс `duedate` при `reopen`, `unlink_plan_from_template`), наблюдатели событий. |
| `src/progress/badges.blood` | Значки (`Site`/`Course`, статусы `0..=4`, `ExpiryInput → ExpiryKind`), 9 реализуемых типов критериев (`Social=3` → `InvalidInput`, циклы `Badge`), `award_criteria_activity::review()` с `completion_passgrade`, `issue_badge` (идемпотентный, монотонный `issued_id`, детерминированный `uniquehash`, `Active -> ActiveLocked`), `process_manual_award` / `process_manual_revoke` (`MDL-83902`) + `revoke_issued_badge`, `render_badge_award_message` (`MDL-87859`), `badges_cron_task` (`course.visible && startdate < now`), `badges_message_task` (dedup по `issued_id`), `\core_badges\event\observer`. |
| `src/progress/dispatch.blood` | Регистрация обработчиков в `lms.core.EventBus` и единый идемпотентный конвейер `dispatch_progress_event` (схема `event_id` с `eval_seq` → completion → competency observer → badges observer → каскад `badge_awarded` → `badges_message_task`). |
| `tests/progress/progress_tests.blood` | Полный набор unit- и контрактных тестов RED → GREEN по всем 6 плагинам `availability_*` (вкл. De Morgan, `totally_hide`, `lax`/`strict`, `>=`/`<`, `69.999996%` не проходит `min=70%`, `min > max` → `false`, `accessallgroups` при `not`, missing `cm` при `not`, `OPTION_PREVIOUS` пропуск `deleting`/`None`, `CompleteFailHidden=4` отклонён в `availability_completion` и нормализован до хранения, `empty("0")` и `DoesNotContain("0")`, `Guest` fail-closed при `not`, циклы), `completion` (oracle-free `normalize_core_completion_state`, `!item->hidden` ветка, override hold, `MDL-87084`, `MDL-86332`, `daily_task` `<`/`>`, `Unenrol` не срабатывает для незаписанных, 8 критериев, `All`/`Any`, запрет `manual_toggle` за другого пользователя), `competency`/plans (полная SM, 5 guard'ов `!is_based_on_template()`, `DUEDATE_THRESHOLD=600`, `evidence.action` `0/2/3` с `Override(None)`, `pushratingstouserplans`, template→cohort sync, наблюдатели), `badges` (`Active`/`ActiveLocked`/`Archived`, 9 критериев + отказ `Social=3`, `completion_passgrade` в `award_criteria_activity`, expiry precedence, same-`vtime` `issue -> revoke -> re-issue` без коллизии `issued_id`/`uniquehash`, `process_manual_revoke` vs `revoke_issued_badge`, `badges_cron_task` `visible`/`startdate`, `MDL-87859`, повтор события на границе даты `t-1` [blocked + retry dedup] / `t` [new `eval_seq` -> issued] / `t+1` [retry dedup + new `eval_seq` -> no-op]). |

### Трек `W10-B` (`src/ui/progress_view.blood`, `tests/ui/progress_ui_tests.blood`, `namespace lms.ui.progress`)

- Чистый нативный `pkg/ui` MVU-экран карты прогресса и объяснения ограничения доступа (`draw` + `on` под `ui.Scene.input_with`) со стабильным корневым контейнером `wf_w10_root` (`a11y_role: region`) и 11 ключами действий `wf_w10_*` строго `1:1` по [08-availability-completion-badges.md](domain/workflows/08-availability-completion-badges.md).
- Структура `ProgressUiPerms` (0 `bool_param_flag`, 0 lint warnings) включает все флаги воркфлоу (`can_ignore_restrictions`, `can_toggle_manual`, `can_override_completion`, `can_request_plan_review`, `can_manage_plan`, `plan_belongs_to_actor`, `is_self_subject`, `plan_is_template_based`, `is_totally_hidden`, `bypassed`, `can_award_badge`, `can_revoke_badge`).
- Обязательная изоляция видимости: студент видит **только** собственный прогресс, планы и значки; `subject_user_id` сбрасывается на `actor_id` при `set_actor` / `select_course` для всех ролей без `can_manage`; `is_totally_hidden && !can_ignore_restrictions` скрывает **только** activity-scoped элементы; при нормализованном скрытом провале не раскрывается текст провала/скрытой оценки.
- `DoubleActivateGuard` с безусловным сбросом `in_flight = false` (включая ветки ошибок).
- Headless Level 1 тесты (`ui.Scene.open`, `ui.FakeShell`, `ui.OutlineText`): полная матрица `UI_ACTIONS`, `DoubleActivateGuard` + сброс после ошибки, RTL (`ar`), `Reduced`/`Instant`, клавиатура `Tab`/`Shift+Tab`/фокус/`a11y`, `d2 == d1` на redraw, RED → GREEN.

### Трек `W10-C` (`src/dst/progress_sim.blood`, `tests/dst/progress_sim_tests.blood`)

- Нативный Availability/Completion/Badges/UI DST поверх **реальных** `lms.progress.*`, `lms.ui.progress.*`, `ui.Scene.open`, `lms.auth.{UserStore,RbacStore}`, `lms.courses.CourseStore`, `lms.enrol.EnrolStore`, `lms.grades.GradeStore`, `lms.core.EventBus`.
- Канонический JSONL **`w10-jsonl-1`** (`std.json.Writer`, отсортированные ключи, без wall-clock и адресов памяти).
- **7 обязательных `faults_hit` маркеров:**
  1. `completion_repeat_at_date_boundary` (`t - 1` [blocked + retry dedup], `t` [new `eval_seq` -> issued], `t + 1` [retry dedup + new `eval_seq` -> no-op])
  2. `premature_access_attempt_blocked`
  3. `hidden_condition_or_grade_leak_blocked`
  4. `duplicate_badge_or_competency_event_deduped`
  5. `completion_override_hold_and_passgrade`
  6. `badge_revoke_and_plan_reopen_lifecycle` (вкл. same-`vtime` `issue -> revoke -> re-issue`)
  7. `unauthorized_or_cross_user_access_blocked`
- **7 именованных шаговых инвариантов (`step.invariants`) и обязательные реальные teeth-порчи (`tests/dst/progress_sim_tests.blood`):**
  1. `no_premature_access_before_boundary` — независимая эталонная оценка nested AND/OR/NOT + `Date`/`Grade`/`Group`/`Grouping`/`Profile`/`Completion`; tooth: реальный сдвиг `cm.availability` / выдача доступа при `vtime == t - 1` в `s.ui.store`.
  2. `no_duplicate_badge_or_message` — уникальность `(badge_id, user_id)` и `issued_id` в очереди сообщений, запрет выдачи для `Inactive`/`Archived`; tooth: реальная вставка дубликата `BadgeIssued` (или лишнего сообщения) в `s.ui.store`.
  3. `completion_states_and_override_valid` — хранимые состояния строго `{0, 1, 2, 3}`, override hold, `MDL-87084`; tooth: реальная порча хранимого `completionstate = 4` (сырой `CompleteFailHidden`) в `s.ui.store.cm_completions`.
  4. `competency_plan_transitions_valid` — валидные переходы `plan.status`, `!is_based_on_template()` на 5 переходах, `evidence.action ∈ {0, 2, 3}`, `pushratingstouserplans`; tooth: реальная подмена `plan.status` на `WaitingForReview` для template-based плана в `s.ui.store.plans`.
  5. `revoke_and_expiry_enforced` — отозванные значки отсутствуют среди активных выдач, `ActiveLocked` сохранён, истёкшие не перевыдаются; tooth: реальный сброс статуса отозванного значка с `ActiveLocked` на `Active` (либо сохранение отозванной строки в `issued`) в `s.ui.store`.
  6. `no_hidden_condition_leak` — `totally_hide` скрывает детали для студента, скрытый провал/оценка не утекают, `MDL-87859` не содержит чужое имя; tooth: реальная подстановка чужого имени в `badge_message_queue` (или раскрытого текста скрытого условия в rendered `draw()` / explain буфере).
  7. `role_and_ui_actions_enforced` — строгое соответствие `08-availability-completion-badges.md`, `a11y`, `DoubleActivateGuard`; tooth: реальное переключение `s.ui.role = Guest` при непустом `subject_user_id` / открытом `in_flight` либо подмена прав `ProgressUiPerms` при проверке `draw()` в реальной `ui.Scene`.
- 100-seed sweep (`1..100` × 2 прогона) → 100 побайтно идентичных пар и ≥90 уникальных дайджестов; эталон `docs/evidence/w10-replay.tsv`.

## Out of scope (явный перенос; `docs/migration/coverage.tsv` остаётся `blocked`)

- **93 external services W10** (`core_badges_*` 5, `core_competency_*` 83, `core_completion_*` 5) — **W12**.
- **Блоки и отчёты W15:** `block_badges`, `block_completionstatus`, `block_selfcompletion`, `report_competency`, `report_completion`.
- **Админ-инструменты W17:** `tool_availabilityconditions`, `tool_lp`, `tool_lpimportcsv`, `tool_lpmigrate`.
- **Внешние OpenBadges backpacks / OAuth2 (`badge_backpack*`, `badge_external*`, `achievement_credential` JSON-LD криптоподпись)**, **SQL DDL и живые таблицы 37 таблиц ядра W10**, **120 upstream PHPUnit/Behat файлов**, интеграция с реальными учебными модулями (`assign`/`quiz`/`forum`), повторная сверка точного патча `MDL-87084` на живом `5.3.2+` — **W14 / W17–W18**.
- Реальные устройства UI (Desktop/Web/iOS/Android) — за пределами headless `pkg/ui`.

## Порядок треков (строго последовательно `W10-A → W10-B → W10-C`)

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `src/courses/groups_cohorts.blood`, `src/auth/rbac.blood` (pre-track minimal read helpers), `main.blood`, `scripts/check`, `docs/WAVE10_PLAN.md`, `docs/CORE_PLAN.md`, `docs/MIGRATION.md`, `docs/domain/workflows/08-availability-completion-badges.md`, `docs/evidence/w10-replay.tsv`, `DEVLOG.md`, `RISK_REGISTER.md` | Пре-трековые read-helpers, декларативный workflow `08-availability-completion-badges.md`, интеграция `DST_MODE=w10` / `w10-sweep` в `main.blood`, сверка `docs/evidence/w10-replay.tsv` в `scripts/check`, полная регрессия W1–W10 (11 эталонов), архивация, коммиты. |
| W10-A | `src/progress/**`, `tests/progress/**` | Реализовать `lms.progress` (все 6 файлов исходников + `tests/progress/progress_tests.blood`, RED → GREEN, `blood test --replay bt1_...`). Не трогать остальные `src/*`. |
| W10-B | `src/ui/progress_view.blood`, `tests/ui/progress_ui_tests.blood` | После W10-A реализовать нативный `pkg/ui` MVU-экран `lms.ui.progress` (`wf_w10_root` + 11 `wf_w10_*`, `ProgressUiPerms`) + headless Level 1 тесты (RED → GREEN). Не трогать остальные `src/ui/*`. |
| W10-C | `src/dst/progress_sim.blood`, `tests/dst/progress_sim_tests.blood` | После W10-B реализовать нативный DST W10 (`w10-jsonl-1`, 7 fault-маркеров, 7 инвариантов с реальной порчей состояния, 100-seed sweep) + RED → GREEN с `blood test --replay bt1_...`. Не трогать остальные `src/dst/*`. |

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint` 0 warnings, `blood test --engine native` с `awk` `executed>0 && passed==executed && failed=0 && skipped=0 && refused=0`, `blood build -o build/dst`), сверка всех **11** эталонов DST W1–W10, проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Доменные и headless UI тесты (`tests/progress/**`, `tests/ui/progress_ui_tests.blood`):** RED → GREEN для всех требований W10-A и W10-B.
3. **Нативный DST W10 (`tests/dst/progress_sim_tests.blood`):** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением JSONL и ≥90 уникальными дайджестами, все 7 `faults_hit`, 7 инвариантов, реальный `RED → GREEN` и `blood test --replay <TOKEN>`.
4. **Независимый `DA_GATE` (`Gemini Helium (High)`, отдельная сессия):** проверка реализации, тестов, `git diff`, локальных ссылок, DST и `RED → GREEN`; все замечания (включая `LOW`, Rule 2) закрываются до чистого `PASS` либо фиксируются как обоснованный follow-up.

## План исправлений (`FIX_PLAN`, `revise_count: 2`)

Закрываем все `3 MEDIUM` и `6 LOW` замечания первого независимого `DA_GATE` (`Gemini Helium (High)`, `DST: PASS`):

1. **`M1` (`src/progress/availability.blood`, `src/dst/progress_sim.blood`):** проверять `g.course_id == ctx.course_id`, `gr.course_id == ctx.course_id` и `item.course_id == ctx.course_id` в `eval_condition_leaf` и `ref_eval_leaf`; при cross-course несоответствии возвращать `false` независимо от `not` (+ unit-тест).
2. **`M2` (`src/progress/completion.blood`):** в `mark_viewed` сбрасывать `overrideby = .None`, когда автоматическое завершение по просмотру пересчитывает не-удерживаемый `Incomplete` override (+ RED → GREEN тест).
3. **`M3` (`src/progress/badges.blood`):** валидировать существование получателя, `UserStatus.Active` и `CAP_BADGES_EARN` (и `!is_issued` / статус значка / непросроченность) **до** вставки строки в `store.badge_manual_awards` (либо откатывать вставку при ошибке `issue_badge`) (+ unit-тест отсутствия осиротевшей записи `badge_manual_awards`).
4. **`L4` (`src/progress/badges.blood`):** использовать активный стек рекурсии (удалять `badge_id` из `visited` при откате, если значок не выдан) в `try_award_badge_inner`, чтобы каскад `A -> {B(A&&C), C(A)}` выдавал `B` сразу в том же проходе (+ тест).
5. **`L5` (`src/progress/completion.blood`, `src/progress/competency.blood`, `src/progress/types.blood`):** не подставлять `SYSTEM_CONTEXT_ID` в качестве контекста курса в `run_completion_regular_task` (`Role` критерий) — fail-closed пропуск при `enrol.get_course_context(course_id) == .None` (+ тест).
6. **`L6` (`src/progress/completion.blood`):** проверять `subject_user_id > 0` и существование пользователя в `override_activity_completion`; заменить `cc.timeenrolled + crit.enrolperiod` на checked/saturating `i64` сложение; явно задокументировать отличие `update_manual_completion` (отказ при любом `overrideby.is_some()`) от `is_override_held` для авто-пересчёта.
7. **`L7` (`src/progress/badges.blood`):** заменить последовательные `.replace()` в `render_badge_award_message` на однопроходную подстановку плейсхолдеров (чтобы `%lastname%` в имени не раскрывался повторно); в `run_badges_cron_task` перепроверять `availability` активности для `Activity`-критерия.
8. **`L8` (`src/ui/progress_view.blood`):** при `selected_cm_id == .None` отключать `wf_w10_explain_toggle` (даже при `can_ignore_restrictions`); убрать повторный `dispatch_badge_awarded_event` внутри `.BadgeAwardManual` (избежать двойного `badge_awarded` в `event_log`); не глотать `.Err(err)` от `dispatch_*` в `.ActivityOpen` и `.CourseSelfComplete`.
9. **`L9` (`src/dst/progress_sim.blood`):** отсортировать ключи `cm_completions` и `badge_issued` в `progress_dst_compute_state_digest`; выровнять `ref_eval_leaf` для `Grade` с `availability.blood` (`rawgrademin`/`rawgrademax` с fallback на `item.grademin`/`grademax` и единое поведение на missing `item`).
