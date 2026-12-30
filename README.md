# blood-lms
Публичная Moodle-подобная LMS на Blood 0.0.27; проект задуман как основа внешней платформы после миграции.

## Статус
До реализации. W1 «Запись на курс» имеет статус Draft и находится на PLAN_GATE; начало реализации требует явного одобрения. Сетевой интерфейс, UI и миграция не реализуются в W1. Частные данные не публикуются.

## W1
Студент записывается на существующий курс и проверяет участие. Объём и точные контракты описаны в [docs/WAVE1_PLAN.md](docs/WAVE1_PLAN.md); краткая спецификация — [docs/SPEC.md](docs/SPEC.md).

## DST
Здесь DST означает **Deterministic Simulation Testing**: нативный harness на Blood, реальные переходы LMS, seed, виртуальные часы, акторы, сбои, инварианты и точное воспроизведение. См. [skills/dst-sim/SKILL.md](skills/dst-sim/SKILL.md).

## Blood
Целевая версия — 0.0.27. Локальные команды после появления исходного пакета: `blood --version`, `blood check`, `blood test`, `blood lint`. Инструкции: [skills/blood/SKILL.md](skills/blood/SKILL.md); CLI: `blood --help` и `blood guide list`.

## Предлагаемая структура
`src/enrollment/` — переходы записи; `tests/enrollment/` — модульные тесты; `tests/dst/` — симулятор; `scripts/dst` — обёртка запуска. Это план W1, файлы приложения ещё не созданы.
