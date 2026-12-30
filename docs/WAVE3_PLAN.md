---
workflow_state:
  workflow: wave-coding
  version: "1.0.0"
  state: ARCHIVED
  gate_verdict: { verdict: PASS, by: "Gemini Helium (High)", gate: DA_GATE, revision: "W3" }
  revise_count: 1
  updated_at: "2026-12-30T20:15:00+03:00"
---

# W3. Нативный `pkg/ui`, диагностика профиля, локализация/RTL, формы/таблицы и UI DST

## Header

- **Status** — `ARCHIVED` (`PLAN_GATE PASS`, `DA_GATE PASS` от `Gemini Helium High`, 0 CRITICAL/HIGH/MEDIUM). Базовая ревизия: `ad5ea7e` (после архивации W2 и фиксации паритетов W1–W2).
- **Scope** — волна W3 на **Blood `0.0.28`** (старт нативного `pkg/ui` приложения и UI DST по [CORE_PLAN.md](CORE_PLAN.md), [SPEC.md](SPEC.md), [DST_PROTOCOL.md](DST_PROTOCOL.md), [blood-ui](../skills/blood-ui/SKILL.md), [blood-ui-testing](../skills/blood-ui-testing/SKILL.md) и [ui-workflow-qa](../skills/ui-workflow-qa/SKILL.md)):
  - **Доменный слой UI (`src/ui_model/`):**
    - Темы (`Light`, `Dark`, `HighContrast` — нативный эквивалент `theme_boost 2026100500` без legacy HTML/Mustache) и режимы движения (`Full`, `Reduced`, `Instant`);
    - Локализация (`en`, `ru`, `ar` с `Direction.Rtl` для `ar` и `Direction.Ltr` для `en`/`ru`), базовые справочники (`countries`, `currencies`, `iso6392`, `edufields`, `langconfig`) и контекстная справка (`help`);
    - Зоны времени (`UTC`, `Europe/Moscow`, `America/New_York`) с детерминированными правилами перехода на летнее/зимнее время:
      - `dst_spring_forward` (несуществующий локальный час `02:00..02:59` в `America/New_York` в день перехода): явная ошибка валидации `DstNonExistentLocalTime` (fail-closed, без молчаливого сдвига);
      - `dst_fall_back` (неоднозначный час `01:00..01:59` при переводе назад): явный параметр `fold: u8` (`0` = EDT UTC-4, `1` = EST UTC-5; по умолчанию `fold = 0` с отображением точного смещения);
    - Формы с детерминированной валидацией, привязкой ошибок к полям и вычислением первого ошибочного поля для возврата фокуса;
    - Таблицы со стабильной сортировкой (по возрастанию/убыванию + tie-breaker по `id`) и пагинацией (страница, размер страницы, границы, пустое состояние);
    - Диагностика профиля и прогресса установки (перенесено из W2): статусы `Ready`, `Installing(percent)`, `Incompatible(detail)` с понятной диагностикой и блокировкой всех мутаций при `Installing`/`Incompatible`;
    - Ролевая матрица действий `UI_ACTIONS` (`Admin`, `Teacher`, `Student`, `Guest`, `default_unlisted_roles`: read-only/hidden) и `request_seq` защита от `out_of_order_response`;
    - Модель `smooth wheel scrolling` с `Full` (плавная интерполяция + ненулевая остаточная инерция) vs `Reduced`/`Instant` (мгновенный snap за 1 шаг и нулевая остаточная инерция).
  - **Нативный `pkg/ui` MVU-интерфейс (`src/ui/`):**
    - Приложение `lms.ui` на встроенном `pkg/ui` Blood `0.0.28` (`draw(s: UiAppState, mut v: ui.View<UiMsg>)`, `on(mut s: UiAppState, move msg: UiMsg, move cmds: ui.Cmds<UiMsg>) -> ui.Cmds<UiMsg>` под `ui.Scene.input_with`);
    - Чистый `draw` (без мутаций, I/O и сохранения `StyleId` между кадрами), стабильные семантические ключи с префиксом `wf_w3_<action>` (проектное отображение `wf_<NN>_<action>` из `ui-workflow-qa`):
      `wf_w3_root`, `wf_w3_theme_next`, `wf_w3_locale_next`, `wf_w3_motion_next`, `wf_w3_form_submit`, `wf_w3_form_field_title`, `wf_w3_form_field_email`, `wf_w3_table_sort`, `wf_w3_table_next_page`, `wf_w3_table_prev_page`, `wf_w3_profile_retry`, `wf_w3_help_toggle`, `wf_w3_admin_mutate`;
    - Headless Level 1 тесты (`tests/ui/ui_tests.blood`) на `ui.Scene.open<UiMsg>`, `ui.FakeShell {}`, `ui.OutlineText {}` без записи в `Window.core.fb` и `sh.a11y_*`: раздельные прогоны мыши/указателя и клавиатуры (`Tab`/`Shift+Tab`, фокус), смена темы/языка/RTL, ролевой gate (`required_actions`/`forbidden_actions`/post-transition re-check/empty state), resize/длинный контент, `w.prefer(.Full | .Reduced | .Instant)` и проверка аллокаций на redraw (`std.perf.heap_allocs()` где доступно).
  - **Нативный UI DST (`src/dst/ui_sim.blood`, `tests/dst/ui_sim_tests.blood`):**
    - Реальные вызовы `lms.ui_model.*` и `lms.ui.*` (`ui.Scene.open` + `draw` + `on`, без копирования SUT!);
    - Все 7 fault-маркеров, 7 именованных шаговых инвариантов, канонический JSONL `w3-jsonl-1` со всеми обязательными UI-полями из `DST_PROTOCOL.md`, параметризованный `(seed: u64)` тест для `blood test --replay bt1_...`, 100 seeds × 2 прогона с ≥90 уникальными дайджестами → `docs/evidence/w3-replay.tsv` (`seed\tdigest`, коммит baseline только после `DA_GATE`, запрет слепой перезаписи).
