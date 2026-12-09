import sqlite3
from datetime import date
from pathlib import Path

from werkzeug.security import generate_password_hash

DB_PATH = Path(__file__).resolve().parent.parent / "expense_tracker.db"

SAMPLE_EXPENSES = [
    # (amount, category, description)
    (450.0, "Food", "Groceries"),
    (120.0, "Transport", "Bus fare"),
    (2500.0, "Bills", "Electricity bill"),
    (800.0, "Health", "Pharmacy"),
    (600.0, "Entertainment", "Movie tickets"),
    (1800.0, "Shopping", "Clothes"),
    (300.0, "Other", "Miscellaneous"),
    (350.0, "Food", "Lunch out"),
]


def get_db():
    """Return a connection with named row access and foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the tables if they do not exist."""
    conn = get_db()
    try:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    name          TEXT NOT NULL,
                    email         TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at    TEXT DEFAULT (datetime('now'))
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id     INTEGER NOT NULL,
                    amount      REAL NOT NULL,
                    category    TEXT NOT NULL,
                    date        TEXT NOT NULL,
                    description TEXT,
                    created_at  TEXT DEFAULT (datetime('now')),
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
    finally:
        conn.close()


def seed_db():
    """Insert the demo user and sample expenses, only into an empty database."""
    conn = get_db()
    try:
        if conn.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return

        # One transaction, so a failure never leaves a user without expenses.
        with conn:
            cursor = conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                ("Demo User", "demo@spendly.com", generate_password_hash("demo123")),
            )
            user_id = cursor.lastrowid

            # Spread dates from the 1st of this month to today, never later.
            today = date.today()
            last = len(SAMPLE_EXPENSES) - 1
            rows = [
                (
                    user_id,
                    amount,
                    category,
                    today.replace(day=1 + i * (today.day - 1) // last).isoformat(),
                    description,
                )
                for i, (amount, category, description) in enumerate(SAMPLE_EXPENSES)
            ]
            conn.executemany(
                "INSERT INTO expenses (user_id, amount, category, date, description) "
                "VALUES (?, ?, ?, ?, ?)",
                rows,
            )
    finally:
        conn.close()
