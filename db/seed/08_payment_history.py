"""Seed PaymentHistory: 300 payments generated from subscription dates (owner: Fehmi)."""
from datetime import date, datetime, time, timedelta, timezone

from dateutil.relativedelta import relativedelta


def add_interval(start, interval, k):
    if interval == "weekly":
        return start + timedelta(weeks=k)
    return start + relativedelta(months={"monthly": 1, "quarterly": 3, "yearly": 12}[interval] * k)


def run(conn, fake, rng):
    today = date.today()
    now = datetime.now(timezone.utc)
    with conn.cursor() as cur:
        cur.execute(
            "SELECT subscription_id, user_id, price, currency, billing_interval, start_date, status"
            " FROM Subscriptions ORDER BY subscription_id"
        )
        subs = cur.fetchall()
        cur.execute("SELECT user_id, payment_method_id FROM PaymentMethods ORDER BY payment_method_id")
        methods = {}
        for user_id, pm in cur.fetchall():
            methods.setdefault(user_id, []).append(pm)

        candidates = []
        for sub_id, user_id, price, currency, interval, start, status in subs:
            k, due = 0, start
            while due < today and k < 60:
                candidates.append((sub_id, user_id, price, currency, due))
                k += 1
                due = add_interval(start, interval, k)
        chosen = sorted(rng.sample(candidates, 300), key=lambda c: (c[0], c[4]))

        rows = []
        for sub_id, user_id, price, currency, due in chosen:
            status = rng.choices(["paid", "failed", "pending", "refunded"], weights=[85, 8, 5, 2])[0]
            if status in ("paid", "refunded"):
                paid_at = min(datetime.combine(due, time(10, 0), tzinfo=timezone.utc) + timedelta(days=rng.randint(0, 2)), now)
            else:
                paid_at = None
            owned = methods.get(user_id, [])
            method = rng.choice(owned) if owned and rng.random() > 0.08 else None  # method of the owner or NULL
            note = {"failed": "Card declined", "refunded": "Refund requested"}.get(status)
            rows.append((sub_id, method, price, currency, due, paid_at, status, note))
        cur.executemany(
            "INSERT INTO PaymentHistory (subscription_id, payment_method_id, amount, currency, due_at,"
            " paid_at, status, note) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            rows,
        )
    return len(rows)
