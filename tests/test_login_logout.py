import pytest

DEMO_EMAIL = "demo@spendly.com"
DEMO_PASSWORD = "demo123"

REQUIRED_MSG = "Email and password are required."
INVALID_MSG = "Invalid email or password."


def login(client, email=DEMO_EMAIL, password=DEMO_PASSWORD):
    return client.post("/login", data={"email": email, "password": password})


def sign_in(client):
    response = login(client)
    assert response.status_code == 302


def test_get_login_renders_form_with_url_for_action(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert 'action="/login"' in response.get_data(as_text=True)


def test_post_is_not_405(client):
    assert login(client).status_code != 405


def test_valid_login_redirects_to_profile_and_sets_session(client, user_rows):
    response = login(client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")
    with client.session_transaction() as sess:
        assert dict(sess) == {"user_id": user_rows()[0]["id"]}


@pytest.mark.parametrize("email", ["  Demo@Spendly.com ", "DEMO@SPENDLY.COM"])
def test_email_is_trimmed_and_case_insensitive(client, email):
    response = login(client, email=email)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")


def test_wrong_password_shows_error_and_no_session(client):
    response = login(client, password="wrong-password")
    assert response.status_code == 200
    assert INVALID_MSG in response.get_data(as_text=True)
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_unknown_email_gives_same_message_as_wrong_password(client):
    unknown = login(client, email="nobody@example.com")
    wrong = login(client, password="wrong-password")
    assert unknown.status_code == 200
    assert INVALID_MSG in unknown.get_data(as_text=True)
    assert INVALID_MSG in wrong.get_data(as_text=True)
    with client.session_transaction() as sess:
        assert "user_id" not in sess


@pytest.mark.parametrize(
    "email, password",
    [("", DEMO_PASSWORD), ("   ", DEMO_PASSWORD), (DEMO_EMAIL, ""), (DEMO_EMAIL, "   ")],
)
def test_missing_fields_show_required_message(client, email, password):
    response = login(client, email=email, password=password)
    assert response.status_code == 200
    assert REQUIRED_MSG in response.get_data(as_text=True)


def test_failed_login_keeps_email_but_not_password(client):
    body = login(client, email="  me@example.com ", password="secret-pass").get_data(
        as_text=True
    )
    assert 'value="me@example.com"' in body
    assert "secret-pass" not in body


def test_echoed_email_is_escaped(client):
    body = login(client, email='"><script>x</script>').get_data(as_text=True)
    assert "<script>x</script>" not in body


def test_login_page_redirects_when_signed_in(client):
    sign_in(client)
    response = client.get("/login")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")


def test_post_login_redirects_when_signed_in(client):
    sign_in(client)
    response = login(client, password="wrong-password")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")


def test_navbar_when_signed_out(client):
    body = client.get("/login").get_data(as_text=True)
    assert "Sign in" in body
    assert "Get started" in body
    assert "Sign out" not in body


def test_navbar_when_signed_in(client):
    sign_in(client)
    # /profile is a string stub; use a template page for the navbar.
    body = client.get("/terms").get_data(as_text=True)
    assert "Sign out" in body
    assert "Get started" not in body


def test_logout_clears_session_and_redirects(client):
    sign_in(client)
    response = client.get("/logout")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with client.session_transaction() as sess:
        assert "user_id" not in sess
    body = client.get("/terms").get_data(as_text=True)
    assert "Sign in" in body
    assert "Sign out" not in body


def test_logout_when_signed_out_redirects(client):
    response = client.get("/logout")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_footer_links_resolve(client):
    body = client.get("/login").get_data(as_text=True)
    assert 'href="/terms"' in body
    assert 'href="/privacy"' in body


def test_registered_banner_only_with_query_param(client):
    assert "Account created. Please sign in." in client.get(
        "/login?registered=1"
    ).get_data(as_text=True)
    assert "Account created. Please sign in." not in client.get("/login").get_data(
        as_text=True
    )


def test_register_then_login_end_to_end(client):
    client.post(
        "/register",
        data={
            "name": "New Person",
            "email": "new@example.com",
            "password": "longenough1",
            "confirm_password": "longenough1",
        },
    )
    response = login(client, email="new@example.com", password="longenough1")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")


def test_stale_session_is_treated_as_signed_out(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 9999
    body = client.get("/login").get_data(as_text=True)
    assert "Sign in" in body
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_register_redirects_when_signed_in(client, user_rows):
    sign_in(client)
    get_response = client.get("/register")
    assert get_response.status_code == 302
    assert get_response.headers["Location"].endswith("/profile")

    count = len(user_rows())
    post_response = client.post(
        "/register",
        data={
            "name": "Other",
            "email": "other@example.com",
            "password": "longenough1",
            "confirm_password": "longenough1",
        },
    )
    assert post_response.status_code == 302
    assert post_response.headers["Location"].endswith("/profile")
    assert len(user_rows()) == count
