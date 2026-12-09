# Spec: Registration

## Overview

Make the existing `/register` page work. Today the form `POST`s to a route that only accepts `GET`, so submitting it returns a 405 error. This step lets a visitor create an account: the form data is validated, the password is hashed, a row is inserted into `users`, and the visitor is sent to the login page. It comes straight after the database setup because it is the first feature that writes to the `users` table, on success the user is shown with a success message and login (Step 3) needs real accounts to sign in to. Registration does not log the user in, because sessions belong to Step 3.

## Depends on

- Step 1 — Database setup (`users` table, `get_db()`, `init_db()`).

## Routes

- `GET /register` — show the registration form — public (already implemented)
- `POST /register` — validate the form, create the user, redirect to `GET /login?registered=1` on success, or re-render the form with an error — public

- `GET /login` — unchanged except that it reads the `registered` query param and shows a success banner when it is `1` — public

The login form still cannot `POST`, which is fixed in Step 3.

## Database changes

No database changes. The `users` table in `database/db.py` already has `name`, `email` (UNIQUE, NOT NULL), `password_hash` and `created_at`.

New helpers are added to `database/db.py`:

- `get_user_by_email(email)` — return the matching `users` row, or `None`.
- `create_user(name, email, password)` — hash the password with `generate_password_hash`, insert the row, and return the new user id. If the email is already taken, the `sqlite3.IntegrityError` from the UNIQUE constraint is turned into a `ValueError`, so the route never has to catch a database exception.

## Templates

- **Create:** none
- **Modify:**
  - `templates/login.html` — show an `.auth-success` banner ("Account created. Please sign in.") when `registered` is true. Leave the form's hardcoded `action` for Step 3.
  - `templates/register.html`
    - Replace the hardcoded `action="/register"` with `{{ url_for('register') }}`. `CLAUDE.md` forbids hardcoded URLs.
    - Re-fill the `name` and `email` inputs after a failed submit. Never re-fill the password.
    - Add a "Confirm password" input (`name="confirm_password"`) after the password field. Never re-fill it.
    - Keep the existing `.auth-error` block for the error message.

## Files to change

- `app.py` — import `request`, `redirect`, `url_for` and the new db helpers. Let `register` accept `GET` and `POST` and handle the validation and redirect. Make `login` pass `registered` to its template.
- `static/css/style.css` — add `.auth-success`, using CSS variables only.
- `templates/login.html` — see above.
- `database/db.py` — add `get_user_by_email()` and `create_user()`.
- `templates/register.html` — see above.
- `memory.md` — remove the register half of the 405 known problem, and record that registration is done.

## Files to create

- `tests/conftest.py` — fixtures that run the app against a temporary database.
- `tests/test_registration.py` — pytest tests for the route (see Definition of done).

## New dependencies

No new dependencies. `werkzeug.security` ships with Flask, and `pytest` is already the project's test command. If `pytest` is missing from `requirements.txt`, flag it before adding it.

## Validation rules

Applied in the route, in this order. The first failure re-renders the form with a single error message and status 200.

1. `name`, `email`, `password` and `confirm_password` are all present after `strip()` on name and email. Message: "All fields are required."
2. `email` has a basic shape: one `@`, with text before it and a `.` in the part after it. Message: "Enter a valid email address."
3. `password` is at least 8 characters, matching the form placeholder. Message: "Password must be at least 8 characters."
4. `confirm_password` equals `password` exactly (case-sensitive). Message: "Passwords do not match."
5. The email is not already registered, checked with `create_user()` raising `ValueError`. Message: "An account with that email already exists."

Normalise the email with `strip().lower()` before checking or saving it, so `A@x.com` and `a@x.com` cannot both register.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only — never f-strings in SQL
- Passwords hashed with werkzeug (`generate_password_hash`); never store or log the plain password
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- DB logic lives in `database/db.py` only, not in the route
- The route stays small: read the form, validate, call the helper, redirect or render
- Use `url_for()` for the redirect and for every link in the template
- Do not implement `/login` `POST`, `/logout`, sessions, `flash` or `app.secret_key`. Those belong to Step 3.
- Do not implement any other stub route
- Keep the port at 5001
- Open and close the DB connection inside each helper, as the existing helpers do, and always keep `PRAGMA foreign_keys = ON` in `get_db()`

## Definition of done

- [ ] `GET /register` still renders the form with status 200
- [ ] Submitting the form no longer returns 405
- [ ] A valid submit (new name, email and 8+ character password) redirects (302) to `/login?registered=1`
- [ ] `/login?registered=1` shows "Account created. Please sign in.", and plain `/login` does not
- [ ] After that submit, `users` holds one new row, and `password_hash` is a werkzeug hash that is not equal to the plain password
- [ ] The saved email is lower-cased and trimmed
- [ ] Submitting an email that already exists (including `demo@spendly.com`, in any letter case) re-renders the form with "An account with that email already exists." and creates no row
- [ ] A password shorter than 8 characters re-renders the form with the length error and creates no row
- [ ] A missing or whitespace-only name, email or password re-renders the form with "All fields are required." and creates no row
- [ ] A `confirm_password` that differs from `password` re-renders the form with "Passwords do not match." and creates no row
- [ ] The form shows a "Confirm password" field, and neither password field is re-filled after a failed submit
- [ ] A malformed email, such as `abc` or `a@b`, re-renders the form with "Enter a valid email address."
- [ ] After a failed submit, the name and email fields keep what was typed, and the password field is empty
- [ ] The form's `action` is built with `url_for('register')`, with no hardcoded `/register`
- [ ] The "Sign in" link on the page still reaches `/login`
- [ ] All SQL added in this step uses `?` placeholders
- [ ] `pytest` passes, and the new tests cover the cases above
- [ ] The app starts on port 5001 with no errors
