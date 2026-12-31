---
workflow: wave-coding
version: "1.0.0"
state: ARCHIVED
gate_verdict: { authority: critic, verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, at: "2026-12-31T09:42:00+03:00" }
revise_count: 2
updated_at: "2026-12-31T09:45:00+03:00"
---

# W9. Журнал оценок (`grades`), шкалы, категории, формулы (`mathslib`), штрафы (`gradepenalty`), рейтинги (`rating`), рубрики (`grading`/`gradingform`), импорт/экспорт/отчёты и Grades/UI DST

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium (High)`, `revise_count: 2`, 0 CRITICAL/HIGH/MEDIUM, 2 `LOW` advisory зафиксированы в `DEVLOG.md` как follow-up на W12). Базовая ревизия: `0917f63` (Blood `0.0.28`, W1–W9 завершены и заархивированы, `201/201` тестов GREEN, 10 эталонов DST W1–W9 в `scripts/check`).
- **Scope** — волна W9 (in-memory/contract слой + декларативный UI-воркфлоу + нативный `pkg/ui` + Grades/UI DST) на **Blood `0.0.28`** по [CORE_PLAN.md](CORE_PLAN.md), [SPEC.md](SPEC.md), [DST_PROTOCOL.md](DST_PROTOCOL.md), [blood-ui](../skills/blood-ui/SKILL.md), [blood-ui-testing](../skills/blood-ui-testing/SKILL.md) и [ui-workflow-qa](../skills/ui-workflow-qa/SKILL.md).
- **Связанные эталонные исходники Moodle `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`):**
  - `public/lib/grade/constants.php`, `public/lib/gradelib.php` (`grade_floatval`, `grade_floats_equal`, `grade_floats_different`, `grade_get_letters`),
  - `public/lib/grade/grade_item.php` (`bounded_grade`, `is_overridable_item`, `update_raw_grade`, `update_final_grade`), `public/lib/grade/grade_grade.php` (`is_hidden`, `is_locked`), `public/lib/grade/grade_category.php` (агрегации, `keephigh`/`droplow`, `can_apply_limit_rules`, `Mode` tie-breaking, `auto_update_max`, `aggregationstatus`/`aggregationweight`),
  - `public/grade/UPGRADING.md` (`MDL-88881` — outcomes без шкалы + `grade_outcomes_modules`),
  - `public/grade/classes/penalty_manager.php` (`is_penalty_enabled_for_grade`, `apply_grade_penalty_to_user`) и `public/grade/penalty/duedate/classes/penalty_calculator.php` (`module -> course -> system`, `overdueby`, `penalty`, `deductedmark`),
  - `public/lib/evalmath/evalmath.class.php` (`mathslib`), `public/rating/lib.php`, `public/grade/grading/form/{rubric,guide}/lib.php`, `public/grade/import/{csv,direct,xml}/`, `public/grade/export/{ods,txt,xls,xml}/`, `public/grade/report/{grader,history,outcomes,overview,singleview,summary,user}/`.
- **Model matrix** — по [AGENTS.md](../AGENTS.md): координатор/планирование — текущая сессия; **вся делегированная работа (`PLAN_GATE`, реализация `W9-A → W9-B → W9-C`, `DA_GATE`) — `Gemini Helium (High)`**.
- **Risks:** `R8`, `R10`, `R11`, `R13`, `R14`, `R16` остаются открыты (SQL DDL и live-таблицы W9 остаются в W17–W18); `R12` расширяется на headless W9; `R2`, `R7`, `R9`, `R15` не затрагиваются.

## Контракт доступа к данным и плагинам (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`).
- **СУБД:** W9 реализует детерминированный in-memory/contract слой (`src/grades/`, `namespace lms.grades`) без изменения схемы БД Moodle; все логические сущности и ограничения соответствуют XMLDB `5.3.2+`:
  - ядро: `scale`, `grade_outcomes`, `grade_outcomes_modules` (`MDL-88881`), `grade_categories`, `grade_items`, `grade_grades` (UNIQUE `(itemid, userid)`), `grade_grades_history`, `grade_import_values`, `grade_letters`, `grade_settings`, `rating`, `grading_areas`, `grading_definitions`, `grading_instances`;
  - плагины (7 таблиц W9): `gradepenalty_duedate_rule`, `gradingform_rubric_criteria`, `gradingform_rubric_levels`, `gradingform_rubric_fillings`, `gradingform_guide_criteria`, `gradingform_guide_fillings`, `gradingform_guide_comments`.
- **Состав и версии компонентов (4 подсистемы + 17 плагинов W9, `2026100500`):**
  - подсистемы: `grades`, `grading`, `mathslib`, `rating`;
  - `gradeexport`: `ods`, `txt`, `xls`, `xml` (4);
  - `gradeimport`: `csv`, `direct`, `xml` (3);
  - `gradepenalty`: `duedate` (1);
  - `gradereport`: `grader`, `history`, `outcomes`, `overview`, `singleview`, `summary`, `user` (7);
  - `gradingform`: `guide`, `rubric` (2).
