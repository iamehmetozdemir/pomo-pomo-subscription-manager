"""Authentication and account tests (Sait)."""
import psycopg
import pytest

from conftest import login


def test_guest_is_redirected_to_login(client):
    r = client.get("/subscriptions")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_wrong_password_is_rejected(client):
    assert login(client, "user1@example.com", "wrong").status_code == 401


def test_deactivated_account_cannot_log_in(client):
    assert login(client, "user7@example.com").status_code == 401


def test_register_creates_user_and_profile_together(client, test_url):
    r = client.post("/register", data={"email": "new.person@example.com", "display_name": "New Person",
                                       "password": "longenough1"})
    assert r.status_code == 302
    with psycopg.connect(test_url) as c:
        row = c.execute("SELECT u.password_hash, up.display_name FROM Users u JOIN UserProfiles up"
                        " ON up.user_id = u.user_id WHERE u.email = 'new.person@example.com'").fetchone()
        assert row[1] == "New Person" and row[0] != "longenough1"  # hashed
        c.execute("DELETE FROM Users WHERE email = 'new.person@example.com'")


def test_duplicate_email_is_rejected(client):
    r = client.post("/register", data={"email": "user1@example.com", "display_name": "X", "password": "longenough1"})
    assert r.status_code == 409


def test_database_rejects_duplicate_email_and_bad_format(conn):
    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute("INSERT INTO Users (email, password_hash) VALUES ('user1@example.com', 'x')")
    conn.rollback()
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO Users (email, password_hash) VALUES ('not-an-email', 'x')")


def test_second_profile_for_same_user_is_impossible(conn):
    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute("INSERT INTO UserProfiles (user_id, display_name) VALUES (2, 'Again')")


def test_admin_cannot_open_private_pages(admin_client):
    assert admin_client.get("/subscriptions").status_code == 403
    assert admin_client.get("/profile").status_code == 403


def test_user_cannot_open_admin_pages(user_client):
    assert user_client.get("/admin/users").status_code == 403
    assert user_client.get("/admin/commitments").status_code == 403


def test_admin_lists_accounts_with_counts(admin_client):
    r = admin_client.get("/admin/users")
    assert r.status_code == 200 and b"user1@example.com" in r.data


def test_cq05_returns_only_aggregates(admin_client):
    r = admin_client.get("/admin/commitments?currency=TRY")
    assert r.status_code == 200 and b"Monthly total" in r.data


def test_profile_update(user_client, test_url):
    r = user_client.post("/profile", data={"display_name": "Renamed", "preferred_currency": "EUR",
                                          "timezone": "UTC", "reminder_preference": "email"})
    assert r.status_code == 302
    with psycopg.connect(test_url) as c:
        assert c.execute("SELECT display_name, preferred_currency FROM UserProfiles WHERE user_id = 2").fetchone() == ("Renamed", "EUR")
