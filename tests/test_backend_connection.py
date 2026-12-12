import re
from datetime import datetime

from database import queries
from database.db import SAMPLE_EXPENSES, create_user, get_db, get_user_by_email

DEMO = {"email": "demo@spendly.com", "password": "demo123"}


def demo_id():
    return get_user_by_email(DEMO["email"])["id"]


def new_user(email="new@example.com"):
    return create_user("New Person", email, "password123")


def add_expense(user_id, amount, category="Food", day="2026-01-01", description="x"):
    conn = get_db()
    try:
        with conn:
            conn.execute(
                "INSERT INTO expenses (user_id, amount, category, date, description) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, amount, category, day, description),
            )
    finally:
        conn.close()


def stat_values(html):
    return re.findall(r'class="profile-stat__value">([^<]*)<', html)


def body_rows(html):
    body = html.split("<tbody>")[1].split("</tbody>")[0]
    return re.findall(r"<tr>(.*?)</tr>", body, re.S)


# ---- Unit tests ----


def test_get_user_by_id(app_module):
    user = queries.get_user_by_id(demo_id())
    assert user["name"] == "Demo User"
    assert user["email"] == DEMO["email"]
    datetime.strptime(user["member_since"], "%B %Y")


def test_get_user_by_id_missing(app_module):
    assert queries.get_user_by_id(9999) is None


def test_member_since_is_month_and_year(app_module):
    user_id = new_user()
    conn = get_db()
    try:
        with conn:
            conn.execute(
                "UPDATE users SET created_at = ? WHERE id = ?",
                ("2026-01-15 10:00:00", user_id),
            )
    finally:
        conn.close()
    assert queries.get_user_by_id(user_id)["member_since"] == "January 2026"


def test_summary_stats_with_expenses(app_module):
    assert queries.get_summary_stats(demo_id()) == {
        "total_spent": 6920.0,
        "transaction_count": 8,
        "top_category": "Bills",
    }


def test_summary_stats_without_expenses(app_module):
    assert queries.get_summary_stats(new_user()) == {
        "total_spent": 0,
        "transaction_count": 0,
        "top_category": "—",
    }


def test_recent_transactions_newest_first(app_module):
    rows = queries.get_recent_transactions(demo_id())
    assert [r["description"] for r in rows] == [e[2] for e in reversed(SAMPLE_EXPENSES)]
    assert [r["date"] for r in rows] == sorted((r["date"] for r in rows), reverse=True)
    assert set(rows[0]) == {"date", "description", "category", "amount"}


def test_recent_transactions_without_expenses(app_module):
    assert queries.get_recent_transactions(new_user()) == []


def test_category_breakdown_with_expenses(app_module):
    rows = queries.get_category_breakdown(demo_id())
    assert [r["name"] for r in rows] == [
        "Bills", "Shopping", "Food", "Health", "Entertainment", "Other", "Transport",
    ]
    assert [r["pct"] for r in rows] == [35, 26, 12, 12, 9, 4, 2]
    assert sum(r["pct"] for r in rows) == 100
    assert all(isinstance(r["pct"], int) for r in rows)


def test_category_breakdown_without_expenses(app_module):
    assert queries.get_category_breakdown(new_user()) == []


# ---- Edge cases ----


def test_missing_description_shows_dash(app_module):
    user_id = new_user()
    add_expense(user_id, 10, description=None)
    assert queries.get_recent_transactions(user_id)[0]["description"] == "—"


def test_list_is_capped_but_stats_count_everything(app_module):
    user_id = new_user()
    for day in range(1, 13):
        add_expense(user_id, 10, day=f"2026-01-{day:02d}")
    assert len(queries.get_recent_transactions(user_id)) == 10
    assert queries.get_summary_stats(user_id)["transaction_count"] == 12
    assert queries.get_summary_stats(user_id)["total_spent"] == 120


def test_users_only_see_their_own_expenses(app_module):
    user_id = new_user()
    add_expense(user_id, 99, category="Other", description="private")
    assert queries.get_summary_stats(user_id)["total_spent"] == 99
    assert queries.get_summary_stats(demo_id())["total_spent"] == 6920.0
    assert all(
        r["description"] != "private"
        for r in queries.get_recent_transactions(demo_id())
    )


# ---- Route tests ----


def test_profile_signed_out_redirects(client):
    response = client.get("/profile")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_profile_shows_demo_data(client):
    client.post("/login", data=DEMO)
    response = client.get("/profile")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Demo User" in html and DEMO["email"] in html
    assert stat_values(html) == ["₹6,920.00", "8", "Bills"]
    rows = body_rows(html)
    assert len(rows) == 8
    assert "Lunch out" in rows[0] and "Groceries" in rows[-1]
    assert html.count('class="cat-row"') == 7
    assert 'data-percent="35"' in html


def test_profile_for_new_user_is_empty(client):
    new_user()
    client.post("/login", data={"email": "new@example.com", "password": "password123"})
    response = client.get("/profile")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert stat_values(html) == ["₹0.00", "0", "—"]
    assert body_rows(html) == []
    assert 'class="cat-row"' not in html
    assert "Groceries" not in html


def test_backdated_expense_is_ordered_by_date_not_insertion(app_module):
    user_id = new_user()
    add_expense(user_id, 10, day="2026-02-01", description="later")
    add_expense(user_id, 10, day="2026-01-01", description="backdated")
    rows = queries.get_recent_transactions(user_id)
    assert [r["description"] for r in rows] == ["later", "backdated"]


def test_profile_renders_member_since_amounts_and_percentages(client):
    client.post("/login", data=DEMO)
    html = client.get("/profile").get_data(as_text=True)
    member_since = queries.get_user_by_id(demo_id())["member_since"]

    assert f"Member since {member_since}" in html
    assert "₹2,500.00 · 35%" in html
    assert 'class="profile-table__num">₹350.00<' in html
