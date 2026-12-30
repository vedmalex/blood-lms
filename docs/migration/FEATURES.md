# Примеры изменений поведения Moodle 5.2 → 5.3.2+

Сверены исходные срезы: [5.2](https://github.com/moodle/moodle/tree/c197f31fd89bf5dd5ba41661b06660167e419099), [5.3.0](https://github.com/moodle/moodle/tree/42622298fe06f9626d988d60b2bf589bd8f850e8), [5.3.2+](https://github.com/moodle/moodle/tree/e1db652ad257c0343e3fbb2c16c70629f91a551c). Ниже — три проверяемых примера, не полный список изменений.

## 5.2.0 → 5.3.0: выдача REST-токенов и проверка token endpoint

- **Изменение:** в 5.3 появился self-service personal access token flow с `moodle/api:createtoken`; token endpoint также начал раньше проверять service и санитизировать GET-параметры, `appsitecheck` удалён.
- **След в коде:** [5.3 `UPGRADING.md`](https://github.com/moodle/moodle/blob/42622298fe06f9626d988d60b2bf589bd8f850e8/UPGRADING.md#L25) и [token manager note](https://github.com/moodle/moodle/blob/42622298fe06f9626d988d60b2bf589bd8f850e8/UPGRADING.md#L64); [upgrade создаёт `rest_api_tokens`](https://github.com/moodle/moodle/blob/42622298fe06f9626d988d60b2bf589bd8f850e8/public/lib/db/upgrade.php#L2107-L2133), включая уникальный token и связь с user.
- **Волны:** W4 (пользователь и capability), W12 (web services).
- **Сценарий проверки:** пользователь с capability создаёт токен, затем делает запрос к разрешённому service; без capability создание запрещено. Для несуществующего service проверить отказ на ранней стадии; проверить, что GET-поля проходят описанную санитизацию, а удалённый `appsitecheck` не управляет результатом. Отдельно проверить отозванный и истёкший токен, сверить ответ и persisted token state с Moodle 5.3.

## 5.3.0 → 5.3.1: безопасная синхронизация `enrol_database`

- **Изменение:** plugin переходит от `db_get_sql()`/ручного escaping к `db_get_query()` с bound parameters и placeholder синтаксисом текущего ADOdb driver. Удалено устаревшее `dbsybasequoting` setting.
- **След в коде:** [5.3.1 upgrade note](https://github.com/moodle/moodle/blob/e1db652ad257c0343e3fbb2c16c70629f91a551c/UPGRADING.md#L167-L180); [plugin upgrade удаляет настройку и фиксирует savepoint](https://github.com/moodle/moodle/blob/e1db652ad257c0343e3fbb2c16c70629f91a551c/public/enrol/database/db/upgrade.php#L107-L115). Кодовый контракт нового query описан в upgrade note; не следует подменять его предположением о конкретном SQL placeholder dialect.
- **Волна:** W8 (внешняя enrol-синхронизация и способы записи).
- **Сценарий проверки:** на тестовом внешнем БД-профиле синхронизировать пользователя, чьё значение поиска содержит кавычку и SQL-метасимволы; значение должно обрабатываться как данные и находить только точное совпадение. Повторный sync не создаёт лишнюю enrol-пару. После upgrade проверить исчезновение старого setting и корректный bind на каждом заявленном ADOdb driver.

## 5.3.0 → 5.3.2: CSRF-защита cookie-аутентифицированных REST writes

- **Изменение:** cookie-authenticated POST, PUT, PATCH и DELETE требуют текущий session key в `X-Moodle-Sesskey`; отсутствующий или неправильный ключ даёт HTTP 403. API key/OAuth2 и анонимный запрос без session cookie от этого требования освобождены.
- **След в коде:** [5.3.2 upgrade note](https://github.com/moodle/moodle/blob/e1db652ad257c0343e3fbb2c16c70629f91a551c/UPGRADING.md#L89). Это изменение request contract; отдельного DB schema step для него не указано.
- **Волна:** W12 (web services; зависимость от W4 session/auth).
- **Сценарий проверки:** для каждого из четырёх методов выполнить cookie-auth запрос без header, с неверным и с актуальным sesskey; сравнить 403/успех и отсутствие/наличие побочного изменения. Отдельно проверить API-key, OAuth2 и anonymous requests. Сверить `@moodle/lms/core/fetch`, который по note добавляет header автоматически.

## Границы

Версии и описания привязаны к указанным ревизиям; upgrade notes кумулятивны, поэтому дата раздела (5.3, 5.3.1 или 5.3.2) важна при атрибуции изменения. Эти примеры задают сценарии паритета, но не подтверждают реализацию или прохождение тестов в blood-lms. См. [план волн](../CORE_PLAN.md) и [исследование Moodle](../MOODLE_RESEARCH.md).