- **Out of scope (явный перенос):**
  - 3 external services W3 (`core_form_dynamic_form`, `core_form_get_filetypes_browser_data`, `core_table_get_dynamic_table_content`) — **W12** (внешние службы).
  - `pix`, `pagetype` и полный разбор 63 upstream PHPUnit/Behat файлов (`core_form`, `core_table`, `theme_boost`) — поэтапное закрытие в предметных волнах и **W18**.
  - Пользователи/аутентификация (`auth`, `login`) — **W4**; файловые области — **W5**.
  - **Границы headless (`blood-ui-testing`):** системный ввод/IME, GPU-рендеринг, реальные шрифты и экранный диктор на реальных устройствах (Desktop/Web/iOS/Android) проверяются отдельно на целевых платформах; `ui.app` в W3 не подключается (только `ui`).
- **Model matrix** — по [AGENTS.md](../AGENTS.md) (`repo`): координатор/планирование — текущая сессия; реализация — `Gemini Neon (High)`; DA/LV — `Gemini Helium (High)`.
- **Risks (статусы на выходе W3):**
  - `R9` — **Подтверждён с интерфейсом приложения в W3** (нативный `pkg/ui` + `ui.Scene.open` + `executed>0 refused=0`).
  - `R12` — **Закрыт для headless W1/W2/W3** (проверки на реальных устройствах остаются открыты).

## Фаза 0 и порядок треков (до старта реализации)

1. Координатор добавляет `Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] }` в корневой `package.blood` (без `ui.app`), выполняет `blood pkg lock`, `blood check`, `blood lint` и `blood test --engine native`, подтверждая `executed=39 passed=39 failed=0 skipped=0 refused=0`.
2. **Строго последовательный порядок треков (`W3-A → W3-B → W3-C`):**
   - Сначала **W3-A** фиксирует и тестирует `lms.ui_model.*`;
   - Затем **W3-B** реализует `lms.ui.{draw, on}` и все ключи `wf_w3_*` поверх `lms.ui_model.*`;
   - Затем **W3-C** реализует нативный UI DST поверх реальных `lms.ui_model.*` и `lms.ui.*` без риска расхождения сигнатур.

## Контракт доступа к данным, плагинам и UI (обязательно по `AGENTS.md`)

- **Целевая версия Moodle:** `5.3.2+` (`2026100502.02`, `e1db652ad257c0343e3fbb2c16c70629f91a551c`).
- **СУБД:** W3 не меняет схему БД; `ProfileDiag` отображает результат проверки `pgsql`/`sqlite` из W2 (`Ready` / `Installing` / `Incompatible`) без авто-переключения профиля.
- **Состав и версии плагинов:** ядро UI (`countries`, `currencies`, `edufields`, `iso6392`, `langconfig`, `timezones`, `help`, `form`, `table`) + нативный эквивалент `theme_boost` (`2026100500`).
- **Покрываемые операции:** смена темы/языка/направления RTL/режима движения, расчёт локального времени с DST (`UTC`/`Europe/Moscow`/`America/New_York`), валидация формы + возврат фокуса, сортировка/пагинация таблицы, справочники/справка, диагностика профиля и ролевой gate `UI_ACTIONS`.