- **Покрытие 3 плагинов с 0 upstream-тестами в `moodle-tests.tsv`:** `gradeimport_direct`, `gradereport_outcomes`, `gradereport_summary` получают обязательные явные контрактные, поведенческие и DST-тесты Blood в `tests/grades/` и `tests/dst/grades_sim_tests.blood`.
- **Capabilities в `register_grade_capabilities(mut rbac: lms.auth.RbacStore)`:**
  - **20 плагинных capabilities W9** из `moodle-inventory.tsv`: `gradeexport/{ods,txt,xls,xml}:{publish,view}`, `gradeimport/{csv,xml}:view`, `gradeimport/xml:publish`, `gradeimport/direct:view`, `gradepenalty/duedate:manage`, `gradereport/{grader,history,outcomes,overview,singleview,summary,user}:view`.
  - **Дополнительные core-capabilities для рейтингов** (проверка прав `rating`): `moodle/rating:rate`, `moodle/rating:view`, `moodle/rating:viewany`, `moodle/rating:viewall` (явно помечаются как `core`, не входят в счётчик `20` плагинных capabilities W9).
- **10 плагинных `event-class` W9 из `moodle-inventory.tsv`:**
  - `4 × grade_exported` (`source`: `public/grade/export/{ods,txt,xls,xml}/classes/event/grade_exported.php`);
  - `6 × grade_report_viewed` (`source`: `public/grade/report/{grader,history,outcomes,overview,singleview,user}/classes/event/grade_report_viewed.php`; у `gradereport_summary` событие отсутствует в Moodle 5.3.2+ и не публикуется).
  - События публикуются в `lms.core.EventBus` с составным ключом `EventKey { kind: "event-class", name, source }` (`src/core/types.blood:27-31`). Ядровое событие `user_graded` вне счётчика 10 плагинных event-classes W9 (интегрируется в W10/W11).
- **Пре-трековые правки координатора не требуются:** текущие публичные API `RbacStore`, `UserStore`, `CourseStore` (включая `Course.showgrades: bool`), `EnrolStore` (`is_enrolled`, `get_users_courses`, `list_course_participants`, `get_course_context`, `SITEID = 1`) и `EventBus` достаточны.

## Точная арифметика, округление, пустые оценки, блокировка, переопределения и штрафы

1. **Фиксированная точка 5 знаков (`GRADE_SCALE = 100000i64`, соответствие Moodle `NUMERIC(10,5)` и `grade_floatval`):**
   - В **Blood `0.0.28` нет типов `i128` / `u128`**; целые типы только `8/16/32/64` бит, арифметика checked по умолчанию (`std.i64.MIN` нельзя отрицать напрямую).
   - Все числовые значения оценок, минимумов, максимумов, штрафов и весов хранятся в `ScaledNum { pub micros5: i64 }` (`value * 100_000`). Допустимый хранимый диапазон оценок — `MAX_ABS_GRADE_MICROS5 = 9_999_999_999i64` (`±99999.99999`, строгое соответствие `NUMERIC(10,5)`); промежуточные вычисления сумм/весов могут использовать весь диапазон `i64` с явной ошибкой `GradeError.Overflow` при выходе за предел.
   - **Безопасный `mul_div_round_half_away(a: i64, b: i64, den: i64) -> i64 fails { GradeError }` без `i128`:**
     - При `den == 0` -> `fail GradeError.DivisionByZero`.
     - Знак результата `neg = (a < 0) ^ (b < 0) ^ (den < 0)`. Модули переводятся в `u64` без overflow на `std.i64.MIN` (например, `abs_u64(x): if x >= 0 { x.to_u64() } else { (0u64).wrapping_sub(x.to_u64()) }` либо явная ветка для `std.i64.MIN` -> `9223372036854775808u64`).
     - Произведение `|a| * |b|` вычисляется в 128-битной паре `(hi: u64, lo: u64)` через разбиение каждого `u64` на 32-битные половины `(a_hi, a_lo) * (b_hi, b_lo)`.
     - Деление `(hi, lo)` на `d: u64` с остатком выполняется программным поразрядным делением (`loop` по 128/64 битам без float и без `i128`) -> `(q_hi, q_lo, rem)`.
     - Округление **PHP `round($n, 5)` half-away-from-zero**: если `rem >= d - rem` (сравнение без overflow для `2 * rem >= d`), то `q_lo += 1` (с переносом в `q_hi`). Если `q_hi != 0` или `q_lo` не помещается в `i64` (с учётом `neg` и `MAX_ABS_GRADE_MICROS5` там, где применяется ограничение поля) -> `fail GradeError.Overflow`.
     - Для `display` с `decimals: u8` (`0..=5`) округление выполняется тем же `mul_div_round_half_away(micros5, 1, 10^(5 - decimals)) * 10^(5 - decimals)`.
   - `grade_floats_equal(a: Option<ScaledNum>, b: Option<ScaledNum>)`: `.None == .None`, `.None != .Some(0)`, `.Some(x) == .Some(y)` iff `x.micros5 == y.micros5`.
   - `bounded_grade(item, value, unlimited_grades: bool, max_coef: i64)`:
     - Валидация при создании/обновлении `GradeItem`: если `grademin > grademax` -> `fail GradeError.InvalidInput`.
     - `.None` остаётся `.None`.
     - Для `GradeType.Scale`: `round_half_away((value.micros5 + 1) / 100_000) * 100_000` (точное соответствие Moodle `round($gradevalue + 0.00001)` в `grade_item.php:1702`), зажатое в `[grademin=1*100_000, grademax=N*100_000]`.
     - Для `GradeType.Value`: `max_cap = grademax` по умолчанию (`max_coef: i64 = 10i64`, настраивается в `GradeStore`, вместе с `unlimited_grades: bool = false`). Если `unlimited_grades == true`, либо (`(item.itemtype == Category || item.itemtype == Course)` и категория имеет `aggregation >= 100` — зарезервировано под будущие коды >100% как в `grade_item.php:1715`), то `max_cap = grademax * max_coef` (с проверкой `Overflow`). Результат зажат в `[grademin, max_cap]`; при `grademin == grademax` возвращает `grademin`.
   - Отображение (`DisplayType`): `Real`, `Percentage` (`((value - min) * 100) / (max - min)` с `""` при `min == max`), `Letter` (`grade_letters`: `course -> category -> system`, дефолт Moodle `93:A, 90:A-, 87:B+, 83:B, 80:B-, 77:C+, 73:C, 70:C-, 67:D+, 60:D, 0:F`; **клампинг процентов** перед сопоставлением с границами: `< 0%` → `0%`, `> 100%` → `100%`), и комбинированные `RealPercentage`, `RealLetter`, `LetterReal`, `LetterPercentage`, `PercentageLetter`, `PercentageReal`.
