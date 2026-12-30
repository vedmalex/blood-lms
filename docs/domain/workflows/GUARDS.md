# Канонические fail-closed гарды Blood LMS (`GUARDS`)

> Все гарды в `docs/domain/workflows/` и `src/ui_model/` работают по принципу **fail-closed**: при неопределённом условии или неизвестной роли/действии возвращается `false` без мутации состояния.

| Имя гарда | Семантика (fail-closed) |
|---|---|
| `isProfileReady` | `state.profile == ProfileDiag.Ready` |
| `isProfileIncompatible` | `state.profile == ProfileDiag.Incompatible(_)` |
| `isProfileBlocked` | `state.profile == ProfileDiag.Installing(_)` или `Incompatible(_)` — блокирует любые мутации для всех ролей, включая `admin` |
| `hasRoleAdmin` | `state.role == Role.Admin` |
| `hasRoleTeacherOrAdmin` | `state.role == Role.Admin` или `Role.Teacher` |
| `hasRoleAuthenticated` | `state.role != Role.Guest` |
| `isFormValid` | `len(trim(title)) >= 3` и `email` содержит `@` и `.` (иначе фокус возвращается на первое ошибочное поле) |
| `isLatestResponseSeq` | `msg.seq >= state.last_applied_seq` (устаревшие ответы отбрасываются без мутации) |
| `isValidDstLocalTime` | Локальное время не попадает в несуществующий час `spring_forward` (`02:00..02:59` в `America/New_York`) |
| `isMotionReducedOrInstant` | `state.motion == Reduced` или `Instant` (отключает инерцию скролла — мгновенный snap за 1 шаг) |
