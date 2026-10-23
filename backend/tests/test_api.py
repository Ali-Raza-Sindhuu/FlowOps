from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def test_register_creates_private_space_and_life_areas(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "start@example.com",
            "password": "a-strong-password-123",
            "display_name": "Starter",
        },
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["space_id"] and payload["access_token"] and payload["refresh_token"]
    headers = {"Authorization": f"Bearer {payload['access_token']}"}
    areas = client.get(f"/api/v1/spaces/{payload['space_id']}/life-areas", headers=headers)
    assert areas.status_code == 200 and len(areas.json()) >= 5
    assert client.get("/api/v1/dashboard/today", headers=headers).status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    assert client.get("/api/v1/users/me", headers=headers).status_code == 200
    assert client.get("/api/v1/spaces", headers=headers).json()[0]["id"] == payload["space_id"]
    assert client.get(f"/api/v1/spaces/{payload['space_id']}", headers=headers).status_code == 200


def test_task_lifecycle_and_space_isolation(client):
    one = client.post(
        "/api/v1/auth/register",
        json={
            "email": "task-one@example.com",
            "password": "a-strong-password-123",
            "display_name": "One",
        },
    ).json()
    two = client.post(
        "/api/v1/auth/register",
        json={
            "email": "task-two@example.com",
            "password": "a-strong-password-123",
            "display_name": "Two",
        },
    ).json()
    h1 = {"Authorization": f"Bearer {one['access_token']}"}
    h2 = {"Authorization": f"Bearer {two['access_token']}"}
    created = client.post(
        f"/api/v1/spaces/{one['space_id']}/tasks", headers=h1, json={"title": "Read", "priority": 3}
    )
    assert created.status_code == 201, created.text
    task_id = created.json()["id"]
    assert (
        client.post(
            f"/api/v1/spaces/{one['space_id']}/tasks/{task_id}/complete", headers=h1
        ).status_code
        == 200
    )
    assert (
        client.post(f"/api/v1/spaces/{one['space_id']}/tasks/{task_id}/reopen", headers=h1).json()[
            "status"
        ]
        == "todo"
    )
    filtered = client.get(
        f"/api/v1/spaces/{one['space_id']}/tasks?status=todo&limit=1&offset=0&sort=priority",
        headers=h1,
    )
    assert filtered.status_code == 200 and len(filtered.json()) == 1
    assert client.get(f"/api/v1/spaces/{one['space_id']}/tasks", headers=h2).status_code == 404


def test_refresh_rotation_revokes_old_token(client):
    user = client.post(
        "/api/v1/auth/register",
        json={
            "email": "refresh@example.com",
            "password": "a-strong-password-123",
            "display_name": "Refresh",
        },
    ).json()
    rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": user["refresh_token"]})
    assert rotated.status_code == 200
    assert (
        client.post(
            "/api/v1/auth/refresh", json={"refresh_token": user["refresh_token"]}
        ).status_code
        == 401
    )


