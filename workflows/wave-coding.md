# Wave Coding Workflow (`wave-coding`)

> Единый источник правды для многоагентной разработки по волнам (исполняется через [`workflow-run`](../skills/workflow-run/SKILL.md)). Гарды: [GUARDS.md](GUARDS.md), сущности: [ENTITIES.md](ENTITIES.md).

```yaml
id: wave-coding
version: "1.0.0"
initial: PREFLIGHT
resident: false
state_storage:
  strategy: inline-frontmatter
  path_pattern: "docs/WAVE<N>_PLAN.md"
  section_marker: "workflow_state"
entities:
  - ref: "ENTITIES#artifact-sm"
  - ref: "ENTITIES#ur-sm"
  - ref: "ENTITIES#plan-item-sm"
  - ref: "ENTITIES#task-sm"
states:
  PREFLIGHT: { role: coordinator, artifacts: [] }
  PLAN:
    role: planner
    skills: ["skills/adversarial-critic-util/SKILL.md"]
    artifacts: ["docs/WAVE<N>_PLAN.md"]
  PLAN_GATE: { onEnter: [resetVerdict], authority: critic, lens: "Plan coverage and invariants", mode: strict }
  IMPLEMENT: { role: implementer }
  IMPLEMENT_GATE:
    onEnter: [resetVerdict]
    authority: auto
    checks: ["tests-green", "dst-multiseed-replay-pass", "zero-warnings"]
  DA_VERIFY:
    role: da_lv
    skills: ["skills/adversarial-verify-util/SKILL.md", "skills/logic-verification/SKILL.md"]
  DA_GATE: { onEnter: [resetVerdict], authority: critic, lens: "Adversarial Verify & Logic Invariants", mode: strict }
  FIX_PLAN: { role: fix_planner }
  INTEGRATE:
    role: coordinator
    skills: ["skills/commit/SKILL.md"]
    artifacts: ["DEVLOG.md"]
  INTEGRATE_GATE:
    onEnter: [resetVerdict]
    authority: auto
    checks: ["full-regression-pass", "dst-multiseed-replay-pass", "da-lv-current-pass", "devlog-updated", "temp-cleaned"]
  ARCHIVED: { terminal: true }
events:
  SUBMIT:
    - { from: PLAN, to: PLAN_GATE }
    - { from: IMPLEMENT, to: IMPLEMENT_GATE }
    - { from: DA_VERIFY, to: DA_GATE }
    - { from: INTEGRATE, to: INTEGRATE_GATE }
  ADVANCE:
    - { from: PREFLIGHT, to: PLAN }
    - { from: PLAN_GATE, to: IMPLEMENT, guard: gateCriticApproved }
    - { from: IMPLEMENT_GATE, to: DA_VERIFY, guard: gateAutoChecksPass }
    - { from: DA_GATE, to: INTEGRATE, guard: gateCriticApproved }
    - { from: FIX_PLAN, to: IMPLEMENT, guard: hasContent }
    - { from: INTEGRATE_GATE, to: ARCHIVED, guard: gateAutoChecksPass }
  REJECT:
    - { from: IMPLEMENT_GATE, to: FIX_PLAN, guard: waveChecksFailed, actions: [countRevise] }
    - { from: INTEGRATE_GATE, to: FIX_PLAN, guard: waveChecksFailed, actions: [countRevise] }
    - { from: PLAN_GATE, to: PLAN, guard: gateCriticRejected, actions: [countRevise] }
    - { from: DA_GATE, to: FIX_PLAN, guard: gateCriticRejected, actions: [countRevise] }
coverage_map:
  PLAN: ["docs/WAVE<N>_PLAN.md"]
  INTEGRATE: ["DEVLOG.md"]
event_subscriptions:
  - { on_transition: "PLAN_GATE->IMPLEMENT", target: "ENTITIES#artifact-sm", event: VERDICT }
  - { on_transition: "INTEGRATE_GATE->ARCHIVED", target: "ENTITIES#task-sm", event: CLOSE }
```

## Фазы и роли

