"""Seed SubscriptionChanges: 50 price / plan / status changes (owner: Eren)."""
from datetime import date, datetime, time, timedelta, timezone


def when(start, today, rng):
    span = max(1, (today - start).days - 1)
    day = start + timedelta(days=rng.randint(1, span))
    return datetime.combine(day, time(rng.randint(8, 20), rng.randint(0, 59)), tzinfo=timezone.utc)


def run(conn, fake, rng):
    today = date.today()
    rows, used = [], set()
    with conn.cursor() as cur:
        cur.execute(
            "SELECT s.subscription_id, s.price, s.start_date, s.status, s.next_renewal_date, p.plan_name, p.provider_id"
            " FROM Subscriptions s JOIN Plans p ON p.plan_id = s.plan_id ORDER BY s.subscription_id"
        )
        subs = cur.fetchall()
        cur.execute("SELECT provider_id, plan_name FROM Plans ORDER BY plan_id")
        by_provider = {}
        for provider_id, plan_name in cur.fetchall():
            by_provider.setdefault(provider_id, []).append(plan_name)

        # 1) price increases on active subscriptions that renew soon (feeds CQ-06 price alerts)
        soon = [s for s in subs if s[3] == "active" and today + timedelta(days=2) <= s[4] <= today + timedelta(days=9)]
        for s in soon[:8]:
            sub_id, price, start = s[0], s[1], s[2]
            old = round(float(price) / 1.15, 2)
            rows.append((sub_id, when(start, today, rng), "price", f"{old:.2f}", f"{float(price):.2f}", "Provider price increase"))
            used.add(sub_id)
        # 2) other price changes (mostly increases, some decreases)
        for s in subs:
            if len([r for r in rows if r[2] == "price"]) >= 28:
                break
            sub_id, price, start = s[0], s[1], s[2]
            if sub_id in used or (today - start).days < 60 or float(price) == 0:
                continue
            if rng.random() < 0.35:
                factor = rng.choice([1.15, 1.2, 1.25, 0.9])
                old = round(float(price) / factor, 2)
                rows.append((sub_id, when(start, today, rng), "price", f"{old:.2f}", f"{float(price):.2f}", None))
                used.add(sub_id)
        # 3) status changes for paused / cancelled subscriptions
        for s in subs:
            if len([r for r in rows if r[2] == "status"]) >= 14:
                break
            sub_id, start, status = s[0], s[2], s[3]
            if status in ("paused", "cancelled") and (today - start).days > 30:
                rows.append((sub_id, when(start, today, rng), "status", "active", status, "Changed by the user"))
        # 4) plan changes (switched to another plan of the same provider)
        for s in subs:
            if len(rows) >= 50:
                break
            sub_id, start, plan_name, provider_id = s[0], s[2], s[5], s[6]
            options = [n for n in by_provider[provider_id] if n != plan_name]
            if options and (today - start).days > 90 and rng.random() < 0.3 and len(rows) < 50:
                rows.append((sub_id, when(start, today, rng), "plan", rng.choice(options), plan_name, "Plan switched"))
        rows = rows[:50]
        cur.executemany(
            "INSERT INTO SubscriptionChanges (subscription_id, changed_at, change_type, old_value, new_value, note)"
            " VALUES (%s, %s, %s, %s, %s, %s)",
            rows,
        )
    return len(rows)