def test_tracker_features_dashboard_and_analytics(client):
    registered = client.post(
        "/api/v1/auth/register",
        json={
            "email": "tracker@example.com",
            "password": "a-strong-password-123",
            "display_name": "Tracker",
            "timezone": "Asia/Karachi",
        },
    ).json()
    headers = {"Authorization": f"Bearer {registered['access_token']}"}
    space = registered["space_id"]
    area = client.post(
        f"/api/v1/spaces/{space}/life-areas",
        headers=headers,
        json={"name": "Learning", "slug": "learning", "sort_order": 8},
    )
    assert area.status_code == 201
    area_id = area.json()["id"]
    assert (
        client.get(f"/api/v1/spaces/{space}/life-areas/{area_id}", headers=headers).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/spaces/{space}/life-areas/{area_id}",
            headers=headers,
            json={"icon": "book"},
        ).json()["icon"]
        == "book"
    )
    assert (
        client.post(
            f"/api/v1/spaces/{space}/life-areas",
            headers=headers,
            json={"name": "Other Learning", "slug": "learning"},
        ).status_code
        == 409
    )
    all_areas = client.get(f"/api/v1/spaces/{space}/life-areas", headers=headers).json()
    reordered = client.put(
        f"/api/v1/spaces/{space}/life-areas/reorder",
        headers=headers,
        json={"area_ids": [entry["id"] for entry in reversed(all_areas)]},
    )
    assert reordered.status_code == 200

    goal = client.post(
        f"/api/v1/spaces/{space}/goals",
        headers=headers,
        json={
            "title": "Finish a course",
            "life_area_id": area_id,
            "target_value": 10,
            "current_value": 3,
            "unit": "lessons",
        },
    )
    assert goal.status_code == 201
    goal_id = goal.json()["id"]
    assert client.get(f"/api/v1/spaces/{space}/goals/{goal_id}", headers=headers).status_code == 200
    assert (
        client.patch(
            f"/api/v1/spaces/{space}/goals/{goal_id}",
            headers=headers,
            json={"current_value": 5},
        ).json()["current_value"]
        == 5
    )
    milestone = client.post(
        f"/api/v1/spaces/{space}/goals/{goal_id}/milestones",
        headers=headers,
        json={"title": "Complete chapter one"},
    )
    assert milestone.status_code == 201
    assert (
        client.post(
            f"/api/v1/spaces/{space}/milestones/{milestone.json()['id']}/complete",
            headers=headers,
        ).status_code
        == 200
    )

    now_local = datetime.now(ZoneInfo("Asia/Karachi"))
    due_at = (now_local + timedelta(minutes=20)).isoformat()
    task = client.post(
        f"/api/v1/spaces/{space}/tasks",
        headers=headers,
        json={
            "title": "Study today",
            "life_area_id": area_id,
            "goal_id": goal_id,
            "due_at": due_at,
        },
    )
    assert task.status_code == 201
    task_id = task.json()["id"]
    assert client.get(f"/api/v1/spaces/{space}/tasks/{task_id}", headers=headers).status_code == 200
    assert task_id in [
        item["id"]
        for item in client.get(f"/api/v1/spaces/{space}/tasks/upcoming", headers=headers).json()
    ]

    today = now_local.date()
    habit = client.post(
        f"/api/v1/spaces/{space}/habits",
        headers=headers,
        json={"name": "Read", "recurrence": "weekly", "weekdays": [today.weekday()]},
    )
    assert habit.status_code == 201
    habit_id = habit.json()["id"]
    assert (
        client.patch(
            f"/api/v1/spaces/{space}/habits/{habit_id}",
            headers=headers,
            json={"name": "Read daily"},
        ).json()["name"]
        == "Read daily"
    )
    checkin = {"local_date": today.isoformat(), "status": "completed"}
    assert (
        client.post(
            f"/api/v1/spaces/{space}/habits/{habit_id}/check-ins", headers=headers, json=checkin
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/spaces/{space}/habits/{habit_id}/check-ins", headers=headers, json=checkin
        ).status_code
        == 409
    )
    assert (
        client.get(f"/api/v1/spaces/{space}/habits/{habit_id}/stats", headers=headers).json()[
            "completion_rate"
        ]
        > 0
    )
    assert (
        len(
            client.get(
                f"/api/v1/spaces/{space}/habits/{habit_id}/check-ins", headers=headers
            ).json()
        )
        == 1
    )

    starts = now_local.replace(hour=9, minute=0, second=0, microsecond=0)
    schedule = client.post(
        f"/api/v1/spaces/{space}/schedule",
        headers=headers,
        json={
            "title": "Study block",
            "task_id": task_id,
            "starts_at": starts.isoformat(),
            "ends_at": (starts + timedelta(hours=1)).isoformat(),
            "timezone": "Asia/Karachi",
        },
    )
    assert schedule.status_code == 201
    schedule_id = schedule.json()["id"]
    assert (
        client.patch(
            f"/api/v1/spaces/{space}/schedule/{schedule_id}",
            headers=headers,
            json={"notes": "Study notes"},
        ).json()["notes"]
        == "Study notes"
    )
    assert (
        client.get(
            f"/api/v1/spaces/{space}/schedule/views/weekly?on={today.isoformat()}", headers=headers
        ).status_code
        == 200
    )
    for view in ("daily", "monthly"):
        assert (
            client.get(
                f"/api/v1/spaces/{space}/schedule/views/{view}?on={today.isoformat()}",
                headers=headers,
            ).status_code
            == 200
        )

    dashboard = client.get("/api/v1/dashboard/today", headers=headers)
    assert dashboard.status_code == 200
    assert task_id in [item["id"] for item in dashboard.json()["tasks"]]
    assert len(dashboard.json()["scheduled"]) == 1
    assert client.get(f"/api/v1/spaces/{space}/activities", headers=headers).json()
    weekly = client.get(
        f"/api/v1/spaces/{space}/analytics/weekly?week_start="
        f"{(today - timedelta(days=today.weekday())).isoformat()}",
        headers=headers,
    )
    assert weekly.status_code == 200
    assert weekly.json()["habit_check_ins_completed"] == 1
    assert (
        client.get(f"/api/v1/spaces/{space}/analytics/summary?days=7", headers=headers).status_code
        == 200
    )
    assert (
        client.delete(f"/api/v1/spaces/{space}/schedule/{schedule_id}", headers=headers).status_code
        == 204
    )
    assert (
        client.delete(f"/api/v1/spaces/{space}/habits/{habit_id}", headers=headers).status_code
        == 204
    )
    assert (
        client.delete(f"/api/v1/spaces/{space}/tasks/{task_id}", headers=headers).status_code == 204
    )
    assert (
        client.delete(f"/api/v1/spaces/{space}/goals/{goal_id}", headers=headers).status_code == 204
    )
    assert (
        client.delete(f"/api/v1/spaces/{space}/life-areas/{area_id}", headers=headers).status_code
        == 204
    )


def test_invalid_timezone_and_private_profile_preferences(client):
    invalid = client.post(
        "/api/v1/auth/register",
        json={
            "email": "timezone@example.com",
            "password": "a-strong-password-123",
            "display_name": "Timezone",
            "timezone": "Not/A_Zone",
        },
    )
    assert invalid.status_code == 422
    user = client.post(
        "/api/v1/auth/register",
        json={
            "email": "prefs@example.com",
            "password": "a-strong-password-123",
            "display_name": "Prefs",
        },
    ).json()
    headers = {"Authorization": f"Bearer {user['access_token']}"}
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "prefs@example.com", "password": "a-strong-password-123"},
        ).status_code
        == 200
    )
    update = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"timezone": "Asia/Karachi", "preferences": {"week_starts_on": "monday"}},
    )
    assert update.status_code == 200
    assert update.json()["preferences"]["week_starts_on"] == "monday"
    assert (
        client.post(
            "/api/v1/auth/logout",
            headers=headers,
            json={"refresh_token": user["refresh_token"]},
        ).status_code
        == 204
    )
