---
workflow_state:
  workflow: wave-coding
  version: "1.0.0"
  state: ARCHIVED
  gate_verdict: { verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, revision: "W7" }
  revise_count: 3
  updated_at: "2026-12-31T00:30:00+03:00"
---

# W7. Категории, курсы, секции, форматы, пользовательские поля, группы, группировки, глобальные группы, теги, избранное и UI/DST

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium High`, `final_items: []` — 0 CRITICAL/HIGH/MEDIUM/LOW). Базовая ревизия: `217341d` (Blood `0.0.28`, W1–W6 завершены и заархивированы, `123/123` тестов GREEN, 7 эталонов DST в `scripts/check`).
- **Scope** — волна W7 (in-memory/contract слой + декларативный UI-воркфлоу + нативный `pkg/ui` + Course/UI DST) на **Blood `0.0.28`** по [CORE_PLAN.md](CORE_PLAN.md), [SPEC.md](SPEC.md), [DST_PROTOCOL.md](DST_PROTOCOL.md), [blood-ui](../skills/blood-ui/SKILL.md), [blood-ui-testing](../skills/blood-ui-testing/SKILL.md) и [ui-workflow-qa](../skills/ui-workflow-qa/SKILL.md):
  - **Доменный слой (`src/courses/`, namespace `lms.courses`):**
    - **Детерминированные швы:** все мутации принимают явные виртуальные часы (`now: i64`) и детерминированные монотонные ID, без wall-clock и недетерминированного `.Random`. Вся текстовая разметка (`CourseCategory.description`, `Course.summary`, `CourseSection.summary`, `CourseGroup.description`, `Grouping.description`, `Cohort.description`, `CustomField` text/textarea) очищается через `lms.content.sanitize_markup`.
    - **Категории курсов (`categories.blood`):**
      - логические поля `course_categories` (`id`, `name`, `idnumber`, `description_sanitized`, `parent_id`, `sortorder`, `coursecount`, `visible`, `visibleold`, `depth`, `path`, `theme`, `timemodified`);
      - строгая ацикличность дерева: `move_category(cat_id, new_parent_id, actor_role, now)` запрещает перенос категории в саму себя или в любого своего потомка (`CourseError.CycleDetected`), ограничивает глубину (`MAX_CATEGORY_DEPTH = 60`, согласовано с `MAX_CONTEXT_DEPTH = 64` в `src/auth/rbac.blood`: `System(1) + 60 Categories + Course(1) + Module(1) = 63 <= 64`) и атомарно пересчитывает `depth` и `path` для всей перенесённой ветви;
      - **каскадная видимость с `visibleold` (без затирания вложенных скрытых поддеревьев):**
        - скрытие категории (`set_category_visibility(cat_id, false)`): для **самой** явно скрываемой категории `cat_id` выставляет `visible = false` и `visibleold = false`; для её **потомков** (дочерних категорий и курсов), у которых в данный момент `visible == true`, сохраняет `visibleold = true` и выставляет `visible = false` (уже скрытые потомки сохраняют своё прежнее `visibleold` нетронутым); аналогично прямое скрытие курса (`set_course_visibility(course_id, false)`) выставляет `visible = false` и `visibleold = false`;
        - показ категории (`set_category_visibility(cat_id, true)`): если любой предок категории скрыт, выставляет только `cat.visibleold = true` при `cat.visible = false`; если все предки видимы, выставляет `cat.visible = true`, `cat.visibleold = true` и рекурсивно восстанавливает прямые/дочерние курсы и подкатегории с `visibleold == true` (не заходя в поддеревья, у которых `visibleold == false`);
        - при `move_category`, `move_course_to_category` или `delete_category(..., .Some(target_id))` в скрытую категорию переносимые видимые элементы сохраняют `visibleold = true` и становятся `visible = false`; при переносе в видимую категорию текущее `visible` элементов сохраняется;
      - **удаление категории (`delete_category(cat_id, move_to_category_id: Option<i64>, actor_role, now)`):**
        - при отсутствии `cat_id` → `CourseError.NotFound`;
        - при `.None` требует пустую категорию (0 курсов, 0 дочерних подкатегорий и 0 когорт в контексте данной категории, иначе `CourseError.CategoryNotEmpty`);
        - при `.Some(target_id)` проверяет существование `target_id` (иначе `CourseError.NotFound`), запрещает перенос в `cat_id` или её потомка (`CycleDetected`), и атомарно переносит в `target_id` все прямые курсы, прямые подкатегории и когорты категории `cat_id` (обновляя `Cohort.context_id`, `coursecount`, `depth`, `path` и `sortorder` — 0 сирот);
      - только `Admin` может создавать, редактировать, переносить, менять видимость и удалять категории (`CourseError.AccessDenied` для `Teacher`/`Student`/`Guest`); `Student`/`Guest` видят только категории, у которых `visible == true` по всей цепочке предков до корня.
    - **Курсы, секции и форматы (`courses_sections.blood`):**
      - логические поля `course` (`id`, `category_id`, `sortorder`, `fullname`, `shortname`, `idnumber`, `summary_sanitized`, `format: CourseFormat`, `showgrades`, `newsitems`, `startdate`, `enddate`, `marker`, `visible`, `visibleold`, `downloadcontent`, `groupmode: GroupMode`, `groupmodeforce`, `defaultgroupingid`, `lang`, `theme`, `timecreated`, `timemodified`, `enablecompletion`, `cacherev`, `originalcourseid`, `deletioninprogress`), плюс `owner_id` (назначенный преподаватель-владелец);
      - уникальность `shortname` (регистронезависимо, непустой) и непустого `idnumber` (`DuplicateShortname` / `DuplicateIdnumber`), проверка дат `enddate == 0 || startdate == 0 || enddate >= startdate` (`InvalidDateRange`), проверка существования категории и `defaultgroupingid` внутри того же курса (`CrossCourseMismatch`);
      - **безопасное удаление курса (2-фазное / fail-closed):** `begin_delete_course(course_id, actor_role, now)` (`Admin` only) выставляет `deletioninprogress = true` и блокирует любые последующие мутации курса, секций, форматов, полей, групп, группировок, тегов и избранного с `CourseError.DeletionInProgress`; `complete_delete_course(course_id, actor_role, now)` (`Admin` only) атомарно удаляет курс и все связанные записи (`CourseSection`, `CourseFormatOption`, `CustomFieldData`, `CourseGroup`, `GroupMember`, `Grouping`, `GroupingGroup`, `TagInstance`, `Favourite`), уменьшая `coursecount` категории;
      - логические поля `course_sections`: секция `0` создаётся при создании курса и **не может быть перемещена или удалена** (`CourseError.SectionZeroImmutable`);
      - **конкурентный перенос и удаление секций (`move_section`, `delete_section`) и согласованность `course.marker`:** используют оптимистичную проверку `expected_rev == course.cacherev` (`CourseError.StaleRevision` при гонке) и блокируются при `deletioninprogress == true`; гарантируют строго непрерывную нумерацию секций `0..N-1` без пропусков, дубликатов и потерянных разделов и инкрементируют `cacherev`; при перемещении/удалении секций `course.marker` отслеживается по ID выделенной секции (обновляется на новый номер секции после `move_section` / `delete_section` либо сбрасывается в `0`, если удалена сама выделенная секция); `delete_section` дополнительно очищает секционные `CourseFormatOption`;
      - логические поля `course_format_options` и 4 поставляемых формата (`format_topics`, `format_weeks`, `format_social`, `format_singleactivity`): валидация допустимых ключей/значений опций для каждого формата (`CourseError.InvalidFormatOption`), уникальность `(course_id, format, section_id, name)`.
    - **Пользовательские поля (`customfields.blood`):**
      - логические поля `customfield_category`, `customfield_field`, `customfield_data`, `customfield_shared` и все 6 типов полей (`Checkbox`, `Date`, `Number`, `Select`, `Text`, `Textarea`);
      - **ACL схемы:** создание/изменение категорий и определений полей (`create_cf_category`, `create_cf_field`, `share_cf_category`) доступно **только `Admin`** (`CourseError.AccessDenied` для прочих ролей);
      - **совместное использование (`customfield_shared`):** `share_cf_category(cf_cat_id, component, area, item_id, actor_role, now)` (`Admin` only) регистрирует уникальную связь `(category_id, component, area, item_id)` для категории с `shared == true` без дубликатов;
      - **типовая валидация значений (`set_cf_value`):**
        - `Checkbox`: строго `"0"` или `"1"` (если `required == true`, допускается только `"1"`);
        - `Date`: пустое значение (если `!required`) либо валидный `i64` epoch `>= 0`;
        - `Number`: пустое значение (если `!required`) либо валидный `i64` в границах `[min_num, max_num]` (при заданных границах);
        - `Select`: пустое значение (если `!required`) либо точное совпадение с одним из элементов `field.options`;
        - `Text`: однострочный текст (без `\n`/`\r`/управляющих байтов, длина после `trim` ≤ 255, `sanitize_markup`, непустой при `required`);
        - `Textarea`: многострочный текст (без `\0` и недопустимых управляющих байтов, `sanitize_markup`, непустой при `required`);
      - проверка уникальности среди курсов при `unique_value == true` (`CourseError.DuplicateValue`) и защита `locked == true` для не-`Admin` (`CourseError.CustomFieldLocked`).
    - **Группы, группировки и глобальные группы/когорты (`groups_cohorts.blood`):**
      - `groups`, `groups_members`, `groupings`, `groupings_groups`: уникальное членство `(group_id, user_id)` (идемпотентное добавление без дубликатов), политика видимости членства `GroupVisibility` (`All` | `Members` | `Own` | `None` — `Student` видит только разрешённых участников, `Guest` не видит членство), запрет назначения группы в группировку другого курса (`CourseError.CrossCourseMismatch`), каскадная очистка `groups_members` и `groupings_groups` при `delete_group`, сброс `course.defaultgroupingid = 0` и очистка `groupings_groups` при `delete_grouping`;
      - `cohort`, `cohort_members`: создание только `Admin` в контекстах `System` или `Category` (проверка через `lms.auth.ContextLevel`, иначе `CourseError.CohortInvalidContext`), уникальный непустой `idnumber`, уникальное членство `(cohort_id, user_id)`, каскадная очистка `cohort_members` при `delete_cohort`.
    - **Теги и избранное (`tags_favourites.blood`):**
      - `tag_coll`, `tag_area`, `tag`, `tag_instance`: нормализация имени тега (`trim` + `ascii_lower_str`), уникальность `(tagcoll_id, name)`, проверка `TagArea.enabled` (`CourseError.TagAreaDisabled`), уникальность `(component, itemtype, item_id, context_id, ti_userid, tag_id)` и непрерывный `ordering` `0..k-1`;
      - `favourite`: строгая изоляция по `user_id` (пользователь управляет и читает только собственное избранное, кроме `Admin`), запрет для `Guest` (`AccessDenied`), запрет добавления скрытого курса в избранное для `Student`, уникальность `(component, itemtype, item_id, context_id, user_id)` и непрерывный `ordering`.
  - **Декларативный UI-воркфлоу (`docs/domain/workflows/05-courses-and-groups.md`):**
    - state-machine поверх `CourseLifecycleState` (`Active | Hidden | DeletionPending`) + флаги `has_course` и `selected_section_num` (для защиты секции `0`), `form_spec` и `element_dependencies`.
  - **Нативный `pkg/ui` MVU-экран (`src/ui/courses_view.blood`, `tests/ui/courses_ui_tests.blood`, `namespace lms.ui.courses`):**
    - чистый `draw` + `on` под `ui.Scene.input_with` со стабильным корневым контейнером `wf_w7_root` (`a11y_role: region`) и 11 ключами действий `wf_w7_*`:
      `wf_w7_category_create`, `wf_w7_course_create`, `wf_w7_course_save`, `wf_w7_course_toggle_vis`, `wf_w7_section_move`, `wf_w7_section_delete`, `wf_w7_group_manage`, `wf_w7_cohort_assign`, `wf_w7_tag_toggle`, `wf_w7_favourite_toggle`, `wf_w7_course_delete`;
    - соблюдение чистоты `blood lint` (использование именованной структуры `pub struct CourseUiPerms { pub is_owner: bool, pub has_course: bool, pub can_move_section: bool }` вместо множественных `bool`-аргументов в публичном API, без `advice lint[bool_param_flag]`);
    - Level 1 headless тесты (`ui.Scene.open`, `ui.FakeShell`, `ui.OutlineText`, полная матрица `UI_ACTIONS` для `Admin`/`Teacher` (владелец и не-владелец)/`Student`/`Guest` × `Empty`/`Active`/`Hidden`/`DeletionPending` × `section == 0 / > 0`, состояния `empty`/`error`, `Reduced`/`Instant`, клавиатура/фокус, `a11y_name`/`a11y_role`, `d2 == d1` на redraw).
  - **Нативный Course/UI DST (`src/dst/courses_sim.blood`, `tests/dst/courses_sim_tests.blood`):**
    - реальные вызовы `lms.courses.*` и `lms.ui.courses.*` (включая `ui.Scene.open`, без копирования SUT!).
- **Out of scope (явный перенос; W7 реализует in-memory/contract слой и не меняет `docs/migration/coverage.tsv` — все строки остаются `blocked`):**
  - **86 external services W7** (`core_cohort_*`, `core_course_*`, `core_courseformat_*`, `core_customfield_*`, `core_group_*`, `core_tag_*`, `customfield_number_recalculate_value`) и таблица `course_published` (`hub`) — **W12**.
  - **1 плановая задача (`customfield_number\task\cron`), таблицы `tag_correlation`, `course_request`, 64 профильных `capability` (62 `W2` + 2 `W8`), 125 профильных `event-class`, live-таблицы W7 в PG17/SQLite и upstream PHPUnit/Behat тесты** — **W8 / W14 / W15 / W17–W18** (при этом контрактное поведение 4 форматов `format_*` и 6 типов `customfield_*` покрывается в `src/courses/`).
  - Реальные устройства (`ui.app`, GPU, системный ввод/IME, screen reader) — границы headless (`blood-ui-testing`).
- **Model matrix** — по [AGENTS.md](../AGENTS.md) (`repo`): координатор/планирование — текущая сессия; реализация (`W7-A → W7-B → W7-C`) — `Gemini Neon (High)`; DA/LV (`PLAN_GATE` и `DA_GATE`) — `Gemini Helium (High)`.
- **Risks:** `R8`, `R10`, `R11`, `R13`, `R14` остаются открыты; `R12` закрыт для headless W1–W7 после завершения W7; `R16` (`bcrypt`) W7 не затрагивает.

## Контракт доступа к данным и плагинам (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`).
- **СУБД:** W7 реализует in-memory/contract слой (`src/courses/`), схему БД Moodle не меняет; логические поля и уникальные ключи `course_categories`, `course`, `course_sections`, `course_format_options`, `customfield_category`, `customfield_field`, `customfield_data`, `customfield_shared`, `groups`, `groups_members`, `groupings`, `groupings_groups`, `cohort`, `cohort_members`, `tag_coll`, `tag_area`, `tag`, `tag_instance`, `favourite` соответствуют XMLDB `5.3.2+`.
- **Состав и версии плагинов:** ядро `course`, `courseformat`, `cohort`, `group`, `customfield`, `tag`, `favourites` и контракты 10 поставляемых плагинов (`format_topics`, `format_weeks`, `format_social`, `format_singleactivity`, `customfield_checkbox`, `customfield_date`, `customfield_number`, `customfield_select`, `customfield_text`, `customfield_textarea`, `2026100500`).
- **Покрываемые операции:** создание/перемещение/скрытие/удаление категорий с `visibleold` и защитой от циклов, создание/обновление/перенос/2-фазное удаление курсов (`deletioninprogress`), создание/конкурентный перенос/удаление секций (`SectionZeroImmutable`, `StaleRevision`, непрерывная нумерация `0..N-1`, пересчёт `course.marker`), валидация `CourseFormatOption`, CRUD и типовая/unique/locked валидация `CustomField` + `customfield_shared`, CRUD/членство/видимость `Group` и `Grouping` (`CrossCourseMismatch`), `Cohort` (`System`/`Category`), нормализация/упорядочение `Tag`, изолированное `Favourite`, UI-переходы `wf_w7_*`.

