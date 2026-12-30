# Канонические сущности и роли Blood LMS (`ENTITIES`)

> Источник истины для декларативных UI-воркфлоу в `docs/domain/workflows/` (W3+).

## Канонические роли (`Role`)

| Роль | Описание | Полномочия в W3 |
|---|---|---|
| `admin` | Администратор системы | Полный доступ к диагностике профиля, настройкам оболочки, формам, таблицам и административным мутациям (`wf_w3_admin_mutate`) при `profile == Ready`. |
| `teacher` | Преподаватель | Доступ к настройкам оболочки, формам (`wf_w3_form_submit`), таблицам и справке при `profile == Ready`; запрет `wf_w3_admin_mutate`. |
| `student` | Студент | Настройки оболочки, просмотр/сортировка/пагинация таблиц, справка; запрет мутирующих форм и админ-действий. |
| `guest` | Гость | Только смена темы, языка/RTL и справка; все мутирующие действия запрещены. |

## Сущности W3

1. **`ProfileDiag`** — состояние проверки совместимости БД Moodle (`pgsql`/`sqlite`):
   - `Installing(percent: 0..100)` — установка/проверка в процессе; мутации заблокированы.
   - `Ready` — профиль подтверждён (`verify_profile` PASS); разрешены действия по роли.
   - `Incompatible(detail: str)` — несовместимость схемы/версии; мутации заблокированы для всех ролей, доступен `wf_w3_profile_retry`.
2. **`ShellPrefs`** — `Theme` (`Light`, `Dark`, `HighContrast`), `Locale` (`En`, `Ru`, `Ar` → `Direction.Rtl`), `MotionPref` (`Full`, `Reduced`, `Instant`), `TimeZone` (`Utc`, `EuropeMoscow`, `AmericaNewYork`).
3. **`FormState`** — `title`, `email`, ошибки полей, `focus_field` (автовозврат фокуса на первое ошибочное поле), `submitted_count`.
4. **`TableState`** — `rows`, `sort_dir` (`Asc`/`Desc` + tie-breaker по `id`), `page`, `page_size`, `empty_state`.
5. **`RequestSeq`** — монотонный номер ответа (`last_applied_seq`) для отбрасывания устаревших `out_of_order_response`.