2. **Пустые оценки (`.None`) vs ноль (`.Some(0)`):**
   - `aggregateonlygraded == true`: `.None` **исключается** из знаменателя (`aggregationstatus = AggregationStatus.NoValue`, `aggregationweight = 0`). Если все дочерние элементы `.None`, итог категории/курса равен **`.None`** (не `0`!).
   - `aggregateonlygraded == false`: `.None` заменяется на `child.grademin` (обычно `0`) в расчёте агрегации и сохраняет исходный `rawgrade = None` на самом дочернем `grade_grades`.
   - Для `WeightedMean`/`SimpleWeightedMean`/`Sum`: при нулевой сумме весов/максимумов возвращается `.None` (никакого деления на ноль).
3. **Точные правила 9 агрегаций, `keephigh`/`droplow` и `auto_update_max` (`grade_category.php`):**
   - `keephigh` и `droplow` взаимно исключают друг друга (`grade_category.php:256-260`): если `droplow > 0`, то `keephigh` принудительно сбрасывается в `0`.
   - Для `Sum` (`Natural`) `can_apply_limit_rules()` (`grade_category.php:1883+`): `keephigh`/`droplow` разрешены только если все учитываемые не-extra-credit дочерние элементы имеют одинаковый `grademax` и одинаковый `grademin` и не содержат `weightoverride` (иначе правила лимитов не применяются / возвращают `InvalidInput` при попытке задать несовместимую пару).
   - **Tie-breaking для `droplow`** (`grade_category.php:1810-1840`): при равных нормализованных оценках в первую очередь отбрасывается элемент с **большим `grademax`** (затем стабильно по большему `item.id` для полной детерминированности). Элементы `extra credit` (`aggregationcoef > 0`) **не** участвуют в `keephigh`/`droplow`. Отброшенные получают `aggregationstatus = AggregationStatus.Dropped`, `aggregationweight = 0`.
   - **Tie-breaking для `Mode`** (`grade_category.php:1110`): при равной частоте встречаемости выбирается **наибольшее числовое значение** (`rsort` по значению).
   - **`ExtraCreditMean` / `SimpleWeightedMean`** (`grade_category.php:1220, 1306`): если обычных (не-extra-credit) оценок нет, а оценки с `aggregationcoef > 0` есть, возвращается ограниченная сумма/вклад extra credit (а не `.None`).
   - **`auto_update_max` для `Sum` (`Natural`)** (`grade_category.php:1530-1586`): не пересчитывается для вычисляемой (`calculation != ""`) категории; пропускает элементы `extra credit` (`aggregationcoef > 0`) и элементы с `weightoverride && aggregationcoef2 <= 0`; при отсутствии учитываемых элементов устанавливает `grademin = 0`, `grademax = 0`.
4. **Блокировка (`locked` и `locktime`) и скрытие (`hidden`):**
   - Элемент заблокирован: `item.locked || (item.locktime > 0 && now >= item.locktime)`.
   - Оценка заблокирована: `grade.locked || (grade.locktime > 0 && now >= grade.locktime)`.
   - Запрещены любые мутации (`update_raw_grade`, `update_final_grade`, `apply_rubric_instance`, `apply_guide_instance`, `apply_duedate_penalty`, `add_rating` с пушем в item, `import_commit`) при блокировке `item` или `grade` (`GradeError.GradeLocked` / пропуск в `skipped_locked` при batch-импорте и `singleview`).
   - `set_grade_lock(false, now)`: снимает `grade.locked = false` **и** сбрасывает истёкший `grade.locktime = 0` (когда `grade.locktime > 0 && now >= grade.locktime`), иначе оценка осталась бы немедленно заблокированной. Аналогично для `set_item_lock(false, now)`.
   - Во время `regrade_final_grades` заблокированные строки **сохраняются побайтно**.
   - **Формула скрытия Moodle (`grade_grade.php:631`):** `is_hidden(hidden, now) = (hidden == 1) || (hidden > 1 && now < hidden)` (`hidden == 0` — видимо; при `now == hidden` — уже видимо).