## Матрица `UI_ACTIONS` (`ui-workflow-qa` Level 1)

`default_unlisted_roles`: read-only / zero mutating controls.

| Состояние профиля | Роль | `required_actions` (when/guard) | `forbidden_actions` | `empty_state_rules` |
|---|---|---|---|---|
| `Ready` | `Admin` | `wf_w3_theme_next`, `wf_w3_locale_next`, `wf_w3_motion_next`, `wf_w3_form_submit`, `wf_w3_table_sort`, `wf_w3_admin_mutate`, `wf_w3_help_toggle` | — | Пустая таблица показывает CTA создания/инициализации (не тупик) |
| `Ready` | `Teacher` | `wf_w3_theme_next`, `wf_w3_locale_next`, `wf_w3_motion_next`, `wf_w3_form_submit`, `wf_w3_table_sort`, `wf_w3_help_toggle` | `wf_w3_admin_mutate` | Пустая таблица показывает CTA добавления записи |
| `Ready` | `Student` | `wf_w3_theme_next`, `wf_w3_locale_next`, `wf_w3_motion_next`, `wf_w3_table_sort`, `wf_w3_help_toggle` | `wf_w3_form_submit`, `wf_w3_admin_mutate` | Пустая таблица показывает read-only сообщение |
| `Ready` | `Guest` | `wf_w3_theme_next`, `wf_w3_locale_next`, `wf_w3_help_toggle` | `wf_w3_form_submit`, `wf_w3_admin_mutate` | Read-only подсказка без мутирующих кнопок |
| `Installing` / `Incompatible` | Любая (вкл. `Admin`) | `wf_w3_profile_retry` (when `Incompatible`), `wf_w3_help_toggle` | `wf_w3_form_submit`, `wf_w3_admin_mutate` | Понятная диагностика прогресса/ошибки несовместимости, запись заблокирована |

## Спецификация UI DST W3 (`w3-jsonl-1`)

- Обязательные поля по [DST_PROTOCOL.md](DST_PROTOCOL.md) (отсортированные ключи на всех уровнях через `std.json.Writer`, без wall-clock и `0x...`):
  - `header`: `actor_budget`, `blood_version: "0.0.28"`, `fixture_hash`, `fonts`, `format_version: "w3-jsonl-1"`, `locale`, `moodle_version: "2026100502.02"`, `motion`, `profile: "ui"`, `record: "header"`, `revision`, `scale`, `scenario`, `seed`, `step_budget`, `theme`, `viewport_h`, `viewport_w`.
  - `step`: `a11y_name`, `a11y_role`, `action`, `action_enabled`, `action_visible`, `actor`, `delivery_order`, `fault`, `focus_after`, `focus_before`, `input`, `input_kind`, `invariants`, `key_path`, `observed`, `record: "step"`, `state`, `step`, `vtime`.
  - `summary`: `expected`, `faults_hit` (все 7 маркеров: `out_of_order_response`, `dst_spring_forward`, `dst_fall_back`, `wheel_scroll_retarget`, `double_activate`, `role_denied`, `profile_incompatible`), `first_divergence`, `observed`, `record: "summary"`, `replay_cmd: "DST_MODE=w3 DST_SEED=<seed> ./scripts/dst"`, `seed`, `state_digest`, `status`, `steps`, `vtime`.
- **Именованные шаговые инварианты (`step.invariants`):**
  1. `latest_request_wins`: ответ с `seq < last_applied_seq` отбрасывается без мутации состояния.
  2. `dst_timezone_exact`: `spring_forward` даёт `DstNonExistentLocalTime`, `fall_back` различает `fold=0` (UTC-4) и `fold=1` (UTC-5).
  3. `scroll_motion_policy`: при `Full` `wheel_scroll_retarget` даёт промежуточную интерполяцию и ненулевую остаточную инерцию; при `Reduced`/`Instant` — точный snap к целевому offset за 1 шаг и нулевую остаточную инерцию.
  4. `role_guard_fail_closed`: запрещённое действие (`Student`/`Guest` на `admin_mutate`/`form_submit`) отклоняется без мутации.
  5. `profile_compat_gate`: при `Installing`/`Incompatible` все мутации заблокированы даже для `Admin`.
  6. `rtl_direction_consistent`: `Locale.Ar` ↔ `Direction.Rtl`, `Locale.En`/`Locale.Ru` ↔ `Direction.Ltr`.
  7. `focus_and_a11y_valid`: после невалидной отправки формы фокус возвращается на первое ошибочное поле, `a11y_role` и `a11y_name` непусты.
