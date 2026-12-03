"""Seed Subscriptions: 100 subscriptions owned by the 14 regular users (owner: Mehmet)."""
from datetime import date, datetime, timedelta, timezone

from dateutil.relativedelta import relativedelta

CATEGORY_OF = {
    "Netflix": "Entertainment", "Disney Plus": "Entertainment", "Amazon Prime": "Entertainment",
    "YouTube Premium": "Entertainment", "BluTV": "Entertainment", "Exxen": "Entertainment",
    "Spotify": "Music", "Apple Music": "Music", "Audible": "Music",
    "Adobe Creative Cloud": "Software", "GitHub": "Software", "Microsoft 365": "Software",
    "iCloud": "Cloud storage", "Google One": "Cloud storage", "Dropbox": "Cloud storage",
    "The Economist": "News", "Medium": "News",
    "Duolingo": "Education", "Coursera": "Education", "Udemy": "Education", "MasterClass": "Education",
    "Headspace": "Fitness", "Calm": "Fitness", "Strava": "Fitness", "Peloton": "Fitness",
    "PlayStation Plus": "Gaming", "Xbox Game Pass": "Gaming", "Nintendo Switch Online": "Gaming",
    "Notion": "Productivity", "Slack": "Productivity",
}


def add_interval(start, interval, k):
    if interval == "weekly":
        return start + timedelta(weeks=k)
    months = {"monthly": 1, "quarterly": 3, "yearly": 12}[interval]
    return start + relativedelta(months=months * k)


def next_renewal(start, interval, today):
    k = 0
    while add_interval(start, interval, k) < today:
        k += 1
    return add_interval(start, interval, k)


def run(conn, fake, rng):
    today = date.today()
    now = datetime.now(timezone.utc)
    with conn.cursor() as cur:
        cur.execute("SELECT user_id FROM Users WHERE role = 'user' ORDER BY user_id")
        users = [r[0] for r in cur.fetchall()]
        cur.execute("SELECT category_id, name FROM Categories")
        cat_id = {name: cid for cid, name in cur.fetchall()}
        cur.execute(
            "SELECT p.plan_id, pr.name, p.default_price, p.currency, p.billing_interval, p.plan_name"
            " FROM Plans p JOIN Providers pr ON pr.provider_id = p.provider_id ORDER BY p.plan_id"
        )
        plans = cur.fetchall()

        rows = []
        for i in range(100):
            user_id = users[i % len(users)]
            plan_id, provider, price, currency, interval, plan_name = plans[(i * 7 + rng.randrange(3)) % len(plans)]
            # a few subscriptions are filed under 'Other' so that every category is used
            category = "Other" if i % 17 == 0 else CATEGORY_OF[provider]
            final_price = round(float(price) * rng.choice([1, 1, 1, 1, 0.9, 1.1]), 2)
            start = today - timedelta(days=rng.randint(40, 720))
            status = rng.choices(["active", "paused", "cancelled"], weights=[70, 12, 18])[0]
            renewal = next_renewal(start, interval, today)
            reviewed = now - timedelta(days=rng.randint(0, 200), hours=rng.randint(0, 23))
            custom = f"{provider} ({fake.first_name()}'s)" if rng.random() < 0.15 else None
            rows.append((user_id, plan_id, cat_id[category], custom, final_price, currency, interval,
                         start, renewal, status, reviewed))
        cur.executemany(
            "INSERT INTO Subscriptions (user_id, plan_id, category_id, custom_name, price, currency,"
            " billing_interval, start_date, next_renewal_date, status, last_reviewed_at)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            rows,
        )
    return len(rows)