5. **Переопределение (`overridden`) и `is_overridable_item` (`grade_item.php:1214-1221`):**
   - `is_overridable_item(item, override_cat_enabled)`:
     - `true` для `ItemType.Mod` (external), для любого вычисляемого элемента (`calculation != ""`), а также для `ItemType.Category` и `ItemType.Course` при `override_cat_enabled == true` (дефолт `true` в `GradeStore`).
     - `false` для `ItemType.Manual` и `ItemType.Outcome` (если не calculated).
   - `update_final_grade`: на переопределяемом элементе устанавливает `grade.overridden = (now > 0 ? now : 1i64)`, на `Manual` оставляет `overridden = 0`; сохраняет `bounded_grade(finalgrade)` и пишет `grade_grades_history(Insert|Update)`.
   - В UI: кнопка `wf_w9_grade_save` представляет прямую правку (`Manual`/не-overridden); в состоянии `Overridden` заблокирована — для правки используется `wf_w9_grade_override`, для сброса — `wf_w9_override_clear`.
   - В доменном API: `update_raw_grade` при `grade.overridden > 0` **обновляет `rawgrade`** (и пишет историю), **сохраняя** ручной `finalgrade` нетронутым; `regrade_final_grades` и `apply_duedate_penalty` при `overridden > 0` не перезаписывают `finalgrade` (включая переопределённый итог категории/курса!).
   - `clear_override`: сбрасывает `overridden = 0` и пересчитывает `finalgrade` (от `rawgrade`/штрафа/`multfactor`/`plusfactor` для обычного элемента либо из агрегации/формулы для категории/курса).
6. **Штрафы `gradepenalty_duedate` (`penalty_manager.php:146-162`, `penalty_calculator.php:44, 74-83`, `grade_item.php:896-901, 2107-2119`):**
   - Штраф **не применяется** (`deductedmark = 0`, без изменения `finalgrade`), если: `diff = submission_time - due_time <= 0`, либо `item`/`grade` заблокирован, либо `grade.overridden > 0`, либо `rawgrade == None`, либо `rawgrade <= grademin`, либо текущий `finalgrade <= grademin` (если он уже задан).
   - Поиск эффективных правил в иерархии `module_context_id -> course_context_id -> system_context_id` (первый непустой набор правил, отсортированный по `sortorder`). Выбирается **первое** правило с `diff <= rule.overdueby`; если `diff > last.overdueby`, выбирается **последнее** правило.
   - `deductedmark = mul_div_round_half_away(item.grademax.micros5, penalty_pct.micros5, 100 * GRADE_SCALE)` (в диапазоне `[0, grademax]`).
   - Порядок расчёта: `penalised_raw = max(item.grademin, rawgrade - deductedmark)` **ДО** применения `adjust_raw_grade` (`multfactor`/`plusfactor`).
   - Единая политика при повторном `update_raw_grade`: если `rawgrade` изменился и на записи уже сохранены `submission_time`/`due_time` (или ненулевой `deductedmark`), `deductedmark` сохраняется и вычитается единообразно как при `update_raw_grade`, так и при `regrade_course` (если только не вызван явный сброс штрафа `clear_duedate_penalty`).
7. **Порядок мутаций (`atomicity`):**
   - Все проверки `SITEID`, `course.deletioninprogress`, `enrolled`/`user`, `locked`, `gradetype != None/Text`, `grademin <= grademax`, `idnumber`, циклов формул и валидности рубрик/шкал выполняются **до** мутации `items`/`grades`/`history`/`events` (урок `MEDIUM-1` из W8).

## Контракт `mathslib` (`evalmath.class.php` fixed-point подмножество)

| Правило | Контракт |
|---|---|
| Ссылка `[[idnumber]]` | Несуществующий `idnumber` -> `GradeError.UnknownFormulaRef`; существующий элемент с пустой оценкой (`.None`) -> `0` (как в Moodle gradebook formula) либо явное распространение `.None`, только если `aggregate_null_strict` задан; по умолчанию `.None` трактуется как `0` (и фиксируется в тесте). |
| Самоссылка / циклы | `[[self]]` или цикл `[[a]] -> [[b]] -> [[a]]` -> `GradeError.FormulaCycle` (проверяется и в `validate_formula`, и в `regrade_course`). |
| Операторы и сравнения | `+ - * / ^`, унарный `-`, скобки, `< <= > >= == !=` (возвращают `1` или `0` в `ScaledNum`, нужны для `if(cond, a, b)`). `^` правоассоциативен, ограничен целыми показателями `|exp| <= 20` без float/`i128` с проверкой `Overflow` (дробный показатель -> `GradeError.InvalidFormula`). |
| Функции | `sum(...)`, `average(...)`, `min(...)`, `max(...)`, `round(x[, d])`, `ceil(x)`, `floor(x)`, `abs(x)`, `mod(a, b)`, `power(a, b)`, `if(cond, a, b)` / `ifthenelse(cond, a, b)`, `and(...)`, `or(...)`. |
| `mod(a, b)` | усечение к нулю (как C/PHP `fmod`: знак результата совпадает со знаком делимого `a`); `b == 0` -> `DivisionByZero`. |
| `round(x, d)` | `d` обязан быть целым в `0..=5` (иначе `GradeError.InvalidFormula`); округление half-away-from-zero. |
| Деление на `0` | Литеральное `/ 0` проходит синтаксический `validate_formula`, но в `eval_item_formula` возвращает `GradeError.DivisionByZero` (при `regrade_course` целевой элемент получает `.None`, без паники и без порчи соседних элементов). |
| Лимиты безопасности | Макс. глубина рекурсии `32`, макс. узлов/токенов `256` (превышение -> `GradeError.InvalidFormula`). |

## Архитектура треков (`src/grades/` — `W9-A → W9-B → W9-C`)

### Трек `W9-A` (`src/grades/**`, `tests/grades/**`, `namespace lms.grades`)