- 100-seed sweep (`seed 1..100` × 2 прогона) обязан дать 100 побайтно идентичных пар и ≥90 уникальных дайджестов; эталон `docs/evidence/w3-replay.tsv` (`seed\tdigest`) фиксируется координатором после `DA_GATE` (запрет слепой перезаписи).

## Tracks & Exclusive File Locks

| Трек | Exclusive File Locks | Работа |
|---|---|---|
| Координатор | `package.blood`, `package.lock`, `main.blood`, `scripts/check`, `docs/WAVE3_PLAN.md`, `docs/CORE_PLAN.md`, `docs/MIGRATION.md`, `docs/evidence/w3-replay.tsv`, `DEVLOG.md`, `RISK_REGISTER.md` | Фаза 0 (`ui` dep + `blood pkg lock` + `check`/`lint`/`test`), интеграция `DST_MODE=w3` / `w3-sweep` в `main.blood`, сверка `docs/evidence/w3-replay.tsv` в `scripts/check`, полная регрессия W1+W2+W3, коммиты. |
| W3-A | `src/ui_model/**`, `tests/ui_model/**` | Реализовать доменную модель UI W3 (темы, локализация `en`/`ru`/`ar` RTL, справочники/справка, зоны времени + DST `spring_forward`/`fall_back`, формы + валидация + фокус, таблицы + сортировка + пагинация, диагностика профиля, ролевая матрица `UI_ACTIONS`, smooth wheel scroll `Full`/`Reduced`/`Instant`, `request_seq`) + unit-тесты (RED → GREEN). |
| W3-B | `src/ui/**`, `tests/ui/**` | После W3-A реализовать нативный `pkg/ui` MVU-интерфейс поверх `lms.ui_model.*` (`draw`, `on` под `Scene.input_with`, стабильные ключи `wf_w3_*`) + headless Level 1 тесты (`ui.Scene.open`, `ui.FakeShell`, `ui.OutlineText`, мышь + клавиатура, resize, `w.prefer`, `UI_ACTIONS` gate, RED → GREEN). |
| W3-C | `src/dst/ui_sim.blood`, `tests/dst/ui_sim_tests.blood` | После W3-B реализовать нативный UI DST W3 поверх реальных `lms.ui_model.*` и `lms.ui.*`, все 7 fault-маркеров и 7 инвариантов, канонический JSONL `w3-jsonl-1` через `std.json.Writer`, параметризованный `(seed: u64)` тест + RED → GREEN с `blood test --replay bt1_...`, 100-seed sweep в `$TMPDIR`. Не трогать `simulation.blood`, `storage_sim.blood`, `core_sim.blood`. |

Исполнители используют изолированные временные каталоги (`mktemp -d` под `$TMPDIR`) и не коммитят.

## Verification & Acceptance

1. **Базовые гейты Blood `0.0.28`:** `./scripts/check` (`blood check`, `blood lint`, `blood test --engine native` с жёстким `awk` `executed>0 && passed==executed && failed=0 && skipped=0 && refused=0`, `blood build -o build/dst`), сверка W1 (`w1-replay.tsv`), W2.1 (`w2.1-replay.tsv`), W2.2 (`w2.2-replay.tsv`) и W3 (`w3-replay.tsv`), проверка локальных ссылок и `git diff --check`. Пропуски и `N/A` запрещены.
2. **Доменные и headless UI тесты (`tests/ui_model/**`, `tests/ui/**`):** RED → GREEN для всех требований `W3-A` и `W3-B` (включая `UI_ACTIONS` gate для 4 ролей, мышь + клавиатуру, `ar` RTL, `dst_spring_forward`/`dst_fall_back`, `ui.Scene.open` активацию).
3. **Нативный UI DST (`tests/dst/ui_sim_tests.blood`):** 100 seeds (`1..100`) × 2 прогона с побайтным совпадением JSONL и ≥90 уникальными дайджестами, достижение всех 7 fault-маркеров и 7 инвариантов, реальные вызовы `lms.ui_model.*` / `lms.ui.*`, явный `RED → GREEN` и воспроизведение реального `bt1_...` через `blood test --replay <TOKEN>`.
4. **Независимый `DA_GATE` (`Gemini Helium High`):** проверка реализации, тестов, `git diff`, локальных ссылок, UI DST и `RED → GREEN`; все замечания (включая `LOW`, Rule 2) исправляются до `PASS` либо фиксируются как follow-up.
