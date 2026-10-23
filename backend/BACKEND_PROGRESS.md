# FlowOps backend progress

## Audit and architecture checklist

- [x] Inspected all backend source, model registration, Alembic history, Docker Compose, dependencies, and tests.
- [x] Replaced the oversized `modules/life` router and centralized model definitions with the required feature names: `auth`, `users`, `spaces`, `areas`, `goals`, `tasks`, `habits`, `schedules`, `activities`, and `analytics`.
- [x] Added feature-owned `router.py`, `schemas.py`, `models.py`, and `service.py` files where appropriate. Shared model timestamps and resource authorization/transactions live in `common/`; database, security, and authenticated-user dependencies live in `core/`.
- [x] Removed unregistered legacy workspace runtime API/model files. Kept the original `b9ea19e777d5` workspace migration and the existing `workspaces` table/data untouched because workspace rows have no safe owner mapping.
- [x] Replaced the dynamic `create_all()` application migration with explicit static PostgreSQL DDL in the original forward revision for fresh installs. Added explicit additive revisions for profile preferences and check constraints. Alembic imports the full model registry.
- [x] Changed isolated test setup to run Alembic migrations against a database explicitly named `flowops_test`; it refuses any other test database name.
- [x] Applied migrations through `d91c73a0f24b` on the running development database after checking existing values; all checked records satisfied the new constraints.

## Module verification

| Module | Endpoints implemented | Database tables | Tests added | Verification | Remaining issues |
| --- | --- | --- | --- | --- | --- |
| Auth | register, login, logout, refresh rotation, current user | `users`, `refresh_tokens` | registration, login, logout, refresh rotation | COMPLETE | email verification, password reset, and rate limiting are future work |
| Users | get/update profile, timezone, preferences | `users` | profile retrieval/update and invalid timezone | COMPLETE | none for requested scope |
| Spaces | list/detail, private registration onboarding, member ownership boundary | `spaces`, `space_members` | onboarding and authorized space reads | COMPLETE | shared-space creation/invitations intentionally disabled |
| Areas | list/create/detail/update/reorder/archive | `life_areas` | CRUD, ordering, duplicate slug | COMPLETE | none for requested scope |
| Goals | list/create/detail/update/archive, milestones, progress fields | `goals`, `milestones` | goal progress and milestone completion | COMPLETE | none for requested scope |
| Tasks | list/create/detail/update/complete/reopen/delete, overdue/upcoming, filters/sort/pagination | `tasks` | lifecycle, filtering, upcoming, cross-user isolation | COMPLETE | none for requested scope |
| Habits | list/create/detail/update/archive, recurrence, check-ins/history/stats/streaks | `habits`, `habit_logs` | weekly recurrence, local date, duplicate check-in, consistency | COMPLETE | none for requested scope |
| Schedules | create/list/update/delete, range and daily/weekly/monthly views | `schedule_entries` | linked time block, update/delete, calendar views | COMPLETE | none for requested scope |
| Activities | chronological scoped activity history | `activity_events` | activity history from stored mutations | COMPLETE | none for requested scope |
| Analytics | daily dashboard, date-window summary, weekly task/habit/goal progress | stored task, habit, goal, schedule, activity tables | real-data dashboard and weekly summary | COMPLETE | none for requested scope |

## Verification results

- [x] Ruff lint and format checks: passed (`67 files already formatted`).
- [x] Migration-backed pytest on isolated PostgreSQL 17: 5 passed.
- [x] Existing database migration: upgraded to `d91c73a0f24b` without resetting the database or volume.
- [x] Running backend and PostgreSQL containers: backend `/health` and `/health/db` returned `healthy`; OpenAPI includes the required feature routes and `/api/v1/dashboard/today`.
- [x] Python compile check: passed.
- [x] Disposable test PostgreSQL container removed after verification; development containers and persistent volume retained.
- [x] Persistent PostgreSQL volume: retained.

## Remaining product boundaries

- Shared-space collaboration endpoints and invitations remain disabled.
- Existing legacy workspace records remain preserved and unassigned until a safe owner mapping is supplied.
- Authentication currently provides password hashing and token lifecycle; email verification, password reset, and rate limiting are not part of this personal-use implementation.