| Файл | Ответственность |
|---|---|
| `src/grades/types.blood` | `ScaledNum` (`GRADE_SCALE = 100000i64`, `MAX_ABS_GRADE_MICROS5 = 9_999_999_999i64`, `mul_div_round_half_away` на `(hi: u64, lo: u64)` без `i128`, защита `std.i64.MIN`, `parse_scaled`/`format_scaled`), перечисления `GradeError` (вкл. `Overflow`, `DivisionByZero`, `InvalidFormula`, `FormulaCycle`, `UnknownFormulaRef`, `GradeLocked`, `InvalidGradingDefinition`, `ScaleInUse`, `NotOverridable`, `SelfRatingForbidden`, `SiteCourseForbidden`, `CourseDeletionInProgress`), `GradeType`, `ItemType`, `AggregationType` (все 9), `DisplayType`, `AggregationStatus`, `HistoryAction` (`Insert=1`, `Update=2`, `Delete=3`), `RatingAggregate` (`None=0`, `Average=1`, `Count=2`, `Maximum=3`, `Minimum=4`, `Sum=5`), `GradingMethod`, `GradingStatus`, `ExportFormat`, `ImportFormat`, `ReportKind`, структуры сущностей и `GradeStore` (`unlimited_grades: bool`, `max_coef: i64 = 10`, `override_cat_enabled: bool = true`) + константы 20+4 capabilities и 10 event `EventKey`. |
| `src/grades/scales_items.blood` | `Scale` (`course_id=0` и курсовые, запрет удаления/сжатия используемой шкалы `ScaleInUse`), `GradeOutcome` + `grade_outcomes_modules` (`MDL-88881`: outcome без шкалы, `add_outcome_to_module`, `remove_outcome_from_module`, `get_outcomes_in_module`, `get_used_outcomes_in_course`), `GradeCategory` (иерархия, циклы, взаимное исключение `keephigh`/`droplow`), `GradeItem` (`grademin <= grademax`, `SITEID=1`/`deletioninprogress` отказ, уникальность `idnumber`, `is_overridable_item`, `lock`/`locktime`, `hidden` по формуле `grade_grade.php:631`), `GradeLetter` (`course -> category -> system`, дефолт Moodle), `register_grade_capabilities`. |
| `src/grades/formula_calc.blood` | Безопасный детерминированный `mathslib` парсер/вычислитель строго по таблице выше (без `i128`/float, циклы, `if` + сравнения, `mod`, `power`, `round`, `div0` -> `.None` при пересчёте). |
| `src/grades/aggregation.blood` | `update_raw_grade`, `update_final_grade`, `clear_override`, `delete_grade` (пишет `HistoryAction.Delete`), `set_grade_lock`, `set_item_lock` (сброс истёкшего `locktime = 0` при разблокировке), `regrade_course` / `regrade_item`: все 9 агрегаций, `can_apply_limit_rules`, tie-breaking `droplow`/`Mode`, `extra credit`, `auto_update_max`, `bounded_grade` (с `unlimited_grades`/`max_coef` и `Scale` `v+0.00001`), `format_grade_value` (с клампингом `%` для `Letter`). |
| `src/grades/penalties_ratings.blood` | `gradepenalty_duedate` (точно по секции 6 выше: `module -> course -> system`, `first diff <= overdueby / else last`, `rawgrade > grademin && finalgrade > grademin`, `max(grademin, rawgrade - deductedmark)` до `multfactor`/`plusfactor`, `clear_duedate_penalty`). `rating`: `RatingAggregate` (все 6 включая `None=0`), **upsert** по `(context_id, component, ratingarea, item_id, user_id)`, запрет self-rating без `moodle/rating:rate` / привилегии; при `locked` целевом `grade_item` — **атомарный отказ `GradeError.GradeLocked` без записи `rating`**; при `overridden > 0` — `rating` сохраняется, `rawgrade` обновляется, ручной `finalgrade` не перезаписывается. |
| `src/grades/grading_forms.blood` | `grading_areas`, `grading_definitions` (`Draft -> Ready`), `grading_instances` (`InProgress`/`Incomplete`/`Complete`/`NeedsUpdate`), `gradingform_rubric` (**обе ветки Moodle `rubric/lib.php:905-934`**: `lockzeropoints == true` -> `max(mingrade, curscore / maxscore * maxgrade)` с гардом `maxscore <= 0` -> `InvalidGradingDefinition`; `lockzeropoints == false` -> `(curscore - minscore)/(maxscore - minscore)*(maxgrade - mingrade) + mingrade`; `allow_grade_decimals`; `maxscore <= minscore` -> `InvalidGradingDefinition`), `gradingform_guide` (`maxscore <= minscore` -> `InvalidGradingDefinition`, `allow_grade_decimals`, частые комментарии `gradingform_guide_comments`), `complete_grading_instance` (проверяет `locked` до мутации, учитывает `overridden`, пересчитывает итоги). |
| `src/grades/io_reports.blood` | `gradeimport` (`csv`, `direct` [прямой вставной TSV/CSV текст без файла, 0 upstream-тестов], `xml`): staging `grade_import_values` (`importcode`), валидация, **идемпотентный `commit_import`** (повтор по тому же `importcode` возвращает `already_committed` без двойной истории/мутации), **`locked` всегда пропускается даже при `override_existing == true`**, `importonlyfeedback`, `override_existing` влияет на `overridden > 0` и `is_overridable_item`. `gradeexport` (`txt`/CSV, `xml`, `ods`, `xls`): раздельная проверка `gradeexport/*:view` vs `gradeexport/*:publish`, **formula-injection экранирование `'` только для текстовых ячеек (вкл. ведущие пробелы перед `= + - @ \t \r`), не портя отрицательные числовые оценки `-5.00000`**, подавление `hidden` для не-менеджеров, обновление `grade_grades.exported = now` **без изменения `finalgrade`/`timemodified` и без отказа на `locked`/`overridden`**, `EventBus.dispatch` с `EventKey { kind: "event-class", name: "grade_exported", source }`. Все 7 `gradereport`: `grader`, `user` (строгая изоляция чужих оценок, `course.showgrades`, `hidden`), `overview` (`SITEID`/`deletioninprogress`/скрытые курсы), `singleview` (пропуск `locked`), `history`, `outcomes` (вкл. `MDL-88881`, 0 upstream-тестов), `summary` (распределение и `gradepass`, 0 upstream-тестов, без события `grade_report_viewed`); `grade_report_viewed` ровно для 6 плагинов Moodle. |
| `tests/grades/grades_tests.blood` | Полный набор unit- и контрактных тестов RED → GREEN: `ScaledNum` (`mul_div_round_half_away` против `i64.MIN`, переполнения `>30370`, half-away-from-zero, `None` vs `0`), все 9 агрегаций + `keephigh`/`droplow` tie-break + `Mode` tie-break + `extra credit` + `auto_update_max`, `mathslib` (таблица всех 8 правил), `locked`/`locktime`/разблокировка со сбросом `locktime`, `is_overridable_item` (`Manual` vs `Mod`/`Category`/`Course`), `scale` (`v+0.00001`, `ScaleInUse`), `grade_outcomes_modules` (`MDL-88881`), `gradepenalty_duedate`, `rating` (upsert, `None`, атомарность при `locked`), `rubric` (`lockzeropoints` `true`/`false`, `maxscore <= 0`, `maxscore <= minscore`, `allow_grade_decimals`) & `guide`, `gradeimport` (`csv`/`direct`/`xml`, повтор `importcode`, пропуск `locked`), `gradeexport` (отрицательные числа без `'`, текстовый `=SUM(A1)` с `'`, `exported` не меняет `finalgrade`/`timemodified`, 4 `grade_exported`), все 7 `gradereport` (вкл. `outcomes`/`summary` с 0 upstream-тестов), ACL и `SITEID`/`deletioninprogress`/`course.showgrades`. |

