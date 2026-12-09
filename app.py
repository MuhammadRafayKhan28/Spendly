import os

from flask import Flask, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import (
    create_user,
    get_db,
    get_user_by_email,
    get_user_by_id,
    init_db,
    seed_db,
)

app = Flask(__name__)
# Set SECRET_KEY in the environment for any real deployment.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-insecure-secret-change-me")

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.before_request
def load_current_user():
    """Resolve the signed-in user once per request; drop a stale session."""
    g.current_user = None
    user_id = session.get("user_id")
    if user_id is None:
        return
    user = get_user_by_id(user_id)
    if user is None:
        session.pop("user_id", None)
    g.current_user = user


@app.context_processor
def inject_current_user():
    return {"current_user": getattr(g, "current_user", None)}


@app.route("/")
def landing():
    if g.current_user:
        return redirect(url_for("profile"))
    return render_template("landing.html")


def is_valid_email(email):
    """Basic shape check: one @, text before it, a dot inside the domain."""
    local, _, domain = email.partition("@")
    return (
        bool(local)
        and "@" not in domain
        and "." in domain
        and not domain.startswith(".")
        and not domain.endswith(".")
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if g.current_user:
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    error = None
    if not name or not email or not password or not confirm_password:
        error = "All fields are required."
    elif not is_valid_email(email):
        error = "Enter a valid email address."
    elif len(password) < 8:
        error = "Password must be at least 8 characters."
    elif password != confirm_password:
        error = "Passwords do not match."
    else:
        try:
            create_user(name, email, password)
        except ValueError as exc:
            error = str(exc)

    if error:
        return render_template("register.html", error=error, name=name, email=email)
    return redirect(url_for("login", registered=1))


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.current_user:
        return redirect(url_for("profile"))

    if request.method == "GET":
        registered = request.args.get("registered") == "1"
        return render_template("login.html", registered=registered)

    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    if not email or not password.strip():
        error = "Email and password are required."
    else:
        user = get_user_by_email(email)
        if user is None or not check_password_hash(user["password_hash"], password):
            error = "Invalid email or password."
        else:
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("profile"))

    return render_template("login.html", error=error, email=email)


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# Hardcoded demo data for the profile page UI. Step 5 replaces it with queries.
PROFILE_STATS = {
    "total_spent": 4820.00,
    "transaction_count": 6,
    "top_category": "Bills",
}

PROFILE_TRANSACTIONS = [
    {"date": "2026-12-08", "description": "Groceries", "category": "Food", "amount": 450.00},
    {"date": "2026-12-06", "description": "Electricity bill", "category": "Bills", "amount": 2500.00},
    {"date": "2026-12-05", "description": "Bus fare", "category": "Transport", "amount": 120.00},
    {"date": "2026-12-03", "description": "Pharmacy", "category": "Health", "amount": 800.00},
    {"date": "2026-12-02", "description": "Movie tickets", "category": "Entertainment", "amount": 600.00},
    {"date": "2026-12-01", "description": "Lunch out", "category": "Food", "amount": 350.00},
]

PROFILE_CATEGORIES = [
    {"name": "Bills", "amount": 2500.00, "percent": 52},
    {"name": "Food", "amount": 800.00, "percent": 17},
    {"name": "Health", "amount": 800.00, "percent": 17},
    {"name": "Entertainment", "amount": 600.00, "percent": 12},
    {"name": "Transport", "amount": 120.00, "percent": 2},
]


@app.route("/profile")
def profile():
    if g.current_user is None:
        return redirect(url_for("login"))
    return render_template(
        "profile.html",
        user=g.current_user,
        stats=PROFILE_STATS,
        transactions=PROFILE_TRANSACTIONS,
        categories=PROFILE_CATEGORIES,
    )


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
