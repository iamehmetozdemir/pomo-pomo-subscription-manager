"""Payment methods, payment history and CQ-04 tests (Fehmi)."""
import psycopg
import pytest


def test_only_one_default_method_per_user(conn):
    uid = conn.execute("SELECT user_id FROM PaymentMethods WHERE is_default LIMIT 1").fetchone()["user_id"]
    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute("INSERT INTO PaymentMethods (user_id, label, method_type, is_default)"
                     " VALUES (%s, 'Second default', 'credit_card', TRUE)", (uid,))


def test_full_card_number_is_rejected(conn):
    for bad in ("4111111111111111", "4111 1111 1111 1111", "12345"):
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute("INSERT INTO PaymentMethods (user_id, label, method_type, masked_details)"
                         " VALUES (2, %s, 'credit_card', %s)", ("t" + bad[:4], bad))
        conn.rollback()
    conn.execute("INSERT INTO PaymentMethods (user_id, label, method_type, masked_details)"
                 " VALUES (2, 'ok masked', 'credit_card', '**** 1234')")


def test_new_default_replaces_old_default(user_client, conn):
    r = user_client.post("/payment-methods/new", data={"label": "Fresh default", "method_type": "debit_card",
                                                       "masked_details": "**** 0001", "is_default": "on"})
    assert r.status_code == 302
    rows = conn.execute("SELECT label FROM PaymentMethods WHERE user_id = 2 AND is_default").fetchall()
    assert [x["label"] for x in rows] == ["Fresh default"]
    mid = conn.execute("SELECT payment_method_id FROM PaymentMethods WHERE label = 'Fresh default'").fetchone()["payment_method_id"]
    user_client.post(f"/payment-methods/{mid}/delete")


def test_cannot_record_payment_for_foreign_subscription(user_client, conn):
    sid = conn.execute("SELECT subscription_id FROM Subscriptions WHERE user_id <> 2 LIMIT 1").fetchone()["subscription_id"]
    before = conn.execute("SELECT count(*) AS n FROM PaymentHistory").fetchone()["n"]
    user_client.post("/payments/new", data={"subscription_id": sid, "amount": "10", "currency": "TRY",
                                            "due_at": "2026-11-01", "status": "paid"})
    conn.rollback()
    assert conn.execute("SELECT count(*) AS n FROM PaymentHistory").fetchone()["n"] == before


def test_record_and_delete_own_payment(user_client, conn):
    sid = conn.execute("SELECT subscription_id FROM Subscriptions WHERE user_id = 2 LIMIT 1").fetchone()["subscription_id"]
    r = user_client.post("/payments/new", data={"subscription_id": sid, "amount": "12.50", "currency": "TRY",
                                                "due_at": "2026-11-05", "status": "failed", "note": "test"})
    assert r.status_code == 302
    pid = conn.execute("SELECT payment_id, paid_at FROM PaymentHistory WHERE note = 'test'").fetchone()
    assert pid["paid_at"] is None  # failed payments have no payment time
    assert user_client.post(f"/payments/{pid['payment_id']}/delete").status_code == 302


def test_paid_without_paid_at_is_rejected_by_database(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO PaymentHistory (subscription_id, amount, currency, due_at, status)"
                     " VALUES (1, 5, 'TRY', '2026-01-01', 'paid')")


def test_cq04_failure_rate_is_decimal(user_client, conn):
    sql = open("db/queries/cq04_payment_stats.sql", encoding="utf-8").read()
    rows = conn.execute(sql, {"user_id": 2, "months": 60}).fetchall()
    assert rows and all(0 <= r["failure_rate_pct"] <= 100 for r in rows)
    assert any(r["failure_rate_pct"] % 1 != 0 or r["failure_rate_pct"] in (0, 100) for r in rows)
    assert user_client.get("/payments/stats").status_code == 200


def test_deleting_method_keeps_history(conn):
    pm = conn.execute("SELECT payment_method_id FROM PaymentHistory WHERE payment_method_id IS NOT NULL LIMIT 1").fetchone()["payment_method_id"]
    conn.execute("DELETE FROM PaymentMethods WHERE payment_method_id = %s", (pm,))
    assert conn.execute("SELECT count(*) AS n FROM PaymentHistory WHERE payment_method_id = %s", (pm,)).fetchone()["n"] == 0
