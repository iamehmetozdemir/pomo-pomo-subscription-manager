"""Subscriptions, categories, dashboard (CQ-01, CQ-02) tests (Mehmet)."""
import psycopg
import pytest


def other_users_subscription(conn):
    return conn.execute("SELECT subscription_id FROM Subscriptions WHERE user_id <> 2 LIMIT 1").fetchone()["subscription_id"]


def own_subscription(conn):
    return conn.execute("SELECT subscription_id FROM Subscriptions WHERE user_id = 2 AND status = 'active' LIMIT 1").fetchone()["subscription_id"]


def test_user_cannot_open_edit_or_delete_foreign_subscription(user_client, conn):
    sid = other_users_subscription(conn)
    assert user_client.get(f"/subscriptions/{sid}").status_code == 404
    assert user_client.get(f"/subscriptions/{sid}/edit").status_code == 404
    assert user_client.post(f"/subscriptions/{sid}/delete").status_code == 404
    assert conn.execute("SELECT 1 FROM Subscriptions WHERE subscription_id = %s", (sid,)).fetchone()


def test_create_uses_plan_defaults_then_delete(user_client, conn):
    r = user_client.post("/subscriptions/new", data={"plan_id": 1, "category_id": 1, "start_date": "2026-11-01"})
    assert r.status_code == 302
    sid = int(r.headers["Location"].rsplit("/", 1)[1])
    row = conn.execute("SELECT price, currency, billing_interval, next_renewal_date::text AS nr FROM Subscriptions WHERE subscription_id = %s", (sid,)).fetchone()
    assert (str(row["price"]), row["currency"], row["billing_interval"], row["nr"]) == ("229.99", "TRY", "monthly", "2026-12-01")
    assert user_client.post(f"/subscriptions/{sid}/delete").status_code == 302


def test_price_change_is_recorded_in_same_transaction(user_client, conn):
    sid = own_subscription(conn)
    s = conn.execute("SELECT * FROM Subscriptions WHERE subscription_id = %s", (sid,)).fetchone()
    before = conn.execute("SELECT count(*) AS n FROM SubscriptionChanges WHERE subscription_id = %s", (sid,)).fetchone()["n"]
    new_price = s["price"] + 5
    r = user_client.post(f"/subscriptions/{sid}/edit", data={
        "plan_id": s["plan_id"], "category_id": s["category_id"], "custom_name": s["custom_name"] or "",
        "price": str(new_price), "currency": s["currency"], "billing_interval": s["billing_interval"],
        "start_date": str(s["start_date"]), "next_renewal_date": str(s["next_renewal_date"]), "status": s["status"]})
    assert r.status_code == 302
    conn.rollback()  # leave the snapshot of the previous read
    after = conn.execute("SELECT count(*) AS n FROM SubscriptionChanges WHERE subscription_id = %s", (sid,)).fetchone()["n"]
    assert after == before + 1
    # restore
    user_client.post(f"/subscriptions/{sid}/edit", data={
        "plan_id": s["plan_id"], "category_id": s["category_id"], "custom_name": s["custom_name"] or "",
        "price": str(s["price"]), "currency": s["currency"], "billing_interval": s["billing_interval"],
        "start_date": str(s["start_date"]), "next_renewal_date": str(s["next_renewal_date"]), "status": s["status"]})


def test_database_rejects_negative_price_and_bad_status(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE Subscriptions SET price = -1 WHERE subscription_id = 1")
    conn.rollback()
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE Subscriptions SET status = 'deleted' WHERE subscription_id = 1")


def test_dashboard_shows_cq01_and_cq02(user_client):
    r = user_client.get("/dashboard")
    assert r.status_code == 200 and b"CQ-01" in r.data and b"CQ-02" in r.data


def test_filters_and_sort(user_client):
    assert user_client.get("/subscriptions?status=active&sort=price_desc&max_price=1000").status_code == 200
    assert user_client.get("/subscriptions?sort=1;DROP TABLE Users").status_code == 200


def test_category_delete_moves_subscriptions(admin_client, conn):
    conn.execute("INSERT INTO Categories (name) VALUES ('Temp')")
    conn.commit()
    tmp = conn.execute("SELECT category_id FROM Categories WHERE name = 'Temp'").fetchone()["category_id"]
    conn.execute("UPDATE Subscriptions SET category_id = %s WHERE subscription_id = 1", (tmp,))
    old = conn.execute("SELECT category_id FROM Subscriptions WHERE subscription_id <> 1 LIMIT 1").fetchone()["category_id"]
    conn.commit()
    r = admin_client.post(f"/admin/categories/{tmp}/delete", data={"move_to": old})
    assert r.status_code == 302
    assert conn.execute("SELECT category_id FROM Subscriptions WHERE subscription_id = 1").fetchone()["category_id"] == old
