# FlowOps backend

FlowOps is a synchronous FastAPI and PostgreSQL API for a private personal life system. Data is grouped by space and every user starts with a private space; space memberships are authorization boundaries. Shared space creation and invitations are intentionally not exposed yet.

## Run with Docker

Copy `backend/.env.example` to the repository root as `.env`, set a unique random `JWT_SECRET` (32+ random bytes), and configure the PostgreSQL password. Keep `.env` private. Then run from the repository root:

```sh
docker compose up --build
```

The backend waits for PostgreSQL, applies additive Alembic migrations, and starts with reload enabled. PostgreSQL uses the persistent `postgres_data` volume. The API is at `http://localhost:8000`; OpenAPI docs are at `/docs`.

For isolated PostgreSQL integration tests, run `docker compose --profile test run --rm tests`. The test profile uses a separate disposable PostgreSQL service. For local development, install `backend/requirements.txt`, set `DATABASE_URL`, `JWT_SECRET`, and `FLOWOPS_TEST_DATABASE_URL` to a dedicated test database, then run `pytest backend/tests`.

## API routes

Application routes use `/api/v1`; health routes are `/health` and `/health/db`.

| Area | Routes |
| --- | --- |
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` |
| Users | `GET/PATCH /users/me` |
| Spaces | `GET /spaces`, `GET /spaces/{space_id}` |
| Areas | `GET/POST /spaces/{space_id}/life-areas`, `GET/PATCH/DELETE /spaces/{space_id}/life-areas/{id}`, `PUT /spaces/{space_id}/life-areas/reorder` |
| Goals | `GET/POST /spaces/{space_id}/goals`, `GET/PATCH/DELETE /spaces/{space_id}/goals/{id}`, `GET/POST /spaces/{space_id}/goals/{id}/milestones`, `POST /spaces/{space_id}/milestones/{id}/complete` |
| Tasks | `GET/POST /spaces/{space_id}/tasks`, `GET/PATCH/DELETE /spaces/{space_id}/tasks/{id}`, `GET /spaces/{space_id}/tasks/overdue`, `GET /spaces/{space_id}/tasks/upcoming`, `POST /spaces/{space_id}/tasks/{id}/complete`, `POST /spaces/{space_id}/tasks/{id}/reopen` |
| Habits | `GET/POST /spaces/{space_id}/habits`, `GET/PATCH/DELETE /spaces/{space_id}/habits/{id}`, `POST /spaces/{space_id}/habits/{id}/check-ins`, `GET /spaces/{space_id}/habits/{id}/check-ins`, `GET /spaces/{space_id}/habits/{id}/stats` |
| Schedules | `GET/POST /spaces/{space_id}/schedule`, `PATCH/DELETE /spaces/{space_id}/schedule/{id}`, `GET /spaces/{space_id}/schedule/views/{daily|weekly|monthly}?on=...` |
| Activities | `GET /spaces/{space_id}/activities` |
| Dashboard and analytics | `GET /dashboard/today`, `GET /spaces/{space_id}/analytics/summary?days=7`, `GET /spaces/{space_id}/analytics/weekly` |

Registration example:

```json
{"email":"you@example.com","password":"a-long-unique-password","display_name":"Alex","timezone":"Asia/Karachi"}
```

The response includes a bearer access token, refresh token, profile, and `space_id`. Send the access token as `Authorization: Bearer <access_token>`. Refresh rotates the supplied refresh token; logout revokes it. Duplicate emails and habit check-ins return conflict errors.

Task example:

```json
{"title":"Review lecture notes","life_area_id":null,"goal_id":null,"priority":2,"due_at":"2026-10-24T18:00:00+05:00"}
```

Task lists support `status`, `due_before`, `limit`, `offset`, and `sort` (`due_at`, `priority`, or `created_at`). Dashboard and habit check-ins use the profile timezone for local calendar days. Schedule timestamps and query ranges must include offsets. Schedule period views calculate local day, week, or month boundaries from the profile timezone.

## Data and migrations

The original `b9ea19e777d5` workspace migration remains in history. The next migration uses explicit PostgreSQL DDL to create the identity and life OS tables without renaming or dropping `workspaces`; later revisions add preferences and check constraints. Existing workspace rows have no user owner, so attaching them to accounts automatically would violate privacy. They remain for an explicit future data migration. Schema changes use Alembic; application startup does not create tables.

All resource routes require authentication and authorized space membership. Shared space invitation/management, email verification, password reset, rate limiting, and notifications are not implemented. Habit recurrence rules are stored and check-in stats report recorded logs; `current_streak` reports consecutive completion through today. Analytics operate on real stored tasks, goals, and activity events.