| Фаза | Роль | Скилл / Действие | Выходной гейт |
|---|---|---|---|
| `PREFLIGHT` | Координатор | Проверка `git status`, `HEAD`, baseline-тестов, номера волны `W<N>` и моделей | — |
| `PLAN` | Планировщик | Создание `docs/WAVE<N>_PLAN.md` (см. формат ниже); для значимых планов — [`adversarial-critic-util`](../skills/adversarial-critic-util/SKILL.md) | `PLAN_GATE` (`critic`) |
| `IMPLEMENT` | Реализаторы | Параллельные треки (`W<N>-A/B`) с Exclusive File Locks, RED→GREEN + DST | `IMPLEMENT_GATE` (`auto`) |
| `DA_VERIFY` | DA/LV | Независимый [`adversarial-verify-util`](../skills/adversarial-verify-util/SKILL.md) / [`logic-verification`](../skills/logic-verification/SKILL.md) (исполнитель ≠ проверяющий) | `DA_GATE` (`critic`) |
| `FIX_PLAN` | Планировщик исправлений | План ремедиации всех замечаний DA/LV по Rule 2 перед повторным фиксом | `hasContent` |
| `INTEGRATE` | Координатор | Полный прогон, [`commit`](../skills/commit/SKILL.md), `DEVLOG.md`, доки, сброс `wave`/`task` моделей, очистка `$TMPDIR` (Rule 7) | `INTEGRATE_GATE` (`auto`) |

## Правила волны и формат `docs/WAVE<N>_PLAN.md`

- **Plan Gate:** до сохранения и независимого одобрения DA/LV для `docs/WAVE<N>_PLAN.md` запрещено редактировать рабочий код. Перед планом сверьте открытые записи в `RISK_REGISTER.md` и снимите неясности через [`grilling`](../skills/grilling/SKILL.md) / [`research`](../skills/research/SKILL.md).
- **Структура `docs/WAVE<N>_PLAN.md`:** `workflow_state` (`inline-frontmatter`) + **Header** (Status, Scope, `wave`-переопределения моделей) + **Goal & Contracts** + **Tracks (`W<N>-A/B`)** (непересекающиеся Exclusive File Locks, изолированные build/temp-директории в `$TMPDIR`; общие точки интеграции — только у координатора) + **Verification & Risks** (тесты, линтеры, DST по Rule 8).
- **Границы координатора и треков:** субагенты не делают `git commit` и не трогают чужие файлы; координатор не поллит субагентов в цикле (Rule 3) и не пропускает `PLAN_GATE` / `DA_GATE` ни при каких условиях.

## Политика blood-lms

1. Пользователь разрешил автоматическое продолжение. На PLAN_GATE независимый DA/LV сверяет весь план с реестром функций, рисками, контрактами БД, тестами и DST. На DA_GATE он независимо проверяет реализацию всех треков вместе, включая регрессии, интерфейс и доказательства RED → GREEN. Только PASS или PROCEED без замечаний для текущей ревизии открывает каждый из этих переходов.
2. Сохранять автора, ревизию, вердикт, замечания, команды и результаты в плане и DEVLOG. Пустой вердикт блокирует переход. Изменение проверяемого плана возвращает в PLAN. Изменение кода после проверки требует новой проверки всей волны. Запрещены частичное принятие, пропуск DST и перенос дефектов текущей волны в бэклог.
3. При отказе плана исправить PLAN. При сбое реализации или интеграции пройти FIX_PLAN → IMPLEMENT → IMPLEMENT_GATE → DA_VERIFY → DA_GATE и полную интеграцию заново. Неуспех, отказ запуска или отсутствие обязательного теста блокируют публикацию результата волны.
4. На INTEGRATE_GATE заново прогнать все тесты, сборку, линтер, DST приложения и каждого затронутого UI, воспроизвести найденные сбои. После ARCHIVED координатор вне этой машины автоматически создаёт новый экземпляр wave-coding в PREFLIGHT для следующей волны по [плану ядра](../docs/CORE_PLAN.md). ARCHIVED остаётся терминальным для завершённого экземпляра. Ключ нового запуска — номер следующей волны и HEAD интеграции. При возобновлении проверить DEVLOG и существующий снимок, продолжить уже созданный экземпляр без дублирования. После последней волны завершить оркестрацию. Вопросы о подтверждении не требуются. Полномочия на внешние операции этим не расширяются.