## Матрица `UI_ACTIONS` (`05-courses-and-groups`, `default_unlisted_roles: read_only_or_hidden`)

*(По прецеденту W4–W6 канонический контракт W7 с `form_spec` и `element_dependencies` хранится в [`05-courses-and-groups.md`](domain/workflows/05-courses-and-groups.md), без изменения W3-спецификации `UI_ACTIONS.md`.)*

Полное разбиение 11 ключей действий (`category_create`, `course_create`, `course_save`, `course_toggle_vis`, `section_move`, `section_delete`, `group_manage`, `cohort_assign`, `tag_toggle`, `favourite_toggle`, `course_delete`; `wf_w7_root` — корневой контейнер сцены):

| Состояние курса | Роль | `required_actions` | `forbidden_actions` |
|---|---|---|---|
| `Empty` (`has_course == false`) | `Admin` | `wf_w7_category_create`, `wf_w7_course_create`, `wf_w7_cohort_assign` | `wf_w7_course_save`, `wf_w7_course_toggle_vis`, `wf_w7_section_move`, `wf_w7_section_delete`, `wf_w7_group_manage`, `wf_w7_tag_toggle`, `wf_w7_favourite_toggle`, `wf_w7_course_delete` |
| `Empty` (`has_course == false`) | `Teacher` / `Student` / `Guest` | — | все 11 `wf_w7_*` |
| `Active` | `Admin` | `wf_w7_category_create`, `wf_w7_course_create`, `wf_w7_course_save`, `wf_w7_course_toggle_vis`, `wf_w7_section_move` (when `selected_section_num > 0`), `wf_w7_section_delete` (when `selected_section_num > 0`), `wf_w7_group_manage`, `wf_w7_cohort_assign`, `wf_w7_tag_toggle`, `wf_w7_favourite_toggle`, `wf_w7_course_delete` | `wf_w7_section_move` (when `selected_section_num == 0`), `wf_w7_section_delete` (when `selected_section_num == 0`) |
| `Active` | `Teacher` (владелец/назначенный) | `wf_w7_course_save`, `wf_w7_course_toggle_vis`, `wf_w7_section_move` (when `selected_section_num > 0`), `wf_w7_section_delete` (when `selected_section_num > 0`), `wf_w7_group_manage`, `wf_w7_tag_toggle`, `wf_w7_favourite_toggle` | `wf_w7_category_create`, `wf_w7_course_create`, `wf_w7_cohort_assign`, `wf_w7_course_delete` (+ `wf_w7_section_move`/`wf_w7_section_delete` when `selected_section_num == 0`) |
| `Active` | `Teacher` (не владелец) | `wf_w7_favourite_toggle` | все остальные 10 `wf_w7_*` |
| `Active` | `Student` | `wf_w7_favourite_toggle` | все остальные 10 `wf_w7_*` |
| `Active` | `Guest` | — | все 11 `wf_w7_*` |
| `Hidden` | `Admin` | `wf_w7_category_create`, `wf_w7_course_create`, `wf_w7_course_save`, `wf_w7_course_toggle_vis`, `wf_w7_section_move` (when `selected_section_num > 0`), `wf_w7_section_delete` (when `selected_section_num > 0`), `wf_w7_group_manage`, `wf_w7_cohort_assign`, `wf_w7_tag_toggle`, `wf_w7_favourite_toggle`, `wf_w7_course_delete` | `wf_w7_section_move` (when `selected_section_num == 0`), `wf_w7_section_delete` (when `selected_section_num == 0`) |
| `Hidden` | `Teacher` (владелец/назначенный) | `wf_w7_course_save`, `wf_w7_course_toggle_vis`, `wf_w7_section_move` (when `selected_section_num > 0`), `wf_w7_section_delete` (when `selected_section_num > 0`), `wf_w7_group_manage`, `wf_w7_tag_toggle`, `wf_w7_favourite_toggle` | `wf_w7_category_create`, `wf_w7_course_create`, `wf_w7_cohort_assign`, `wf_w7_course_delete` (+ `wf_w7_section_move`/`wf_w7_section_delete` when `selected_section_num == 0`) |
| `Hidden` | `Teacher` (не владелец) / `Student` / `Guest` | — | все 11 `wf_w7_*` |
| `DeletionPending` | `Admin` / `Teacher` / `Student` / `Guest` | — (fail-closed блокировка экрана на время удаления курса; `COMPLETE_DELETE` выполняется программно/серверно и переводит экран в `Active` с `has_course = false`) | все 11 `wf_w7_*` |

