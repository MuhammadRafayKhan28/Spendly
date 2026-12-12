"""Read-only query helpers for the profile page. No Flask imports here."""

from datetime import datetime

from database.db import get_db


def get_user_by_id(user_id):
    """Return name, email and member_since for this id, or None if no match."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    created = datetime.strptime(row["created_at"][:10], "%Y-%m-%d")
    return {
        "name": row["name"],
        "email": row["email"],
        "member_since": created.strftime("%B %Y"),
    }


def get_recent_transactions(user_id, limit=10):
    """Return this user's newest expenses as plain dicts, newest first."""
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT date, description, category, amount FROM expenses "
            "WHERE user_id = ? ORDER BY date DESC, id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    finally:
        conn.close()

    return [
        {
            "date": row["date"],
            "description": row["description"] or "—",
            "category": row["category"],
            "amount": row["amount"],
        }
        for row in rows
    ]


def get_summary_stats(user_id):
    """Return total spent, transaction count and top category for this user."""
    conn = get_db()
    try:
        totals = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count "
            "FROM expenses WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        top = conn.execute(
            "SELECT category FROM expenses WHERE user_id = ? "
            "GROUP BY category ORDER BY SUM(amount) DESC, category ASC LIMIT 1",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()

    return {
        "total_spent": round(totals["total"], 2),
        "transaction_count": totals["count"],
        "top_category": top["category"] if top else "—",
    }


def get_category_breakdown(user_id):
    """Return {name, amount, pct} per category, largest first; pcts sum to 100."""
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT category AS name, SUM(amount) AS amount FROM expenses "
            "WHERE user_id = ? GROUP BY category ORDER BY amount DESC, name ASC",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()

    total = sum(row["amount"] for row in rows)
    if not total:
        return []

    categories = [
        {
            "name": row["name"],
            "amount": row["amount"],
            "pct": round(row["amount"] * 100 / total),
        }
        for row in rows
    ]
    # Rounding drift (possibly negative) goes to the largest category.
    categories[0]["pct"] += 100 - sum(c["pct"] for c in categories)
    return categories
