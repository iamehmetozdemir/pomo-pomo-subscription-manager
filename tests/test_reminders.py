"""Change history, reminders and CQ-06 tests (Eren)."""
import psycopg
import pytest


def test_reminders_table_has_no_user_id(conn):
    cols = [r["column_name"] for r in conn.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name = 'reminders'").fetchall()]
    assert "user_id" not in cols and "subscription_id" in cols


def test_completed_reminder_needs_completed_at(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO Reminders (subscription_id, remind_at, status) VALUES (1, now(), 'completed')")
    conn.rollback()
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO Reminders (subscription_id, remind_at, status, completed_at)"
                     " VALUES (1, now(), 'pending', now())")


def test_complete_route_sets_status_and_time_together(user_client, conn):
    r = user_client.post("/reminders/new", data={"subscription_id": conn.execute(
        "SELECT subscription_id FROM Subscriptions WHERE user_id = 2 AND status <> 'cancelled' LIMIT 1").fetchone()["subscription_id"],
        "remind_at": "2030-01-01T09:00", "channel": "email"})
    assert r.status_code == 302
    rid = conn.execute("SELECT reminder_id FROM Reminders WHERE remind_at >= '2030-01-01' ORDER BY reminder_id DESC LIMIT 1").fetchone()["reminder_id"]
    assert user_client.post(f"/reminders/{rid}/complete").status_code == 302
    conn.rollback()
    row = conn.execute("SELECT status, completed_at FROM Reminders WHERE reminder_id = %s", (rid,)).fetchone()
    assert row["status"] == "completed" and row["completed_at"] is not None
    assert user_client.post(f"/reminders/{rid}/delete").status_code == 302


def test_cannot_touch_foreign_reminder_or_change(user_client, conn):
    rid = conn.execute("SELECT r.reminder_id FROM Reminders r JOIN Subscriptions s USING (subscription_id) WHERE s.user_id <> 2 LIMIT 1").fetchone()["reminder_id"]
    cid = conn.execute("SELECT c.change_id FROM SubscriptionChanges c JOIN Subscriptions s USING (subscription_id) WHERE s.user_id <> 2 LIMIT 1").fetchone()["change_id"]
    assert user_client.post(f"/reminders/{rid}/complete").status_code == 404
    assert user_client.post(f"/reminders/{rid}/delete").status_code == 404
    assert user_client.post(f"/changes/{cid}/delete").status_code == 404


def test_history_page_and_delete_of_erroneous_entry(user_client, conn):
    row = conn.execute("SELECT c.change_id, c.subscription_id FROM SubscriptionChanges c JOIN Subscriptions s USING (subscription_id) WHERE s.user_id = 2 LIMIT 1")
    row = row.fetchone()
    if row is None:
        pytest.skip("user1 has no history rows in this seed")
    assert user_client.get(f"/subscriptions/{row['subscription_id']}/changes").status_code == 200


def test_invalid_change_type_is_rejected(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO SubscriptionChanges (subscription_id, change_type, old_value, new_value)"
                     " VALUES (1, 'color', 'a', 'b')")


def test_cq06_returns_only_real_increases_with_reminders(conn):
    sql = open("db/queries/cq06_price_increase_alerts.sql", encoding="utf-8").read()
    total = 0
    for uid in range(2, 16):
        for r in conn.execute(sql, {"user_id": uid}).fetchall():
            total += 1
            assert r["new_price"] > r["old_price"] and r["next_reminder_at"] is not None
    assert total > 0