### Трек `W9-B` (`src/ui/grades_view.blood`, `tests/ui/grades_ui_tests.blood`, `namespace lms.ui.grades`)

- Чистый нативный `pkg/ui` MVU-экран (`draw` + `on` под `ui.Scene.input_with`) со стабильным корневым контейнером `wf_w9_root` (`a11y_role: region`) и 12 ключами действий `wf_w9_*` из [07-grades-and-rubrics.md](domain/workflows/07-grades-and-rubrics.md).
- Структура `GradesUiPerms` (включая `course_showgrades`, `is_enrolled_in_course`, `is_gradable_item`, `is_overridable_item`, `is_selected_grade_visible`; 0 `bool_param_flag`, 0 lint warnings).
- Сценарии: (1) проверка работы преподавателем (`Admin` / владелец `Teacher`), (2) просмотр собственной оценки студентом (`Student`, только если `is_enrolled_in_course && course.showgrades == true` и скрытие `(hidden == 1 || (hidden > 1 && now < hidden))`).
- `DoubleActivateGuard` с безусловным сбросом `in_flight = false`; сброс `subject_user_id = actor_id` при `set_actor` для ролей без `can_grade` (включая не-владельца `Teacher`).
- Headless Level 1 тесты (`ui.Scene.open`, `ui.FakeShell`, `ui.OutlineText`): полная матрица `UI_ACTIONS` (вкл. `item_locked && !grade_locked`, `!is_gradable_item`, `Overridden`, незаписанный `Student`, `course.showgrades == false`, `hidden_until`), `DoubleActivateGuard` + сброс `in_flight` после ошибки, `empty`/`error`/`SITEID`/`DeletionPending`, RTL/motion (`Reduced`/`Instant`), клавиатура `Tab`/`Shift+Tab`/фокус/`a11y`, `d2 == d1` на redraw, RED → GREEN.

### Трек `W9-C` (`src/dst/grades_sim.blood`, `tests/dst/grades_sim_tests.blood`)

- Нативный Grades/UI DST поверх **реальных** `lms.grades.*`, `lms.ui.grades.*`, `ui.Scene.open`, `lms.courses.CourseStore`, `lms.auth.UserStore`, `lms.auth.RbacStore`, `lms.enrol.EnrolStore` (без копирования SUT).
- Канонический JSONL **`w9-jsonl-1`** (`std.json.Writer`, отсортированные ключи, без wall-clock и адресов памяти, структура строго по образцу `src/dst/enrol_sim.blood`):
  - `header`: `actor_budget: 4`, `blood_version: "0.0.28"`, `fixture_hash`, `fonts: "outline-deterministic-v1"`, `format_version: "w9-jsonl-1"`, `locale`, `moodle_version: "2026100502.02"`, `motion`, `profile: "grades-ui"`, `record: "header"`, `revision`, `scale`, `scenario: "w9-grades-ui-dst"`, `seed`, `step_budget: 64`, `theme`, `viewport_h`, `viewport_w`.
  - `step`: `a11y_name`, `a11y_role`, `action`, `action_enabled`, `action_visible`, `actor`, `delivery_order`, `fault` (строковый маркер из 7 либо `"none"`), `focus_after`, `focus_before`, `input` (`{key, msg, role}`), `input_kind`, `invariants` (`{empty_and_rounding_exact: bool, history_and_rubric_consistent: bool, import_export_safe_and_consistent: bool, locked_grades_immutable: bool, overrides_preserved_on_regrade: bool, role_hidden_and_ui_actions_enforced: bool, total_matches_reference: bool}`), `key_path`, `observed`, `record: "step"`, `state` (`{course_total, graded_count, history_count, locked_count, overridden_count, status}`), `step`, `vtime`.
  - `summary`: `expected`, `faults_hit` (7 маркеров ниже), `first_divergence`, `observed`, `record: "summary"`, `replay_cmd: "DST_MODE=w9 DST_SEED=<seed> ./scripts/dst"`, `seed`, `state_digest`, `status` (`"PASS" | "FAIL"`), `steps`, `vtime`.
