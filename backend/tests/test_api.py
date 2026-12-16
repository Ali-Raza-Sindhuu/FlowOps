from datetime import date, timedelta

import pytest

API = "/api/v1"


@pytest.fixture(scope="module")
def owner(client):
    session = client.post(f"{API}/auth/personal-session").json()
    headers = {"Authorization": f"Bearer {session['access_token']}"}
    space_id = client.get(f"{API}/spaces", headers=headers).json()[0]["id"]
    return headers, space_id


def _other_user_headers(client) -> dict[str, str]:
    """A second account that must never see the owner's money."""
    from app.core.database import get_db
    from app.main import app
    from app.models import User
    from app.modules.auth.service import issue_tokens
    from app.modules.spaces.service import create_personal_space

    db = next(app.dependency_overrides[get_db]())
    user = User(email="intruder@example.com", password_hash="x", display_name="Intruder")
    db.add(user)
    db.flush()
    create_personal_space(db, user)
    tokens = issue_tokens(user, db)
    db.commit()
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_personal_session_opens_one_owner_space(client):
    first = client.post(f"{API}/auth/personal-session").json()
    second = client.post(f"{API}/auth/personal-session").json()
    assert first["access_token"] and second["access_token"]
    assert first["user"]["id"] == second["user"]["id"]
    headers = {"Authorization": f"Bearer {second['access_token']}"}
    assert client.get(f"{API}/auth/me", headers=headers).status_code == 200
    spaces = client.get(f"{API}/spaces", headers=headers).json()
    assert len(spaces) == 1 and spaces[0]["kind"] == "personal"


def test_sign_in_and_old_module_routes_are_gone(client, owner):
    headers, space_id = owner
    assert client.post(f"{API}/auth/login", json={}).status_code in (404, 405)
    assert client.post(f"{API}/auth/register", json={}).status_code in (404, 405)
    for path in ("goals", "tasks", "habits", "life-areas", "activities"):
        assert client.get(f"{API}/spaces/{space_id}/{path}", headers=headers).status_code == 404


def test_categories_get_unique_slugs_and_keep_icons(client, owner):
    headers, space_id = owner
    url = f"{API}/spaces/{space_id}/expense-categories"
    one = client.post(url, headers=headers, json={"name": "Food & Dining", "icon": "utensils"})
    two = client.post(url, headers=headers, json={"name": "Food & Dining"})
    assert one.status_code == two.status_code == 201
    assert one.json()["slug"] == "food-dining" and two.json()["slug"] == "food-dining-2"
    renamed = client.patch(
        f"{url}/{one.json()['id']}", headers=headers, json={"name": "Eating out", "icon": "coffee"}
    ).json()
    assert renamed["slug"] == "eating-out" and renamed["icon"] == "coffee"
    assert client.delete(f"{url}/{two.json()['id']}", headers=headers).status_code == 204
    assert all(row["id"] != two.json()["id"] for row in client.get(url, headers=headers).json())


def test_expenses_summary_adds_up(client, owner):
    headers, space_id = owner
    today = date.today()
    start = today.replace(day=1)
    category = client.post(
        f"{API}/spaces/{space_id}/expense-categories",
        headers=headers,
        json={"name": "Transport", "monthly_budget": 1000},
    ).json()
    url = f"{API}/spaces/{space_id}/expenses"
    rows = [
        {
            "description": "Rickshaw",
            "amount": 350,
            "spent_on": today.isoformat(),
            "payment_method": "cash",
            "category_id": category["id"],
        },
        {
            "description": "Bus pass",
            "amount": 900.5,
            "spent_on": start.isoformat(),
            "payment_method": "card",
            "category_id": category["id"],
        },
        {
            "description": "Snacks",
            "amount": 120,
            "spent_on": today.isoformat(),
            "payment_method": "wallet",
        },
    ]
    created = [client.post(url, headers=headers, json=row) for row in rows]
    assert all(response.status_code == 201 for response in created)

    bad = {"description": "x", "amount": 5, "spent_on": today.isoformat()}
    assert client.post(url, headers=headers, json={**bad, "amount": -5}).status_code == 422
    assert (
        client.post(url, headers=headers, json={**bad, "payment_method": "crypto"}).status_code
        == 422
    )

    summary = client.get(
        f"{url}/summary?from={start.isoformat()}&to={today.isoformat()}", headers=headers
    ).json()
    assert summary["total"] == pytest.approx(1370.5)
    assert summary["count"] == 3
    assert len(summary["by_day"]) == summary["days"]
    assert sum(item["total"] for item in summary["by_category"]) == pytest.approx(1370.5)
    transport = next(i for i in summary["by_category"] if i["category_id"] == category["id"])
    assert transport["total"] == pytest.approx(1250.5) and transport["monthly_budget"] == 1000

    snack = created[2].json()
    assert (
        client.patch(f"{url}/{snack['id']}", headers=headers, json={"amount": 200}).json()["amount"]
        == 200
    )
    assert client.delete(f"{url}/{snack['id']}", headers=headers).status_code == 204
    assert len(client.get(f"{url}?search=bus", headers=headers).json()) == 1


