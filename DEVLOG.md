# Журнал разработки

## 2026-12-30 · Инициализация

- Исходное состояние — новая ветка main без HEAD, исходников, манифеста и тестов. Исходная спецификация ограничена целью создать LMS на Blood. Контракты миграции требуют отдельной проверки.
- Установлен Blood 0.0.27 для Linux x86_64, SHA256 архива проверена. В корне blood test, blood check, blood lint и blood build по отдельности вернули 2 (нет workspace.blood или package.blood). Тестов выполнено 0. Повторить после создания пакета в W1.
- GitHub Releases vedmalex/workflow v1.2.1, SHA256SUMS для VERSION и архива совпали. Временная папка удалена. Три относительные ссылки на ../skills.
- Установлен официальный skills/blood из anomalyco/blood@5ef84b095e291cbdfd22fcb68bb6727911fd5e90 с MIT LICENSE. Содержимое сверено с Git blob ID upstream.
- После опроса моделей и grilling согласованы матрица repo, ON и временная замена Sonnet в W1. План и спецификация до утверждения остаются предложениями.
- Первый локальный HEAD после подключения инструментов — f5913f1. В неизменённом skills/logic-verification/assets/report-template.md есть концевые пробелы Markdown, отмеченные git diff --check.
- Поиск blood pkg search dst не нашёл штатного пакета. Для W1 запланирован собственный симулятор на Blood по skills/dst-sim.
- GitHub подтвердил public и push для vedmalex/blood-lms. Начальная ветка main опубликована из локального Git. История независимая, без копирования Moodle и закрытого проекта.