- **7 обязательных `faults_hit` маркеров:**
  1. `regrade_during_manual_edit`
  2. `locked_grade_mutation_blocked`
  3. `override_preserved_on_regrade`
  4. `empty_vs_zero_and_rounding_edge`
  5. `formula_cycle_or_divzero_rejected`
  6. `penalty_or_rubric_push_blocked`
  7. `unauthorized_or_hidden_leak_blocked`
- **7 именованных шаговых инвариантов (`step.invariants`):**
  1. `locked_grades_immutable`
  2. `overrides_preserved_on_regrade`
  3. `total_matches_reference` (с независимой реализацией эталонного расчёта, не вызывающей внутренние агрегаторы SUT!)
  4. `empty_and_rounding_exact`
  5. `history_and_rubric_consistent`
  6. `import_export_safe_and_consistent` (включая `gradeimport_direct`, `gradereport_outcomes` с `MDL-88881`, `gradereport_summary`, отрицательные числа CSV без `'` и текстовый formula injection с `'`)
  7. `role_hidden_and_ui_actions_enforced` (включая `course.showgrades == false`, незаписанного `Student` и `hidden_until`)
- Проверка teeth: в `tests/dst/grades_sim_tests.blood` все 7 инвариантов доказываются **реальной порчей состояния/оценки/формулы/экспорта/роли** (без простого флипа булевых флагов).
- 100-seed sweep (`seed 1..100` × 2 прогона) → 100 побайтно идентичных пар и ≥90 уникальных дайджестов; эталон `docs/evidence/w9-replay.tsv` (`seed\tdigest`) фиксируется координатором после `DA_GATE PASS`.

## Out of scope (явный перенос; `docs/migration/coverage.tsv` остаётся `blocked`)

- **29 external services W9** (`core_grades_*`, `core_grading_*`, `core_rating_*`, `gradereport_*`, `gradingform_*`) — **W12** (по контракту внешних функций), включая проверку service-layer ACL для 8 низкоуровневых capabilities (`gradeimport/csv:view`, `gradeimport/direct:view`, `gradeimport/xml:view`, `gradeimport/xml:publish`, `gradepenalty/duedate:manage`, `moodle/rating:view`, `moodle/rating:viewany`, `moodle/rating:viewall`) и `apply_singleview_updates` (`gradereport/singleview:view`, на уровне `view_report` уже проверяется в W9).
- **Схемный DDL и живые SQL-прогоны 7 плагинных таблиц W9** (`gradepenalty_duedate_rule`, `gradingform_guide_*`, `gradingform_rubric_*`) и таблиц ядра (`grade_*`, `scale`, `rating`, `grading_*`), **20 плагинных + 4 core capabilities в реальной БД Moodle**, **upstream PHPUnit/Behat тесты W9**, реальные бинарные контейнеры `.xlsx`/`.ods` (в W9 формируются детерминированные XML/SpreadsheetML/ODF-content сериализаторы), интеграция с конкретными учебными модулями (`assign`, `quiz`, `workshop`, `forum`) — **W13–W14 / W17–W18**.
- Реальные устройства UI (Desktop/Web/iOS/Android) — за пределами headless `pkg/ui`.