def test_income_tracks_pocket_money(client, owner):
    headers, space_id = owner
    today = date.today()
    start = today.replace(day=1)
    url = f"{API}/spaces/{space_id}/income"
    pocket = {"source": "Pocket money", "amount": 500, "frequency": "daily"}
    assert (
        client.post(
            url, headers=headers, json={**pocket, "received_on": today.isoformat()}
        ).status_code
        == 201
    )
    assert (
        client.post(
            url, headers=headers, json={**pocket, "received_on": start.isoformat()}
        ).status_code
        == 201
    )
    gift = client.post(
        url,
        headers=headers,
        json={
            "source": "Eid money",
            "amount": 2000,
            "received_on": today.isoformat(),
            "frequency": "one_time",
        },
    ).json()
    assert (
        client.post(
            url,
            headers=headers,
            json={**pocket, "received_on": today.isoformat(), "frequency": "hourly"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            url, headers=headers, json={**pocket, "received_on": today.isoformat(), "amount": 0}
        ).status_code
        == 422
    )

    summary = client.get(
        f"{url}/summary?from={start.isoformat()}&to={today.isoformat()}", headers=headers
    ).json()
    expected_pocket = 500 if start == today else 1000
    by_source = {item["source"]: item for item in summary["by_source"]}
    assert by_source["Pocket money"]["total"] == pytest.approx(
        expected_pocket + (500 if start == today else 0)
    )
    assert summary["total"] == pytest.approx(3000)
    assert client.delete(f"{url}/{gift['id']}", headers=headers).status_code == 204


def test_savings_goal_progress_and_auto_achieve(client, owner):
    headers, space_id = owner
    today = date.today()
    goals = f"{API}/spaces/{space_id}/savings-goals"
    gift = client.post(
        goals,
        headers=headers,
        json={
            "title": "Bilal's birthday gift",
            "target_amount": 15000,
            "target_date": (today + timedelta(days=60)).isoformat(),
        },
    ).json()
    cushion = client.post(
        goals, headers=headers, json={"title": "Emergency cushion", "target_amount": 5000}
    ).json()
    assert (
        client.post(goals, headers=headers, json={"title": "Bad", "target_amount": 0}).status_code
        == 422
    )
    assert (
        client.post(
            goals, headers=headers, json={"title": "Bad", "target_amount": 10, "status": "nope"}
        ).status_code
        == 422
    )

    add = f"{goals}/{gift['id']}/contributions"
    client.post(add, headers=headers, json={"amount": 5000, "happened_on": today.isoformat()})
    second = client.post(
        add, headers=headers, json={"amount": 3000, "happened_on": today.isoformat()}
    ).json()
    client.post(
        add,
        headers=headers,
        json={"amount": -500, "happened_on": today.isoformat(), "note": "took some back"},
    )
    assert second["goal"]["saved_amount"] == pytest.approx(8000)

    current = client.get(f"{goals}/{gift['id']}", headers=headers).json()
    assert current["saved_amount"] == pytest.approx(7500)
    assert current["remaining_amount"] == pytest.approx(7500)
    assert current["progress"] == pytest.approx(50.0)
    assert current["per_week_needed"] is not None and current["status"] == "active"

    client.post(
        f"{goals}/{cushion['id']}/contributions",
        headers=headers,
        json={"amount": 5000, "happened_on": today.isoformat()},
    )
    assert client.get(f"{goals}/{cushion['id']}", headers=headers).json()["status"] == "achieved"

    summary = client.get(f"{API}/spaces/{space_id}/savings/summary", headers=headers).json()
    assert summary["saved_total"] == pytest.approx(12500)
    assert summary["achieved_goals"] == 1

    assert (
        client.delete(
            f"{API}/spaces/{space_id}/savings-contributions/{second['id']}", headers=headers
        ).status_code
        == 204
    )
    assert client.get(f"{goals}/{gift['id']}", headers=headers).json()[
        "saved_amount"
    ] == pytest.approx(4500)


def test_accounts_track_balances_and_transfers(client, owner):
    headers, space_id = owner
    base = f"{API}/spaces/{space_id}"
    today = date.today().isoformat()
    naya = client.post(f"{base}/accounts", headers=headers,
                       json={"name": "NayaPay", "kind": "wallet", "opening_balance": "5000"})
    meezan = client.post(f"{base}/accounts", headers=headers,
                         json={"name": "Meezan Bank", "opening_balance": "20000"})
    assert naya.status_code == meezan.status_code == 201
    naya_id, meezan_id = naya.json()["id"], meezan.json()["id"]
    assert naya.json()["balance"] == 5000 and meezan.json()["kind"] == "bank"

    income = client.post(f"{base}/income", headers=headers, json={
        "source": "Pocket money", "amount": "1000", "received_on": today, "account_id": naya_id})
    expense = client.post(f"{base}/expenses", headers=headers, json={
        "description": "Lunch", "amount": "300", "spent_on": today, "account_id": naya_id})
    assert income.status_code == expense.status_code == 201
    assert expense.json()["account_id"] == naya_id

    transfer = client.post(f"{base}/transfers", headers=headers, json={
        "from_account_id": naya_id, "to_account_id": meezan_id, "amount": "2000", "happened_on": today})
    assert transfer.status_code == 201
    same = client.post(f"{base}/transfers", headers=headers, json={
        "from_account_id": naya_id, "to_account_id": naya_id, "amount": "1", "happened_on": today})
    assert same.status_code == 422

    summary = client.get(f"{base}/accounts/summary", headers=headers).json()
    balances = {item["name"]: item for item in summary["accounts"]}
    assert balances["NayaPay"]["balance"] == 5000 + 1000 - 300 - 2000
    assert balances["Meezan Bank"]["balance"] == 22000
    assert summary["total_balance"] == 25700 and summary["opening_total"] == 25000
    assert balances["NayaPay"]["month_in"] == 1000 and balances["NayaPay"]["month_out"] == 2300
    # Overall in/out leaves out money moved between the person's own accounts.
    assert summary["month_in"] == 1000 and summary["month_out"] == 300
    # Money already there before this month counts as carried over, not as this month's income.
    assert summary["carried_over"] == 25000

    ledger = client.get(f"{base}/accounts/{naya_id}/activity", headers=headers).json()
    assert ledger["balance"] == 3700
    assert [entry["kind"] for entry in ledger["entries"]][-1] == "opening"
    assert ledger["entries"][0]["balance_after"] == 3700

    # Changing the starting balance moves the current balance by the same amount.
    patched = client.patch(f"{base}/accounts/{naya_id}", headers=headers, json={"opening_balance": "6000"})
    assert patched.json()["balance"] == 4700

    # Deleting a transfer gives the money back; archiving hides the account but keeps entries.
    client.delete(f"{base}/transfers/{transfer.json()['id']}", headers=headers)
    assert client.get(f"{base}/accounts/summary", headers=headers).json()["total_balance"] == 26700
    assert client.delete(f"{base}/accounts/{meezan_id}", headers=headers).status_code == 204
    names = [item["name"] for item in client.get(f"{base}/accounts", headers=headers).json()]
    assert names == ["NayaPay"]

    bad = client.post(f"{base}/expenses", headers=headers, json={
        "description": "x", "amount": "1", "spent_on": today,
        "account_id": "00000000-0000-0000-0000-000000000000"})
    assert bad.status_code == 404


def test_saving_fills_goals_in_priority_order_and_moves_money(client, owner):
    headers, space_id = owner
    base = f"{API}/spaces/{space_id}"
    today = date.today().isoformat()
    spend = client.post(f"{base}/accounts", headers=headers,
                        json={"name": "SadaPay", "kind": "wallet", "opening_balance": "3000"}).json()
    vault = client.post(f"{base}/accounts", headers=headers,
                        json={"name": "Savings pot", "kind": "wallet", "is_savings": True}).json()
    assert vault["is_savings"] is True and spend["is_savings"] is False

    for goal in client.get(f"{base}/savings-goals", headers=headers).json():
        client.delete(f"{base}/savings-goals/{goal['id']}", headers=headers)
    gift = client.post(f"{base}/savings-goals", headers=headers,
                       json={"title": "Gift", "target_amount": "500"}).json()
    trip = client.post(f"{base}/savings-goals", headers=headers,
                       json={"title": "Trip", "target_amount": "2000"}).json()
    ordered = client.put(f"{base}/savings-goals/order", headers=headers,
                         json={"ids": [trip["id"], gift["id"]]})
    assert [goal["title"] for goal in ordered.json()] == ["Trip", "Gift"]
    assert client.put(f"{base}/savings-goals/order", headers=headers,
                      json={"ids": [trip["id"], trip["id"]]}).status_code == 422

    move = {"amount": "2300", "happened_on": today,
            "from_account_id": spend["id"], "to_account_id": vault["id"]}
    preview = client.post(f"{base}/savings/allocate", headers=headers, json={**move, "preview": True}).json()
    assert [(item["title"], item["amount"]) for item in preview["allocations"]] == [("Trip", 2000), ("Gift", 300)]
    assert preview["transfer_id"] is None
    assert client.get(f"{base}/savings/summary", headers=headers).json()["saved_total"] == 0

    done = client.post(f"{base}/savings/allocate", headers=headers, json=move).json()
    assert done["transfer_id"] and done["unassigned"] == 0
    goals = {goal["title"]: goal for goal in client.get(f"{base}/savings-goals", headers=headers).json()}
    assert goals["Trip"]["status"] == "achieved" and goals["Gift"]["saved_amount"] == 300
    money = client.get(f"{base}/accounts/summary", headers=headers).json()
    balances = {item["name"]: item["balance"] for item in money["accounts"]}
    assert balances["SadaPay"] == 700 and balances["Savings pot"] == 2300
    assert money["savings_balance"] == 2300
    # Moving money into a savings wallet is saving, not spending, and the month still adds up.
    assert money["month_to_savings"] == 2300 and money["month_spent_from_savings"] == 0
    assert round(money["carried_over"] + money["month_received"] - money["month_spent"]
                 - money["month_to_savings"], 2) == money["spendable_balance"]

    # More than every goal still needs: the rest waits in the wallet, not tied to a goal.
    extra = client.post(f"{base}/savings/allocate", headers=headers, json={
        "amount": "400", "happened_on": today, "to_account_id": vault["id"], "preview": True}).json()
    assert extra["allocations"] == [{"goal_id": gift["id"], "title": "Gift", "kind": "goal", "amount": 200}]
    assert extra["unassigned"] == 200

    # Deleting the transfer undoes the whole move, and the trip is back to saving.
    client.delete(f"{base}/transfers/{done['transfer_id']}", headers=headers)
    goals = {goal["title"]: goal for goal in client.get(f"{base}/savings-goals", headers=headers).json()}
    assert goals["Trip"]["saved_amount"] == 0 and goals["Trip"]["status"] == "active"
    assert client.post(f"{base}/savings/allocate", headers=headers, json={
        "amount": "1", "happened_on": today, "from_account_id": spend["id"]}).status_code == 422


def test_monthly_musts_are_filled_first_and_restart_each_month(client, owner):
    headers, space_id = owner
    base = f"{API}/spaces/{space_id}"
    today = date.today()
    for goal in client.get(f"{base}/savings-goals", headers=headers).json():
        client.delete(f"{base}/savings-goals/{goal['id']}", headers=headers)
    bike = client.post(f"{base}/savings-goals", headers=headers,
                       json={"title": "Bike", "target_amount": "5000"}).json()
    fees = client.post(f"{base}/savings-goals", headers=headers,
                       json={"title": "Course fee", "kind": "monthly", "target_amount": "1000"}).json()
    assert fees["kind"] == "monthly" and fees["target_date"] is None
    assert client.post(f"{base}/savings-goals", headers=headers,
                       json={"title": "x", "kind": "weekly", "target_amount": "1"}).status_code == 422
    # The bike ranks first, but the monthly must is still filled before it.
    client.put(f"{base}/savings-goals/order", headers=headers, json={"ids": [bike["id"], fees["id"]]})
    split = client.post(f"{base}/savings/allocate", headers=headers,
                        json={"amount": "1500", "happened_on": today.isoformat()}).json()
    assert [(item["title"], item["amount"]) for item in split["allocations"]] == [("Course fee", 1000), ("Bike", 500)]

    goals = {goal["title"]: goal for goal in client.get(f"{base}/savings-goals", headers=headers).json()}
    assert goals["Course fee"]["status"] == "active" and goals["Course fee"]["progress"] == 100
    assert goals["Course fee"]["remaining_amount"] == 0
    summary = client.get(f"{base}/savings/summary", headers=headers).json()
    assert summary["monthly_required"] == 1000 and summary["monthly_due"] == 0
    assert summary["target_total"] == 5000 and summary["saved_total"] == 1500

    # Next month the must is due again; this month's amount does not carry over.
    next_month = (today.replace(day=1) + timedelta(days=32)).replace(day=1).isoformat()
    later = client.post(f"{base}/savings/allocate", headers=headers,
                        json={"amount": "300", "happened_on": next_month, "preview": True}).json()
    assert later["allocations"] == [{"goal_id": fees["id"], "title": "Course fee", "kind": "monthly", "amount": 300}]


def test_nightly_sweep_suggests_moves_that_wait_for_confirmation(client, owner):
    headers, space_id = owner
    base = f"{API}/spaces/{space_id}"
    vault = client.post(f"{base}/accounts", headers=headers,
                        json={"name": "Meezan savings", "is_savings": True}).json()
    client.patch(f"{API}/users/me", headers=headers,
                 json={"preferences": {"sweep_account_id": vault["id"]}})
    accounts = client.get(f"{base}/accounts", headers=headers).json()
    holding = {a["id"]: a["balance"] for a in accounts if not a["is_savings"] and a["balance"] > 0}
    assert holding, "the earlier tests leave money in everyday accounts"

    first = client.get(f"{base}/notifications", headers=headers).json()
    again = client.get(f"{base}/notifications", headers=headers).json()
    assert len(first["items"]) == len(again["items"]) == 1  # one suggestion a day
    sweep = first["items"][0]
    assert sweep["kind"] == "sweep" and not sweep["read"]
    assert {a["from_account_id"]: a["amount"] for a in sweep["actions"]} == holding
    assert {a["to_account_id"] for a in sweep["actions"]} == {vault["id"]}
    assert first["pending"] == len(holding)

    # Nothing has moved yet.
    assert client.get(f"{base}/accounts/summary", headers=headers).json()["accounts"][-1]["balance"] == 0
    step, *rest = sweep["actions"]
    done = client.post(f"{base}/notification-actions/{step['id']}/confirm", headers=headers)
    assert done.status_code == 200 and done.json()["amount"] == step["amount"]
    assert client.post(f"{base}/notification-actions/{step['id']}/confirm", headers=headers).status_code == 409
    balances = {a["id"]: a["balance"] for a in client.get(f"{base}/accounts", headers=headers).json()}
    assert balances[step["from_account_id"]] == 0 and balances[vault["id"]] == step["amount"]

    if rest:
        # A move never takes more than the account holds by then.
        source = rest[0]["from_account_id"]
        client.post(f"{base}/expenses", headers=headers, json={
            "description": "Snack", "amount": "1", "spent_on": date.today().isoformat(), "account_id": source})
        moved = client.post(f"{base}/notification-actions/{rest[0]['id']}/confirm", headers=headers).json()
        assert moved["amount"] == round(rest[0]["amount"] - 1, 2)
        for other in rest[1:]:
            assert client.post(f"{base}/notification-actions/{other['id']}/dismiss", headers=headers).json()["status"] == "dismissed"
    after = client.get(f"{base}/notifications", headers=headers).json()
    assert after["pending"] == 0

    # Choosing another savings wallet later in the day sends today's waiting moves there instead.
    other = client.post(f"{base}/accounts", headers=headers,
                        json={"name": "Wallet two", "kind": "wallet", "opening_balance": "40"}).json()
    from app.core.database import get_db
    from app.main import app
    from app.models import Notification, NotificationAction
    db = next(app.dependency_overrides[get_db]())
    notice = db.query(Notification).one()
    db.add(NotificationAction(notification_id=notice.id, from_account_id=other["id"],
                              to_account_id=vault["id"], amount=40))
    db.commit()
    second = client.post(f"{base}/accounts", headers=headers,
                         json={"name": "Second vault", "is_savings": True}).json()
    client.patch(f"{API}/users/me", headers=headers, json={"preferences": {"sweep_account_id": second["id"]}})
    moved = client.get(f"{base}/notifications", headers=headers).json()["items"][0]
    waiting = [a for a in moved["actions"] if a["status"] == "pending"]
    assert waiting and {a["to_account_id"] for a in waiting} == {second["id"]}
    assert "Second vault" in moved["title"]
    assert client.post(f"{base}/notifications/read", headers=headers).status_code == 204
    assert client.get(f"{base}/notifications", headers=headers).json()["unread"] == 0



def test_another_account_cannot_see_the_owners_money(client, owner):
    _, space_id = owner
    intruder = _other_user_headers(client)
    for path in (
        "expenses", "income", "savings-goals", "expense-categories", "savings/summary",
        "accounts", "accounts/summary", "transfers", "notifications",
    ):
        assert client.get(f"{API}/spaces/{space_id}/{path}", headers=intruder).status_code == 404
