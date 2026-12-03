"""Catalog, CQ-03 and CQ-07 tests (Ahmet)."""
import psycopg
import pytest


def test_search_filters_catalog(user_client):
    r = user_client.get("/catalog?q=netflix")
    assert r.status_code == 200 and b"Netflix" in r.data and b"Spotify" not in r.data


def test_inactive_providers_are_hidden(user_client):
    assert b"Peloton" not in user_client.get("/catalog").data


def test_sort_whitelist_ignores_injection(user_client):
    r = user_client.get("/catalog?sort=name; DROP TABLE Plans")
    assert r.status_code == 200


def test_plan_in_use_cannot_be_deleted(admin_client, conn):
    plan_id = conn.execute("SELECT plan_id FROM Subscriptions LIMIT 1").fetchone()["plan_id"]
    admin_client.post(f"/admin/plans/{plan_id}/delete")
    assert conn.execute("SELECT 1 FROM Plans WHERE plan_id = %s", (plan_id,)).fetchone() is not None


def test_database_blocks_plan_delete_and_negative_price(conn):
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute("DELETE FROM Plans WHERE plan_id IN (SELECT plan_id FROM Subscriptions)")
    conn.rollback()
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO Plans (provider_id, plan_name, default_price, currency, billing_interval)"
                     " VALUES (1, 'Bad', -1, 'TRY', 'monthly')")


def test_provider_with_plans_is_deactivated_not_deleted(admin_client, conn):
    pid = conn.execute("SELECT provider_id FROM Providers WHERE name = 'Spotify'").fetchone()["provider_id"]
    admin_client.post(f"/admin/providers/{pid}/delete")
    row = conn.execute("SELECT is_active FROM Providers WHERE provider_id = %s", (pid,)).fetchone()
    assert row is not None  # still there (RESTRICT)
    conn.execute("UPDATE Providers SET is_active = TRUE WHERE provider_id = %s", (pid,))
    conn.commit()


def test_cq03_ranks_one_currency_only(user_client):
    r = user_client.get("/catalog/top?currency=TRY")
    assert r.status_code == 200 and b"Subscribers" in r.data


def test_cq07_stale_subscriptions_page(user_client):
    assert user_client.get("/review/stale?review_days=1&paid_days=1").status_code == 200
