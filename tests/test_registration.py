from pathlib import Path

import pytest
from werkzeug.security import check_password_hash

VALID = {
    "name": "Ayesha Khan",
    "email": "ayesha@example.com",
    "password": "longenough1",
    "confirm_password": "longenough1",
}

REQUIRED_MSG = "All fields are required."
EMAIL_MSG = "Enter a valid email address."
LENGTH_MSG = "Password must be at least 8 characters."
MISMATCH_MSG = "Passwords do not match."
DUPLICATE_MSG = "An account with that email already exists."


def post(client, **overrides):
    data = {**VALID, **overrides}
    return client.post("/register", data=data)


def test_get_register_renders_form(client):
    response = client.get("/register")
    assert response.status_code == 200
    for field in (
        'name="name"',
        'name="email"',
        'name="password"',
        'name="confirm_password"',
    ):
        assert field in response.get_data(as_text=True)


def test_post_is_not_405(client):
    assert post(client).status_code != 405


def test_valid_submit_redirects_to_login(client):
    response = post(client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login?registered=1")


def test_valid_submit_creates_hashed_user(client, user_rows):
    before = len(user_rows())
    post(client)
    rows = user_rows()
    assert len(rows) == before + 1
    new = rows[-1]
    assert new["password_hash"] != VALID["password"]
    assert check_password_hash(new["password_hash"], VALID["password"])


def test_email_is_trimmed_and_lowercased(client, user_rows):
    post(client, email="  New@Ex.COM ")
    assert user_rows()[-1]["email"] == "new@ex.com"


@pytest.mark.parametrize("email", ["demo@spendly.com", "DEMO@Spendly.com"])
def test_duplicate_seed_email_rejected(client, user_rows, email):
    before = len(user_rows())
    response = post(client, email=email)
    assert response.status_code == 200
    assert DUPLICATE_MSG in response.get_data(as_text=True)
    assert len(user_rows()) == before


def test_repeat_registration_rejected(client, user_rows):
    post(client)
    count = len(user_rows())
    response = post(client, email="AYESHA@example.com")
    assert response.status_code == 200
    assert DUPLICATE_MSG in response.get_data(as_text=True)
    assert len(user_rows()) == count


def test_short_password_rejected(client, user_rows):
    before = len(user_rows())
    response = post(client, password="1234567", confirm_password="1234567")
    assert response.status_code == 200
    assert LENGTH_MSG in response.get_data(as_text=True)
    assert len(user_rows()) == before


@pytest.mark.parametrize("field", ["name", "email", "password", "confirm_password"])
@pytest.mark.parametrize("value", ["", "   "])
def test_blank_field_rejected(client, user_rows, field, value):
    if field in ("password", "confirm_password") and value == "   ":
        pytest.skip("passwords are not stripped, so spaces count as input")
    before = len(user_rows())
    response = post(client, **{field: value})
    assert response.status_code == 200
    assert REQUIRED_MSG in response.get_data(as_text=True)
    assert len(user_rows()) == before


@pytest.mark.parametrize("field", ["name", "email", "password", "confirm_password"])
def test_missing_key_rejected(client, user_rows, field):
    before = len(user_rows())
    data = {k: v for k, v in VALID.items() if k != field}
    response = client.post("/register", data=data)
    assert response.status_code == 200
    assert REQUIRED_MSG in response.get_data(as_text=True)
    assert len(user_rows()) == before


@pytest.mark.parametrize("email", ["abc", "a@b", "a@@b.com", "@b.com", "a@.com", "a@b."])
def test_malformed_email_rejected(client, user_rows, email):
    before = len(user_rows())
    response = post(client, email=email)
    assert response.status_code == 200
    assert EMAIL_MSG in response.get_data(as_text=True)
    assert len(user_rows()) == before


def test_mismatched_confirm_password_rejected(client, user_rows):
    before = len(user_rows())
    response = post(client, confirm_password="different123")
    assert response.status_code == 200
    assert MISMATCH_MSG in response.get_data(as_text=True)
    assert len(user_rows()) == before


def test_mismatch_is_case_sensitive(client):
    response = post(client, confirm_password="LONGENOUGH1")
    assert MISMATCH_MSG in response.get_data(as_text=True)


def test_confirm_password_never_echoed(client):
    html = post(client, confirm_password="different123").get_data(as_text=True)
    assert "different123" not in html
    assert "longenough1" not in html


def test_validation_order(client):
    # An empty field beats a bad email, and a bad email beats a short password.
    assert REQUIRED_MSG in post(client, name="", email="abc").get_data(as_text=True)
    assert EMAIL_MSG in post(
        client, email="abc", password="short", confirm_password="other"
    ).get_data(as_text=True)
    # A short password beats a mismatch, and a mismatch is checked last.
    assert LENGTH_MSG in post(
        client, password="short", confirm_password="other"
    ).get_data(as_text=True)


def test_failed_submit_refills_name_and_email_but_not_password(client):
    response = post(
        client,
        password="short1",
        confirm_password="short1",
        name="Sara Ali",
        email="sara@example.com",
    )
    html = response.get_data(as_text=True)
    assert 'value="Sara Ali"' in html
    assert 'value="sara@example.com"' in html
    assert "short1" not in html


def test_form_action_uses_url_for(client):
    html = client.get("/register").get_data(as_text=True)
    assert 'action="/register"' in html
    template = Path(__file__).resolve().parent.parent / "templates" / "register.html"
    assert 'action="/register"' not in template.read_text(encoding="utf-8")


def test_sign_in_link_reaches_login(client):
    html = client.get("/register").get_data(as_text=True)
    assert 'href="/login"' in html
    assert client.get("/login").status_code == 200


def test_login_banner_only_after_registration(client):
    assert "Account created" in client.get("/login?registered=1").get_data(as_text=True)
    assert "Account created" not in client.get("/login").get_data(as_text=True)


def test_sql_injection_style_email_is_stored_literally(client, user_rows):
    email = "x'or'1'='1@a.com"
    response = post(client, email=email)
    assert response.status_code == 302
    assert user_rows()[-1]["email"] == email


def test_password_is_not_stripped(client, user_rows):
    post(client, password="  spaced pass  ", confirm_password="  spaced pass  ")
    assert check_password_hash(user_rows()[-1]["password_hash"], "  spaced pass  ")