## Спецификация Course/UI DST W7 (`w7-jsonl-1`)

- Обязательные поля по [DST_PROTOCOL.md](DST_PROTOCOL.md) (отсортированные ключи на всех уровнях через `std.json.Writer`, без wall-clock и `0x...`):
  - `header`: `actor_budget`, `blood_version: "0.0.28"`, `fixture_hash`, `fonts`, `format_version: "w7-jsonl-1"`, `locale`, `moodle_version: "2026100502.02"`, `motion`, `profile: "courses-ui"`, `record: "header"`, `revision`, `scale`, `scenario`, `seed`, `step_budget`, `theme`, `viewport_h`, `viewport_w`.
  - `step`: `a11y_name`, `a11y_role`, `action`, `action_enabled`, `action_visible`, `actor`, `delivery_order`, `fault`, `focus_after`, `focus_before`, `input` (`{key, msg, role}`), `input_kind`, `invariants`, `key_path`, `observed`, `record: "step"`, `state` (`{cacherev, categories, cohorts, courses, groups, sections, status}`), `step`, `vtime`.
  - `summary`: `expected`, `faults_hit` (все 7 обязательных маркеров: `category_cycle_rejected`, `stale_section_move_rejected`, `section_zero_delete_blocked`, `concurrent_delete_blocked_write`, `cross_course_grouping_rejected`, `locked_customfield_rejected`, `unauthorized_role_or_hidden_denied`), `first_divergence`, `observed`, `record: "summary"`, `replay_cmd: "DST_MODE=w7 DST_SEED=<seed> ./scripts/dst"`, `seed`, `state_digest`, `status`, `steps`, `vtime`.
