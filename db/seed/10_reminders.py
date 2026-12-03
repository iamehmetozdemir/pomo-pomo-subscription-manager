"""Seed Reminders: 80 reminders before renewal dates (owner: Eren)."""
from datetime import date, datetime, time, timedelta, timezone

CHANNELS = ["in_app", "in_app", "email", "sms"]


def at_nine(day):
    return datetime.combine(day, time(9, 0), tzinfo=timezone.utc)


def run(conn, fake, rng):
    today = date.today()
    now = datetime.now(timezone.utc)
    rows = []
    with conn.cursor() as cur:
        cur.execute(
            "SELECT subscription_id, next_renewal_date FROM Subscriptions"
            " WHERE status = 'active' AND next_renewal_date >= %s ORDER BY next_renewal_date, subscription_id",
            (today + timedelta(days=2),),
        )
        upcoming = cur.fetchall()
        # pending reminders for upcoming renewals (always in the future, always before the renewal date)
        for sub_id, renewal in upcoming[:55]:
            day = renewal - timedelta(days=rng.randint(1, 3))
            if day <= today:
                day = today + timedelta(days=1)
            rows.append((sub_id, at_nine(day), rng.choice(CHANNELS), "pending", None))
        # completed reminders of earlier billing cycles
        cur.execute(
            "SELECT subscription_id, next_renewal_date FROM Subscriptions WHERE status <> 'cancelled' ORDER BY subscription_id"
        )
        history = cur.fetchall()
        i = 0
        while len(rows) < 80 and i < 10 * len(history):
            sub_id, renewal = history[i % len(history)]
            i += 1
            day = renewal - timedelta(days=rng.randint(31, 150))
            when_ = at_nine(day)
            if when_ < now:
                rows.append((sub_id, when_, rng.choice(CHANNELS), "completed", when_ + timedelta(minutes=rng.randint(1, 600))))
        rows = rows[:80]
        cur.executemany(
            "INSERT INTO Reminders (subscription_id, remind_at, channel, status, completed_at)"
            " VALUES (%s, %s, %s, %s, %s)",
            rows,
        )
    return len(rows)
