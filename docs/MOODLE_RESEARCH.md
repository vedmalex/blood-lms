# Исследование Moodle 5.3: пользовательские потоки и контракты

## Объект исследования и границы выводов

Исследована [ревизия Moodle 5.3.2+ от 15 декабря 2026 года](https://github.com/moodle/moodle/tree/e1db652ad257c0343e3fbb2c16c70629f91a551c) с версией 2026100502.02. Пути ниже даны относительно public/, если не указан корень репозитория. Это статический анализ исходников. Конфигурация конкретной установки и сторонние расширения требуют отдельной проверки. См. [план и критерии паритета](CORE_PLAN.md).

Moodle — PHP-приложение с общим ядром, большим набором core-компонентов и устанавливаемыми плагинами. Публичный web-путь обычно начинается в корневом PHP entrypoint (`login/index.php`, `course/view.php`, `enrol/index.php`), который загружает `config.php`; тот поднимает runtime через `lib/setup.php`. Прикладные файлы используют глобальные сервисы и состояние (`$DB`, `$USER`, `$CFG`, `$PAGE`, `$OUTPUT`), но критические правила доступа централизованы в core-функциях и плагинных API. Структурная совместимость одной только основной схемы не покрывает собственные таблицы, настройки, capabilities, события, задачи, файлы и web services плагинов.

## Пути пользователя

### Вход и обнаружение курса

1. `login/index.php` проводит вход, устанавливает сессию и возвращает пользователя на сохранённый путь. Способ аутентификации делегируется auth-плагину: каталог `auth/`, общие функции в `lib/authlib.php`, конфигурация/доступности в `admin/settings.php` и `auth/*/settings.php`. Следовательно, «войти по паролю» не универсальный контракт: LDAP/OIDC/SAML и иные реализации принадлежат конкретным плагинам.
2. После входа навигация и список курсов доступны через `my/index.php`, `my/courses.php`, `course/index.php` и `course/renderer.php`. Список не равен списку строк `user_enrolments`: видимость курса, возможности пользователя, активность enrol и предпочтения/фильтры могут менять выдачу.
3. `course/view.php` загружает курс по `id`, `shortname` или `idnumber`, создаёт `context_course`, вызывает `require_login($course)`, запускает hook `before_course_viewed`, после чего собирает layout и секции. Это значит, что наличие учётной записи или даже факта исторической записи не даёт автоматически права открыть страницу курса.
4. Материал курса обычно является activity module: `course/modedit.php`, `course/lib.php`, `course/format/*`, `mod/<name>/*`. Контент/состояние принадлежат модулю; core course управляет размещением, контекстом, секциями, доступом и навигацией, а не формой данных каждого activity.
5. Оценивание, завершение, группы и уведомления — отдельные подсистемы: `grade/`, `completion/`, `group/`, `message/`. Доступ к курсу влияет на эти подсистемы, но не сводится к одному «membership» полю.

### Присоединение к курсу

1. Курсная страница enrolment — `enrol/index.php?id=<courseid>`. Код требует вход, загружает курс и его контекст, отклоняет front page, проверяет скрытость и недоступную категорию, запрещает enrol во время login-as. Он получает только enabled plugin classes (`enrol_get_plugins(true)`) и enabled instances (`enrol_get_instances($course->id, true)`), вызывает для каждой `enrol_page_hook($instance)` и рендерит widgets через `core_course_renderer::enrolment_options()`.
2. Уже активный участник перенаправляется в курс. Для inactive/existing row поведение зависит от конкретного enrol plugin: self enrolment в `enrol/self/lib.php::can_self_enrol()` отдельно проверяет существующую запись именно `(userid, enrolid)` и отказывает повторной записи через эту instance.
3. `enrol/self/lib.php::is_self_enrol_available()` проверяет enabled status, `enrolstartdate`/`enrolenddate`, разрешение новых записей, уже имеющуюся пару, опциональный `customint3` max, и cohort restriction (`customint5`). Вместимость здесь — конкретное правило self plugin, а не обязательный инвариант ядра enrolment.
4. Self enrol без пароля добавляет ссылку с `action=enrol` и `sesskey`; при POST-пути подтверждённая session key защищает изменение. С паролем `enrol_page_hook()` подключает `enrol_self/enrol_page` AMD и форму `enrol_self\\form\\enrol_form`. В `enrol_self()` plugin повторно проверяет пароль, рассчитывает Unix `timestart`/`timeend`, вызывает общий `$this->enrol_user(...)`, показывает success notification и при включённой настройке может добавить пользователя в группу, если ключ группы совпал.
5. Учитель/администратор использует `enrol/instances.php`, `enrol/editinstance.php`, `enrol/manual/manage.php`, `enrol/manual/lib.php` и формы `enrol/users_forms.php`. Manual plugin проверяет capabilities (`moodle/course:enrolconfig`, `enrol/manual:config`, `enrol/manual:enrol`/`unenrol`) и в `can_add_instance()` запрещает вторую manual instance на тот же курс; это ограничение плагина, не глобальная кардинальность всех enrol-плагинов.
6. Курс может иметь несколько enrol instances, включая разные типы и несколько пользовательских способов участия. `user_enrolments` уникален по `(enrolid, userid)`, а не по `(courseid, userid)`. Одна пара пользователь-курс может поэтому соответствовать нескольким строкам по разным instances.

### Роль и последующий доступ

Enrolment и role assignment — связанные, но самостоятельные понятия. В `lib/enrollib.php::enrol_plugin::enrol_user()` при новом участии сначала вставляется `user_enrolments`, затем срабатывает event `user_enrolment_created`, core course-category cache hook и `core_enrol\\hook\\after_user_enrolled`; после этого при заданном `roleid` выполняется `role_assign()`. При `roles_protected()` назначение привязывается к компоненту `enrol_<name>` и instance itemid, иначе роль назначается обычным course-context assignment. В конце может восстановиться grade history и сброситься текущий enrolment cache.

Проверка доступа в `lib/enrollib.php::is_enrolled()` различает режимы. С `onlyactive=true` рассматриваются активные строки пользователя в enabled instances (status instance и строки участия) с временными границами; текущий пользователь может получить кэшированный положительный ответ. С `onlyactive=false` функция прямо допускает любую существующую enrol row, в том числе устаревшую, inactive или принадлежащую disabled instance. Комментарий и SQL делают это различие явным. Для проверки конкретной возможности дополнительно учитывается capability (`withcapability`). Для авторизации API нельзя подменять «есть строка» на «может сейчас действовать».

## Данные и смысл enrolment

Основная схема объявлена в XMLDB-файле `lib/db/install.xml`:

- `enrol`: instance плагина (`id`, `enrol`, `courseid`, `status`, `sortorder`, name, период и набор plugin-defined `custom*` полей). Комментарий таблицы прямо говорит, что custom fields имеют значение, определённое плагином; ядро не должно интерпретировать их. Плагину с более сложной моделью предложена отдельная связанная таблица.
- `user_enrolments`: строка участия с `enrolid`, `userid`, отдельным status, `timestart`, `timeend`, `modifierid`, временными полями. Индекс `enrolid-userid` уникальный.
- `role_assignments`: назначения роли в контексте; определение начинается около строки 1304 того же XMLDB файла. Role assignment имеет собственный context/component/itemid смысл и не является дублем `user_enrolments`.

В Moodle различаются как минимум: plugin type (`self`, `manual`, `cohort`…), instance данного типа (`enrol.id`), user-enrolment association (`user_enrolments.id`), status instance, status association, start/end timestamps, course-level aggregate «активен хотя бы одним способом», и course-context capabilities. В API/модели blood-lms эти измерения нужно сохранять раздельно, иначе теряются повторные enrol methods, inactive rows и источник права.

Пример SQL-семантики из core: `is_enrolled(..., onlyactive: false)` соединяет `user_enrolments ue` с `enrol e ON e.id = ue.enrolid AND e.courseid = :courseid`; активная проверка `enrol_get_enrolment_end()` дополнительно требует `ue.status = ENROL_USER_ACTIVE`, `e.status = ENROL_INSTANCE_ENABLED`, `user.deleted = 0`, и рассчитывает интервалы среди всех активных matches. `get_enrolled_sql()` предупреждает, что несколько enrolments одного пользователя могут размножить строки, поэтому downstream запрос может требовать `SELECT DISTINCT`.

## Плагинная архитектура и границы

### Установка и discovery

Плагины расположены по компоненту и соглашению каталогов (`enrol/self`, `enrol/manual`, `auth/ldap` и т. п.). Общий каталог компонентов, autoloading и версионирование управляются core; metadata и upgrade API обычно лежат в `version.php`, `db/install.xml`, `db/install.php`, `db/upgrade.php`. Типовые локальные контракты расширяются файлами `db/access.php` (capabilities), `db/services.php` (web service declarations), `db/tasks.php`, `db/hooks.php`, `db/events.php`, `settings.php`, `lang/<lang>/<component>.php`, `classes/` и `lib.php`. Не всякий plugin имеет все эти файлы, но их наличие — часть устанавливаемого surface.

Для enrol core-функции в `lib/enrollib.php` обнаруживают `enrol_<name>_plugin` в `enrol/<name>/lib.php`; `enrol_get_plugins(true)` соблюдает системный порядок `$CFG->enrol_plugins_enabled`. `enrol_get_instances($courseid, true)` фильтрует одновременно instance status, системный plugin enable-list и отсутствие `lib.php`. Получить instance в БД ещё не значит, что его plugin можно исполнить.

### Enrol plugin API

`lib/enrollib.php::enrol_plugin` — общий base class с default methods и ключевыми операциями `enrol_user`, `update_user_enrol`, `unenrol_user`; плагины дополняют это eligibility, UI hook, settings, sync, expiration и поведением удаления. Примеры реализации — `enrol/self/lib.php`, `enrol/manual/lib.php`, `enrol/cohort/lib.php`, `enrol/database/lib.php`. Plugin instance хранит `enrol` как тип, а строки участия ссылаются на конкретный instance ID.

В `enrol_user()` проверяется, что `$instance->enrol` соответствует plugin type и что это не front page. Код ищет exact pair и обновляет существующую строку только при изменившихся временах/status; иначе вставляет строку. Это идемпотентность на прикладном уровне, подкреплённая unique index. Далее идут перечисленные event/hook/role/grade/cache эффекты. Метод возвращает `void`: вызывающая сторона не получает богатый итоговый enum; ошибка может идти через exception/DB, а success виден в persisted state и side effects.

`unenrol_user()` сначала отправляет `before_user_enrolment_removed`, снимает группы, связанные именно с `component='enrol_'.$name` и `itemid=$instance->id`, снимает связанные роли, удаляет одну enrol row, затем проверяет, остались ли у пользователя иные rows этого курса. Если это последняя запись курса, core удаляет оставшиеся course roles, group memberships, оценки (`grade_user_unenrol`) и `user_lastaccess`, после чего выдаёт `user_enrolment_deleted`. Поэтому «удалить один способ участия» и «полностью убрать пользователя с курса» имеют существенно разные побочные эффекты.

## Интеграционные контракты

- **Capability/access:** `has_capability()` работает в `context_course`/другом context; plugin declarations находятся в `enrol/<plugin>/db/access.php`. Контракт — проверять capability на сервере для операции, а не считать UI-сокрытие кнопки защитой.
- **Events и hooks:** core events в `lib/classes/event/`; enrol события создаются в `lib/enrollib.php`. Typed hook classes находятся под `enrol/classes/hook/` и core hook infrastructure в `lib/classes/hook/`. Event observers и hooks могут выполнять внешние действия; их порядок важен.
- **External services:** plugin объявляет доступные функции в `enrol/self/db/services.php` и `enrol/manual/db/services.php`, а параметры/валидацию/реализацию — в `enrol/self/externallib.php`, `enrol/manual/externallib.php`. Например, `enrol_self_enrol_user` — write method для текущего пользователя в official mobile service; `enrol_manual_enrol_users` и `enrol_manual_unenrol_users` — write methods с capability requirements. Core read/write surface также включает `enrol/externallib.php` (`get_enrolled_users`, `unenrol_user_enrolment`). Наличие PHP метода само по себе не публикует его как web service: нужен service declaration и разрешение в конфигурации сервиса.
- **Scheduled/background work:** `db/tasks.php` объявляет задачи, реализация использует `classes/task/` или plugin class. `enrol/self/lib.php` реализует `cron()`/`process_expirations()`; сроки, уведомления и автоматическое снятие записи могут измениться не в интерактивном запросе. `enrol_check_plugins()` в `lib/enrollib.php` вызывает `sync_user_enrolments($user)` для enabled plugins и имеет интервалный контроль.
- **Storage/files:** core использует DML `$DB` и XMLDB schema abstraction; не следует выводить требуемый SQL dialect из этого checkout. Файлы проходят через `files/` и file API, а не произвольное локальное хранение. Plugin-specific tables и конфигурации требуют собственных install/upgrade/privacy contracts.
- **Messages/notifications:** self plugin может отправлять welcome message (`customint4`/settings) и success notification; другие plugins могут также выполнять внешнюю синхронизацию или рассылку. Повторный вызов должен учитывать idempotency этих эффектов.

## Побочные эффекты и сбои на границе записи

1. **Создание:** DB row может появиться раньше event, hook, role assignment, восстановленных оценок или уведомления. Само тело `enrol_user()` не оборачивает всю эту цепочку в один явно видимый transaction block. Значит нельзя обещать сквозную атомарность по одному методу: надо установить реальные transaction boundaries вызывающего пути, а интеграции делать устойчивыми к повтору/частичному завершению.
2. **Обновление:** существующая пара меняется только при разнице параметров; `update_user_enrol()` генерирует отдельные status/time events (см. остальную реализацию в `lib/enrollib.php`). Переход inactive/active не эквивалентен вставке/удалению.
3. **Снятие:** удаление одного instance linkage может оставить другого пользователя активным по другой instance; final cleanup запускается только когда не осталось ни одной user-enrolment row этого course. Очистка grades/groups/lastaccess может быть разрушительной для возвращения студента и должна воспроизводиться точно.
4. **Кэш/права:** positive enrol cache текущего пользователя сбрасывается при enrol; другие caches/categories обновляются отдельными путями. Устаревший cache способен дать неверное решение доступа, если новый дизайн не определит инвалидирование.
5. **Конкурентность:** self-plugin max проверяет count до вызова общего insert; сама проверка и insert в прочитанном коде не демонстрируют атомарный capacity reservation. При гонке на последний слот нельзя считать обычный count sufficient concurrency contract.
6. **Время:** строки хранят Unix timestamps и сравниваются с `time()`; период self enrolment строится как `start + enrolperiod`. Человекочитаемый текст формируется `userdate()`. Источник не делает календарный локальный datetime первичным ключом enrolment. DST и зоны отображения — отдельная продуктовая семантика поверх timestamp.
7. **Plugin disable/remove:** system plugin list и instance enabled status независимы. Disabled plugin/instance может оставить строки в БД, видимые `is_enrolled(..., onlyactive=false)`, но скрытые из обычного активного пути. Удаление кода плагина при сохранённых instance/rows требует политики восстановления/миграции; фильтр discovery не преобразует остаточные данные.

## Риски при переносе контрактов в другую LMS

- **Неправильная уникальность:** уникальность `user_id, course_id` уничтожит легальные параллельные способы участия; правильный enrol-level ключ из core — `(enrolid, userid)`.
- **Сведение enrollment и role:** запись может существовать при inactive/disabled/expired состоянии; роль назначается отдельно, иногда вручную или несколькими источниками. Один boolean теряет и историю, и разрешения.
- **Удаление не той сущности:** удаление одной enrol row не должно очистить данные, если осталась другая; final cleanup наоборот имеет конкретный список побочных эффектов.
- **Слепое «Moodle-compatible schema»:** XMLDB schema — лишь база. Plugin `custom*` columns, extra tables, type/version-specific upgrades, capabilities, service methods, events, jobs и semantics влияют на поведение. Полная совместимость должна быть профильно определена и проверена на конкретных версиях core/plugin/DB.
- **Прямой доступ к БД:** Moodle API ожидает event/hook/cache/role/file semantics. Простая вставка в `user_enrolments` не воспроизводит enrolment lifecycle.
- **Гонки:** повтор безопасен для exact pair благодаря uniqueness, но external hooks/messages могут дублироваться, а max count имеет race window.
- **Поведение UI как API:** enrol widgets скрываются по capabilities, plugin status, login/guest и course visibility. Это не заменяет серверные validation/access checks.
- **Текущий user и фоновые процессы:** cron/sync меняют state независимо от UI, поэтому любой кэш/проекция должен учитывать асинхронную синхронизацию и истечение.

## Другие пользовательские и системные потоки

### Создание и изменение курса

`course/edit.php` различает создание и редактирование по наличию id: для нового курса требует `moodle/course:create` в category context, для существующего — `moodle/course:update` в course context. При сохранении вызывает `create_course()` или `update_course()` из `course/lib.php`. Создание проверяет уникальность shortname/idnumber, даты и категорию; пишет course row, создаёт контекст, переносит summary editor и overview files из draft area, передаёт опции в course format, пересчитывает category sortorder/кэш, публикует `core\event\course_created` и `after_course_created` hook, затем заводит начальную секцию. Создатель при настройках сайта может быть зачислен через internal enrolment. Таким образом, курс не равен одной записи: настройки формата, контекст, files, секции, tags, enrol и события входят в жизненный цикл.

`course/editsection.php`, `course/modedit.php`, `course/modlib.php`, `course/lib.php` и `course/format/<format>/` продолжают редактирование. При удалении `course/delete.php` зовёт `delete_course()`; для activity и секций есть `course_delete_module()`/`course_delete_section()` из `course/lib.php`. Удаление должно делегировать модульным плагинам очистку их таблиц, files, grades, completion и событий, а не только удалять row курса.

### Файлы, draft и защищённая выдача

Редактор курса, activity и assignment сначала работает с user draft area: `lib/filelib.php::file_prepare_standard_editor()`, `file_prepare_draft_area()` и `file_postupdate_standard_editor()`/`file_postupdate_standard_filemanager()` подготавливают draft и затем переносят содержимое в целевой `(context, component, filearea, itemid)`. Файловая метаинформация проходит через `lib/filestorage/file_storage.php`, а бинарные данные управляются file system/content-hash слоем; `moodledata` не является публичным web-root.

Ссылка на файл обычно идёт через `pluginfile.php` → `file_pluginfile()` в `lib/filelib.php`; после разбора контекста/компонента запрос делегируется `<component>_pluginfile()`/старому module callback. Callback обязан проверить context, capability, состояние и правила выдачи перед `send_stored_file()`. `file.php`, `draftfile.php`, `files/` и `repository/` покрывают разные пользовательские surfaces. Прямой static URL в файловую папку пропустил бы access control, приватность и плагины-конвертеры.

### Assignment submission: сохранение и оценивание

Участник открывает `mod/assign/view.php`, который загружает instance и делегирует основную логику `mod/assign/locallib.php`. `assign::save_submission()` координирует subplugins; типы submission живут в `mod/assign/submission/{file,onlinetext,comments}`, feedback — в `mod/assign/feedback/{comments,file,editpdf,offline}`. Вложения проходят через draft/file API, текст — через editor format/filters. `mod/assign/db/services.php` объявляет `mod_assign_save_submission`; реализация `mod/assign/externallib.php` валидирует параметры и вызывает ту же `save_submission()` логику, что и web path.

Сохранённый draft не обязательно равен окончательной сдаче. Assignment отделяет сохранение от submit-for-grading/locking, сроки, late policy, reopen, grading workflow, feedback и уведомления. Проверка преподавателя в `mod/assign/grade.php` и `locallib.php` пишет оценку в общий gradebook через `grade_update()`/assignment grade APIs. Следовательно, submission, статус сдачи, grade, feedback file и event должны иметь согласованные privacy/backup/export правила и идемпотентность, но не один общий mutable blob.

### Quiz: attempt, вопрос и шаги ответа

`mod/quiz/view.php` показывает доступность и попытки; `mod/quiz/startattempt.php` проверяет правила доступа/количество попыток и создаёт attempt; `mod/quiz/attempt.php` отображает страницы; `mod/quiz/processattempt.php` принимает действия; `summary.php`/`processattempt.php` закрывают и отправляют попытку; `review.php` выдаёт разрешённый review. `mod/quiz/classes/quiz_attempt.php` координирует quiz attempt и question usage.

Engine под `question/engine/` хранит `question_usage_by_activity`, `question_attempt`, последовательности `question_attempt_step` и состояние поведения вопроса. `question_usage_by_activity::process_action()` делегирует конкретному question attempt, который обрабатывает answer/submit/finish с timestamp и поведением; вопросный банк и типы вопроса — `question/` и `question/type/<type>/`. Одна попытка содержит несколько question attempts и шагов, а не только итоговый балл. Ограничения времени, autosave, page navigation, randomization, penalties, reopen/review policy и результат grader должны переживать повторы HTTP и восстановление backup.

### Gradebook и completion

Модуль пишет grade items/grades через `lib/gradelib.php::grade_update()` и grade classes из `lib/grade/`; итоговые категории и ручные overrides управляются `grade/`, например `grade/report/user/` и страницами настройки категорий. Gradebook — агрегатор источников: grade item связан с component/module/instance/itemnumber и может быть обновлён повторно от source. Перезапись чужого item или потеря scale/hidden/locked/overridden semantics меняет итог.

Activity completion хранится отдельно от оценки и enrolment. UI-путь `course/completion.php` и `course/togglecompletion.php` опирается на `completion_info` из `lib/completionlib.php`; update state проверяет настройки курса, activity condition, capability и иногда grade/время. Course-level criteria, aggregation и completion records реализуются в `completion/` (`completion_criteria_*`, `completion_completion`). Оценка может инициировать recompute completion, а ручной override и automatic state update имеют различия. Удаление activity/course вызывает отдельную очистку; простое удаление completion row может сбить course-level state.

### Коммуникации и подписки

Личные сообщения/диалоги проходят через `message/index.php` и `message/classes/api.php`; `lib/messagelib.php::message_send()` маршрутизирует сообщение через активные processors и preferences, а notification providers живут в компонентных message contracts. Форум/обсуждения принадлежат `mod/forum/` и порождают события/notifications для подписчиков; `mod/forum/lib.php` и classes обработки сообщений управляют подпиской, read tracking, digest и возможностью отправки. Отправка может создать запись разговора, уведомление в нескольких каналах, email или push через processor; доставка и чтение — разные состояния. Повтор события не должен бесконтрольно дублировать внешнее сообщение.

### Фоновые задачи

В корне репозитория [admin/cli/cron.php](https://github.com/moodle/moodle/blob/e1db652ad257c0343e3fbb2c16c70629f91a551c/admin/cli/cron.php#L186) запускает `core\cron::run_main_process($keepalive)`. Веб-вход `admin/cron.php` передаёт 0. Обработчик в `lib/classes/cron.php` запускает задачи по расписанию и разовые задания. Плановые задачи объявлены в `db/tasks.php`. Для разовых действий запрос ставит задание в очередь. Логику блокировок и повторов проверять по `lib/classes/task/` и `lib/classes/cron.php`.

Фоновые задачи истекают enrolments, отправляют digest/reminders, чистят retention, генерируют analytics, выполняют backup и отложенные cleanup. Они могут менять состояние после UI-запроса, повторно запускаться после ошибок и исполняться конкурентно; task должна быть безопасной при retry, сериализовать конфликтующие записи и публиковать события/логи. Счётчик «cron прошёл» не доказывает, что каждая задача завершилась успешно.

### Отчёты и агрегаты

Отчётность распределена: course reports (`course/report.php`, `course/report/*`), общесистемные `report/<plugin>/`, отчёты gradebook (`grade/report/<name>/`), `report/progress/`, `report/participation/`, `report/log/` и Report builder под `reportbuilder/`/`lib/classes/reportbuilder/`. Модули объявляют datasource, filters, columns, actions и permissions; курс/контекст/группа/роль определяют доступные строки. Отчёт не обязательно является source of truth: он может объединять grade, completion, event logs, enrol и custom plugin tables, кэшироваться и применять privacy rules. Для полноты одинаково важны фильтры, pagination, сортировка, grouping и row-level capability.

### Backup и restore

Пользователь выбирает backup в `backup/backup.php` (course, section или activity; проверяются соответствующие `moodle/backup:*` capabilities). `backup_controller` в `backup/controller/backup_controller.class.php` строит staged plan, settings и tasks; Moodle 2 format serializers/plugins лежат в `backup/moodle2/`. Результат — пакет курса и связанных данных/files, а не SQL snapshot БД.

Restore в `backup/restore.php`/`backup/controller/restore_controller.class.php` сопоставляет структуру/идентификаторы, создаёт целевой курс/activity и вызывает restore plugins. Enrol, роли, user data, question bank, files, groups и grades могут включаться/исключаться раздельными settings; cross-site restore требует remapping контекстов и user IDs. Backup plugins имеют component-specific hooks/steps; собственные plugin tables без backup/restore реализации не переносятся надёжно. Проверка совместимости БД без теста backup/restore не покрывает импорт/экспорт.

### Privacy, экспорт и удаление данных

`privacy/classes/manager.php` координирует provider contracts: поиск контекстов пользователя, экспорт в writer, удаление для пользователя или userlist. Плагины декларируют metadata provider и реализуют `classes/privacy/provider.php` с нужными интерфейсами (`plugin_provider`, `request\plugin\provider`, userlist provider); core provider не может автоматически понять произвольные custom tables/files.

Админский workflow в `admin/tool/dataprivacy/` создаёт и обрабатывает access/export/erasure requests. `classes/api.php` ставит `process_data_request_task` (`classes/task/process_data_request_task.php`), который вызывает manager и агрегирует результат; retention/expired context задачи удаляют данные по политике. Privacy discovery и тесты находятся у каждого plugin в `tests/privacy/`. Пропущенный provider оставляет личные сведения за пределами экспорта/удаления; физическое удаление также может конфликтовать с оценочными/аудиторскими обязанностями и требует отдельных retention rules.

### Администрирование и установка плагинов

`admin/index.php` проверяет новый код/версии и запускает upgrade flow; `admin/settings.php` предоставляет settings navigation; экраны `admin/plugins.php`, `admin/modules.php`, `admin/enrol.php`, `admin/auth.php` включают/выключают типы плагинов. Версия и миграции каждого plugin — `version.php`, `db/upgrade.php`; при установке также регистрируются capabilities, events, tasks, services, message providers и таблицы. Admin UI не просто меняет флаг: обновление plugin может добавить/изменить schema, затем rebuild caches и discovery.

Upgrade path должен остановиться при несовместимых зависимостях или неуспешной миграции; «файлы новой версии разложены» не означает DB schema уже обновлена. Скрытый/отключённый plugin может оставить persisted data. Для импорта из Moodle нужно поддерживать и core upgrade level, и точные plugin versions/sequence, а не только имена столбцов.

### Analytics и insights

`analytics/classes/model.php` управляет model config/version, indicators, target, time splitting, evaluation, training и predict; интерфейсы источников лежат в `analytics/classes/`, core manager — `analytics/classes/manager.php`, а локальные/плагинные targets и indicators имеют собственные классы. Система формирует samples из course/user/activity/grade/completion данных, обучает predictor и записывает predictions/insights; пользовательские действия по insights ведутся через `analytics/classes/prediction_action.php` и UI в `analytics/`/`admin/tool/analytics/`.

Training/evaluation/prediction затратны и обычно идут через задачи; набор данных может включать персональные признаки. Результат зависит от времени/разделения, отсутствующих данных, versioned model и processor; прогноз не является исходной оценкой и может устареть после изменения course state. Права на просмотр/действия, privacy export/deletion, model retraining и очистка старых outputs — отдельные lifecycle-контракты.

## Сводный вывод исследования

Одна операция затрагивает несколько подсистем. Создание курса формирует контекст и секции, запись связывает пользователя с курсом, а сдача задания и завершение попытки меняют оценки и прогресс. Уведомления и фоновые задачи могут отработать позднее. Резервное копирование, экспорт данных, отчёты и аналитика читают те же объекты по собственным правилам. Поэтому в каждом профиле нужно сравнивать строки БД, доступ, файлы, события и отложенные эффекты.