- Дополнительно в сценарии `courses_sim` и шаговых инвариантах обязательно прогоняются и проверяются: отказ перемещения секции 0 (`section_zero_move_blocked`), вложенный каскад `visibleold`, `CohortInvalidContext`, `TagAreaDisabled` и cross-user изоляция `Favourite`.
- **Именованные шаговые инварианты (`step.invariants`):** `no_category_cycles`, `sections_contiguous_no_loss`, `no_orphan_children_after_delete`, `deletion_in_progress_blocks_writes`, `group_and_cohort_membership_unique`, `visibility_and_favourites_isolated`, `role_and_ui_actions_enforced`.
- 100-seed sweep (`seed 1..100` × 2 прогона) обязан дать 100 побайтно идентичных пар и ≥90 уникальных дайджестов; эталон `docs/evidence/w7-replay.tsv` (`seed\tdigest`) фиксируется координатором после `DA_GATE PASS`.

## Порядок треков (строго последовательно `W7-A → W7-B → W7-C`)

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `main.blood`, `scripts/check`, `docs/WAVE7_PLAN.md`, `docs/CORE_PLAN.md`, `docs/MIGRATION.md`, `docs/domain/workflows/05-courses-and-groups.md`, `docs/evidence/w7-replay.tsv`, `DEVLOG.md`, `RISK_REGISTER.md` | Декларативный workflow W7 (`05-courses-and-groups.md`), интеграция `DST_MODE=w7` / `w7-sweep` в `main.blood`, сверка `docs/evidence/w7-replay.tsv` в `scripts/check`, полная регрессия W1–W7, коммиты. |
| W7-A | `src/courses/**`, `tests/courses/**` | Реализовать `lms.courses` (категории с `visibleold` и защитой от циклов, курсы с 2-фазным `deletioninprogress` и очисткой, секции с `SectionZeroImmutable` и оптимистичным `cacherev` + `marker`, 4 формата, 6 типов `customfield` + `customfield_shared` + `locked`/`unique_value`, группы/группировки с `GroupVisibility` и `CrossCourseMismatch`, когорты в `System`/`Category` + перенос при `delete_category`, нормализованные теги и изолированное избранное) + unit-тесты (RED → GREEN). |
| W7-B | `src/ui/courses_view.blood`, `tests/ui/courses_ui_tests.blood` | После W7-A реализовать нативный `pkg/ui` MVU-экран W7 (`namespace lms.ui.courses`, `wf_w7_root` + 11 `wf_w7_*`, `CourseUiPerms`, каталог/редактор/перенос секций) поверх `lms.courses.*` + headless Level 1 тесты (`ui.Scene.open`, полная матрица `UI_ACTIONS` × `Empty`/`Active`/`Hidden`/`DeletionPending` × `section == 0 / > 0`, состояния `empty`/`error`, `Reduced`/`Instant`, non-owner denial, клавиатура/фокус/`a11y`, `d2 == d1` на redraw, RED → GREEN). Не трогать остальные `src/ui/*`. |
| W7-C | `src/dst/courses_sim.blood`, `tests/dst/courses_sim_tests.blood` | После W7-B реализовать нативный Course/UI DST W7 поверх реальных `lms.courses.*` и `lms.ui.courses.*`, все 7 fault-маркеров, 7 инвариантов и дополнительные зонды (`section_zero_move_blocked`, `visibleold`, `CohortInvalidContext`, `TagAreaDisabled`, cross-user `Favourite`), канонический JSONL `w7-jsonl-1` (`std.json.Writer`), параметризованный `(seed: u64)` тест + RED → GREEN с `blood test --replay bt1_...`, и 100-seed sweep через `sweep_courses_dst(1, 100)` (и после интеграции координатором в `main.blood` — повтор `DST_MODE=w7-sweep` в `$TMPDIR`). Не трогать остальные `src/dst/*`. |

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint` 0 warnings, `blood test --engine native` с жёстким `awk` `executed>0 && passed==executed && failed=0 && skipped=0 && refused=0`, `blood build -o build/dst`), сверка W1–W7 baseline, проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Доменные и headless UI тесты (`tests/courses/**`, `tests/ui/courses_ui_tests.blood`):** RED → GREEN для всех требований W7-A и W7-B (ацикличность категорий, вложенный `visibleold`, перенос когорт при `delete_category`, `SectionZeroImmutable`, `StaleRevision` при конкурентном переносе/удалении секций и `course.marker`, 2-фазное удаление курса и каскадная очистка, 4 формата, 6 типов `customfield` + `customfield_shared` + `locked`/`unique_value`, `GroupVisibility`, `CrossCourseMismatch`, `CohortInvalidContext`, нормализация тегов, изоляция избранного, `ui.Scene.open` + полная матрица `UI_ACTIONS` + `empty`/`error` + `Reduced`/`Instant` + клавиатура/фокус/`a11y`/`d2 == d1`).
3. **Нативный DST W7 (`tests/dst/courses_sim_tests.blood`):** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением JSONL и ≥90 уникальными дайджестами, достижение всех 7 fault-маркеров и 7 инвариантов, реальные вызовы `lms.courses.*` / `lms.ui.courses.*`, явный `RED → GREEN` и воспроизведение `bt1_...` через `blood test --replay <TOKEN>`.
4. **Независимый `DA_GATE` (`Gemini Helium High`):** проверка реализации, тестов, `git diff`, локальных ссылок, DST и `RED → GREEN`; все замечания (включая `LOW`, Rule 2) исправляются до `PASS` либо фиксируются как follow-up.

## План исправлений (`FIX_PLAN`, `revise_count: 3`)

Устраняем оба замечания `MEDIUM` и все 5 advisory `LOW` из отчёта `DA_GATE` (`Gemini Helium High`):

1. **MEDIUM-1 (`src/courses/categories.blood:221-254,310-343,686-718`, `recompute_subtree` + `tests/courses/courses_tests.blood` + `src/dst/courses_sim.blood`):**
   - В `hide_category_courses_cascade`, `show_descendants_cascade` и `hide_moved_subtree_under_hidden_parent` пропускать курсы с `c.deletioninprogress == true` (не менять `visible`, `visibleold`, `timemodified`).
   - В `delete_category(..., .Some(target_id), ...)` до любых мутаций проверять все прямые курсы `cat_id`: при наличии курса с `c.deletioninprogress == true` возвращать fail-closed `CourseError.DeletionInProgress` (аналогично при `move_category` в скрытую категорию не мутировать поля видимости/времени `DeletionPending` курсов).
   - Добавить доменный тест (скрытие/показ/удаление категории с `DeletionPending` курсом) и DST-зонд с инвариантом в `src/dst/courses_sim.blood` + `tests/dst/courses_sim_tests.blood`.
2. **MEDIUM-2 (`src/ui/courses_view.blood:784-815` + `tests/ui/courses_ui_tests.blood`):**
   - В `draw()` проверять `s.store.is_course_visible_to(eff_course_id, s.actor_id, s.role)`: если курс скрыт или недоступен актору (`Student`/`Guest`/не-владелец `Teacher`), не рендерить `course_overview_section` (`course_title`, `course_summary`, `course_stats`, `sections_list`), а показывать `course_restricted_section` без утечки деталей.
   - Чтение `s.store.is_course_favourited(eff_course_id, fav_uid)` в `draw()` разрешать только при `s.role != .Guest && s.actor_id > 0i64 && (fav_uid == s.actor_id || s.role == .Admin)`, иначе отображать `"Favourite: restricted"` и отдельный ключ/маркер без чтения чужого состояния.
   - Добавить в `tests/ui/courses_ui_tests.blood` прямые проверки на оба контрпримера (`Hidden` обзор не рендерится, чужое `Favourite` не раскрывается).
3. **LOW-1 (`src/courses/groups_cohorts.blood:336-355`):** в `assign_group_to_grouping` проверять `require_mutable_course(store, gr.course_id, actor_id, actor_role)` до `CrossCourseMismatch` (после проверки существования `gr` и `grp`), чтобы неавторизованные вызовы и `DeletionPending` давали `AccessDenied`/`DeletionInProgress`.
4. **LOW-2 (`src/courses/customfields.blood:330-355`):** в `set_cf_value` проверять, что категория поля относится к `("core_course", "course")` (либо `item_id == course_id || item_id == 0i64`, либо расшарена в `("core_course", "course", course_id)` / `item_id == 0i64` через `customfield_shared`), иначе `CourseError.InvalidInput` / `AccessDenied`.
5. **LOW-3 (`src/courses/tags_favourites.blood:299`):** в `set_course_favourite` при `user_id != actor_id` проверять `is_course_visible_to(store, course_id, user_id, .Student)` (чтобы `Admin` не мог добавить скрытый курс в избранное студента).
6. **LOW-4 (`src/courses/courses_sections.blood:523-532`):** в `complete_delete_course` удалять `cf_data` с проверкой `d.instance_id == course_id && cf_field.category -> component == "core_course" && area == "course"` (изоляция по области курса).
7. **LOW-5 (`src/dst/courses_sim.blood:2808` и `src/ui/courses_view.blood:139`):** в `courses_sim.blood` привязывать `step.actor` к реальной роли/актору `s.ui` (вместо независимого `rng.below`), а в `lms.ui.courses.can_manage` проверять `actor_id > 0i64` для `Admin` так же, как в `lms.courses.can_manage_course`.