## Порядок треков (строго последовательно `W9-A → W9-B → W9-C`)

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `main.blood`, `scripts/check`, `docs/WAVE9_PLAN.md`, `docs/CORE_PLAN.md`, `docs/MIGRATION.md`, `docs/domain/workflows/07-grades-and-rubrics.md`, `docs/evidence/w9-replay.tsv`, `DEVLOG.md`, `RISK_REGISTER.md` | Декларативный workflow `07-grades-and-rubrics.md`, интеграция `DST_MODE=w9` / `w9-sweep` в `main.blood`, сверка `docs/evidence/w9-replay.tsv` в `scripts/check`, полная регрессия W1–W9, архивация, коммиты. |
| W9-A | `src/grades/**`, `tests/grades/**` | Реализовать `lms.grades` (все 7 файлов исходников + `tests/grades/grades_tests.blood`, RED → GREEN, `blood test --replay bt1_...`). Не трогать остальные `src/*`. |
| W9-B | `src/ui/grades_view.blood`, `tests/ui/grades_ui_tests.blood` | После W9-A реализовать нативный `pkg/ui` MVU-экран `lms.ui.grades` (`wf_w9_root` + 12 `wf_w9_*`, `GradesUiPerms`) + headless Level 1 тесты (RED → GREEN). Не трогать остальные `src/ui/*`. |
| W9-C | `src/dst/grades_sim.blood`, `tests/dst/grades_sim_tests.blood` | После W9-B реализовать нативный Grades/UI DST W9 (`w9-jsonl-1`, 7 fault-маркеров, 7 инвариантов с реальной порчей состояния, 100-seed sweep) + RED → GREEN с `blood test --replay bt1_...`. Не трогать остальные `src/dst/*`. |

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint` 0 warnings, `blood test --engine native` с `awk` `executed>0 && passed==executed && failed=0 && skipped=0 && refused=0`, `blood build -o build/dst`), сверка всех 10 эталонов DST W1–W9, проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Доменные и headless UI тесты (`tests/grades/**`, `tests/ui/grades_ui_tests.blood`):** RED → GREEN для всех требований W9-A и W9-B.
3. **Нативный DST W9 (`tests/dst/grades_sim_tests.blood`):** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением JSONL и ≥90 уникальными дайджестами, все 7 `faults_hit`, 7 инвариантов, реальный `RED → GREEN` и `blood test --replay <TOKEN>`.
4. **Независимый `DA_GATE` (`Gemini Helium (High)`, отдельная сессия):** проверка реализации, тестов, `git diff`, локальных ссылок, DST и `RED → GREEN`; все замечания (включая `LOW`, Rule 2) закрываются до чистого `PASS` либо фиксируются как обоснованный follow-up.

## План исправлений (`FIX_PLAN`, `revise_count: 2`)

Устраняем все `3 HIGH`, `6 MEDIUM` и `5 LOW` замечания первого `DA_GATE` (`Gemini Helium (High)`):

1. **`H1` (`src/grades/io_reports.blood`):** разделить `.Grader` и `.Singleview` в `view_report`; проверять `CAP_REPORT_SINGLEVIEW_VIEW` для `.Singleview` (+ двусторонние тесты).
2. **`H2` (`src/grades/aggregation.blood`):** топологический порядок вычисления вычисляемых элементов и категорий в `regrade_course` (post-order по ссылкам формул и членству в категориях) + тесты обратной нумерации ID и категории с вычисляемым ребёнком.
3. **`H3` (`src/grades/io_reports.blood`):** запретить смешивание `course_id` под одним `importcode` в `stage_import_rows`; сделать `commit_import` атомарным (предвалидация/промежуточная копия перед записью `grades`, `history`, `committed_imports`).
4. **`M4` (`src/grades/penalties_ratings.blood`):** проверять `CAP_RATING_RATE` в `add_rating` и для чужих записей (сохранив отказ self-rating); предварительно вычислять и валидировать перспективный агрегат + `check_storable_grade_range` + `compute_adjusted_final` до записи в `store.ratings`.
5. **`M5` (`src/grades/grading_forms.blood`):** отклонять дубликаты `criterion_id` через `Set<i64>` в `score_rubric_fillings` и `score_guide_fillings`; проверять `inst.item_id == gid` при `.Some(gid)` в `complete_grading_instance`; фиксировать `GradingStatus.Complete` только после успешных `update_raw_grade` и `regrade_course` (с откатом при ошибке).
6. **`M6` (`src/grades/aggregation.blood`):** пропускать пересчёт `grademax`/`grademin` в `apply_auto_update_max`, если `is_locked_at(cat_item.locked, cat_item.locktime, now)`.
7. **`M7` (`src/grades/aggregation.blood`, `src/grades/penalties_ratings.blood`):** заменить unchecked `i64` сложение/вычитание на `std.i64.checked_add`/`checked_sub` с возвратом `GradeError.Overflow`.
8. **`M8` (`src/dst/grades_sim.blood`, `tests/dst/grades_sim_tests.blood`):** читать реальный `actual_m` из `s.ui.store.get_grade(m2_item.id, s2)` на стр. 2517 вместо хардкода `100`; переписать teeth #4 и #5 на реальную порчу `s.ui.store` / `store.history` / реального расчёта рубрики.
9. **`M9` (`src/ui/grades_view.blood`):** очищать pending/rubric/import/draft/breakdown поля в `select_course` и `set_actor`; очищать `last_import_result` и `last_own_grade_summary` в ветке недоступного курса `sync_from_store`; проверять `inst.target_user_id == subj && inst.item_id == item.id` перед `.RubricApply`.
10. **`L10` (`src/grades/scales_items.blood`):** отклонять cross-course `scale_id`/`outcome_id` в `create_grade_item`, вызывать `validate_item_formula` при непустом `calculation`, обновлять `depth`/`path` потомков в `update_category`.
11. **`L11` (`src/grades/io_reports.blood`):** проверять `req.context_id == enrol.get_course_context(req.course_id)` в `view_report`; отклонять пустые (header-only) входы в `stage_import_direct` и корректно парсить закавыченные CSV-поля; сделать `apply_singleview_updates` атомарным и проверить ACL (оставшиеся низкоуровневые capabilities `import/*`, `gradepenalty/duedate:manage`, `moodle/rating:view*` явно документируются для сервисного слоя W12 либо проверяются где передан `rbac`).
12. **`L12` (`src/dst/grades_sim.blood`):** добавить в живые `ref_cat_checks` проверку второй агрегации (например, `Sum` / `WeightedMean` в дополнение к `Mean`).
13. **`L13` (`docs/WAVE9_PLAN.md`):** обновлены `Status` и базовая ревизия `0917f63`.
14. **`L14` (`src/ui/grades_view.blood`):** вызывать `s.sync_from_store()` перед возвратом, если основная мутация удалась, а `safe_regrade_after_mutation` завершился ошибкой.
