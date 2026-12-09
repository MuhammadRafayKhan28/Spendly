import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO = {"email": "demo@spendly.com", "password": "demo123"}


def sign_in(client):
    return client.post("/login", data=DEMO)


def test_profile_requires_login(client):
    response = client.get("/profile")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_profile_renders_when_signed_in(client):
    sign_in(client)
    response = client.get("/profile")
    assert response.status_code == 200


def test_profile_shows_user_card(client):
    sign_in(client)
    html = client.get("/profile").get_data(as_text=True)
    assert "Demo User" in html
    assert "demo@spendly.com" in html
    assert "Member since" in html


def test_profile_shows_stats_table_and_categories(client):
    sign_in(client)
    html = client.get("/profile").get_data(as_text=True)
    assert "Total spent" in html and "Transactions" in html and "Top category" in html
    assert html.count("<tr>") >= 4  # header row plus at least three data rows
    assert html.count('class="cat-row"') >= 3


def test_navbar_shows_profile_and_sign_out(client):
    sign_in(client)
    html = client.get("/profile").get_data(as_text=True)
    assert "Profile (Demo)" in html
    assert "Sign out" in html


def test_stale_session_redirects_to_login(client):
    with client.session_transaction() as session:
        session["user_id"] = 9999
    response = client.get("/profile")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_profile_files_have_no_hex_colours_or_inline_styles(client):
    for relative in ("templates/profile.html", "static/css/profile.css"):
        text = (ROOT / relative).read_text(encoding="utf-8")
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", text), relative
    template = (ROOT / "templates/profile.html").read_text(encoding="utf-8")
    assert "style=" not in template
    assert "<style" not in template


def test_signed_in_user_is_redirected_from_landing_login_and_register(client):
    sign_in(client)
    for path in ("/", "/login", "/register"):
        response = client.get(path)
        assert response.status_code == 302, path
        assert response.headers["Location"].endswith("/profile"), path


def test_signed_out_visitor_still_sees_landing(client):
    assert client.get("/").status_code == 200
