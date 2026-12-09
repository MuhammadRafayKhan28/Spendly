import importlib
import sqlite3
import sys

import pytest

import database.db as db


@pytest.fixture
def app_module(tmp_path, monkeypatch):
    """Load a fresh app bound to a temporary database.

    Importing app runs init_db() and seed_db(), so DB_PATH must be patched
    first or the real expense_tracker.db would be touched.
    """
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    sys.modules.pop("app", None)
    module = importlib.import_module("app")
    module.app.config["TESTING"] = True
    yield module
    sys.modules.pop("app", None)


@pytest.fixture
def client(app_module):
    return app_module.app.test_client()


@pytest.fixture
def user_rows():
    """Return a callable that reads all users rows from the temporary database."""

    def read():
        conn = sqlite3.connect(db.DB_PATH)
        conn.row_factory = sqlite3.Row
        try:
            return conn.execute("SELECT * FROM users ORDER BY id").fetchall()
        finally:
            conn.close()

    return read
