# FlowOps frontend

Next.js App Router frontend for the personal FlowOps API. The interface follows the supplied dark operations-dashboard references: compact left navigation, charcoal panels, warm orange accents, dense progress tables, task columns, charts, and restrained status colors. Cybersecurity-specific labels and data visualizations have been translated into personal goals, tasks, habits, and activity.

The UI uses locally bundled Inter weights for a clean, compact product feel; no font CDN is needed at runtime. Shared authenticated user and space data, loading state, and API errors live in a Redux Toolkit store. Each feature screen is kept in its own `src/components/pages/*-screen.tsx` module, while shared layout primitives live in `src/components/ui.tsx`.

## Run locally

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open <http://localhost:3000>. The Next.js rewrite proxies `/api/*` to `http://localhost:8000` by default, so browser requests remain same-origin. To point at a different backend, set `FLOWOPS_BACKEND_URL` in `.env.local`. `NEXT_PUBLIC_API_BASE_URL` defaults to `/api/v1`.

The FastAPI and PostgreSQL services should be running from the repository root with `docker compose up`. Auth tokens are kept in browser `sessionStorage` for the current tab session, sent as bearer headers, and the refresh token is rotated after an access token expires. Logout attempts backend revocation and clears the local session even when the API is unavailable.

## Routes

| Route | Screen |
| --- | --- |
| `/dashboard` | Daily task and habit summary, real weekly completion chart, goals, schedule |
| `/areas` | Life area cards and area creation/archive |
| `/goals` | Progress table and goal creation/archive |
| `/tasks` | Filterable status board, task creation, completion, reopen, deletion |
| `/habits` | Daily routines, check-ins, skipped days, recurrence setup |
| `/calendar` | Weekly time grid and schedule creation/deletion |
| `/activity` | Chronological stored activity and completion metrics |
| `/analytics` | Weekly tasks, habit consistency, goal progress, completion table |
| `/settings` | Profile, timezone, and private-space details |
| `/login`, `/register` | Backend authentication and onboarding |

## Reference image mapping

All five root references were opened and visually reviewed before implementation. They show photographed CY·FOCUS cybersecurity mockups; the app shell, sizing, restrained charcoal palette, warm orange accent, compact navigation, cards, tables, columns, and empty states were adapted to FlowOps rather than copying their security content.

| Reference | FlowOps screen | Captured implementation |
| --- | --- | --- |
| `page_1.webp` — overview metrics, map, activity | Dashboard | [`dashboard.png`](screenshots/dashboard.png) |
| `page_2.webp` — compliance table and progress | Goals table and progress | [`goals.png`](screenshots/goals.png) |
| `page_3.webp` — findings board | Task status board | [`tasks.png`](screenshots/tasks.png) |
| `page_4.webp` — record detail with chart panels | Analytics and goal progress | [`analytics.png`](screenshots/analytics.png) |
| `page_5.webp` — filtered empty state | Habit empty state | [`habits-empty.png`](screenshots/habits-empty.png) |

Additional captures include populated habits, areas, calendar, activity, settings, login, registration, and 390px dashboard/tasks layouts in `screenshots/`.

## API coverage and limits

Dashboard, areas, goals, milestones, tasks, habits and history, schedules, activity, analytics, profile, and auth screens use live endpoints from the backend OpenAPI. Loading, API errors, empty states, form validation, and success outcomes reflect real responses. The backend exposes milestone creation/list/completion but not milestone edit/delete. It also has no email verification or password recovery endpoints. Schedule events and task cards can be edited through the APIs that are present.

## Checks

```powershell
npm run lint
npm run build
```

For visual review, run the dev server and compare `/dashboard`, `/goals`, `/tasks`, `/analytics`, and `/habits` with `page_1.webp` through `page_5.webp` in the repository root. The references are photographed device mockups at 1024×768; the implementation targets their flat app screens and adapts the grid and navigation for mobile. Browser captures were made at 1024×768 and 390×844; dashboard and task pages were checked for horizontal overflow on mobile. The browser run exercised task create/edit/complete, milestone create/complete, and habit check-in against the live API.
