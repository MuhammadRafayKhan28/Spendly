# Spec: Login and Logout

## Overview

Make sign-in and sign-out work. Today the login form `POST`s to a route that only accepts `GET` (405), and `/logout` is a placeholder string. This step lets a registered user sign in with email and password, keeps them signed in with a Flask session, and lets them sign out. It follows registration because accounts now exist, and every later step (profile, expenses) needs to know who the current user is. This step introduces `app.secret_key`, which Step 2 deliberately left out.

## Depends on

- Step 1 — Database setup (`users` table, `get_db()`).
- Step 2 — Registration (`create_user()`, `get_user_by_email()`, `/login?registered=1` banner).

## Routes

- `GET /login` — show the sign-in form; if already signed in, redirect to `/profile` — public
- `POST /login` — validate credentials, store `user_id` in the session, redirect to `/profile`; on failure re-render the form with an error (status 200) — public
- `GET /logout` — clear the session and redirect to `/login` — logged-in (a visitor who is not signed in is simply redirected to `/login`)

`/profile` stays a stub (Step 4). It is only the redirect target and must not be implemented here.

## Database changes

No database changes. `users` already has `email` and `password_hash`.

`get_user_by_email()` already exists in `database/db.py`. Add one helper:

- `get_user_by_id(user_id)` — return the matching `users` row, or `None`. Needed to resolve the signed-in user from the session.

Password checking uses `check_password_hash` from werkzeug, called in the route layer helper or in `db.py` (see Rules).

## Templates

- **Create:** none
- **Modify:**
  - `templates/login.html`
    - Replace hardcoded `action="/login"` with `{{ url_for('login') }}`.
    - Re-fill the `email` input after a failed submit. Never re-fill the password.
    - Keep the existing `.auth-error` and `.auth-success` blocks.
  - `templates/base.html`
    - Navbar: when signed in, show a "Sign out" link (`url_for('logout')`) instead of "Sign in" / "Get started"; when signed out, keep the current links.
    - Replace hardcoded `/terms` and `/privacy` footer links with `url_for('terms')` and `url_for('privacy')` (they are listed as known problems in `memory.md`).

## Files to change

- `app.py` — import `session`, `abort` if needed; set `app.secret_key`; let `login` accept `GET` and `POST`; implement `logout`; add a context processor (or `before_request` loader) that exposes `current_user` to templates.
- `database/db.py` — add `get_user_by_id()`.
- `templates/login.html` — see above.
- `templates/base.html` — see above.
- `memory.md` — remove the login 405 and hardcoded-URL known problems that are fixed; record that login/logout is done and that `secret_key` now exists.
- `CLAUDE.md` — update the route status table: `/logout` implemented, `/login` GET and POST.

## Files to create

- `tests/test_login_logout.py` — pytest tests for the cases in Definition of done (reuse the fixtures in `tests/conftest.py`).

## New dependencies

No new dependencies. `session` and `werkzeug.security` ship with Flask.

## Validation and behaviour rules

Applied in the route, in this order. The first failure re-renders the form with a single error message and status 200.

1. `email` and `password` are both present after `strip()` on email. Message: "Email and password are required."
2. Normalise the email with `strip().lower()`, look it up with `get_user_by_email()`, and verify with `check_password_hash`. An unknown email and a wrong password must give the **same** message so accounts cannot be enumerated: "Invalid email or password."

On success: call `session.clear()` first, then set `session["user_id"]` to the user's id, then redirect (302) to `url_for("profile")`.

Logout: `session.clear()`, then redirect (302) to `url_for("login")`.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only — never f-strings in SQL
- Passwords hashed with werkzeug; verify with `check_password_hash`, never compare plain text, never log or store the plain password
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- DB logic lives in `database/db.py` only, not in the route
- The route stays small: read the form, validate, call helpers, redirect or render
- Use `url_for()` for every redirect and every link; no hardcoded URLs
- Store only `user_id` in the session — never the password hash or the whole row
- `app.secret_key` is read from an environment variable (`SECRET_KEY`) with a clearly named development fallback; do not commit a real secret
- Do not use `flash`; show errors through template variables as in Step 2
- Do not implement `/profile` or any other stub route
- Do not add a "next" redirect parameter (avoids open-redirect handling in this step)
- Keep the port at 5001
- Open and close the DB connection inside each helper, and keep `PRAGMA foreign_keys = ON` in `get_db()`

## Definition of done

- [ ] `GET /login` renders the form with status 200, and the form `action` is built with `url_for('login')`
- [ ] Submitting the login form no longer returns 405
- [ ] Signing in as `demo@spendly.com` / `demo123` redirects (302) to `/profile`
- [ ] Email matching is case- and whitespace-insensitive (`  Demo@Spendly.com ` works)
- [ ] A wrong password re-renders the form with "Invalid email or password." and no session is set
- [ ] An unknown email shows the exact same message as a wrong password
- [ ] A missing or whitespace-only email or password shows "Email and password are required."
- [ ] After a failed submit, the email field keeps what was typed and the password field is empty
- [ ] After a successful sign-in the session holds `user_id` and nothing sensitive
- [ ] Visiting `/login` while signed in redirects to `/profile`
- [ ] The navbar shows "Sign out" when signed in, and "Sign in" / "Get started" when signed out
- [ ] `GET /logout` clears the session and redirects (302) to `/login`; afterwards the navbar shows "Sign in" again
- [ ] `GET /logout` while signed out also redirects to `/login` without error
- [ ] The footer Terms and Privacy links use `url_for()`, with no hardcoded `/terms` or `/privacy`
- [ ] `/login?registered=1` still shows "Account created. Please sign in."
- [ ] Registering a new account, then signing in with it, works end to end
- [ ] All SQL added in this step uses `?` placeholders
- [ ] `pytest` passes, and the new tests cover the cases above
- [ ] The app starts on port 5001 with no errors
