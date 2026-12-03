"""Seed UserProfiles: exactly one profile per user (owner: Sait)."""

ZONES = ["Europe/Istanbul", "Europe/Istanbul", "Europe/Berlin", "Europe/London", "America/New_York"]
CURRENCIES = ["TRY", "TRY", "TRY", "USD", "EUR"]
PREFS = ["in_app", "in_app", "email", "sms"]


def run(conn, fake, rng):
    with conn.cursor() as cur:
        cur.execute("SELECT user_id, role FROM Users ORDER BY user_id")
        users = cur.fetchall()
        rows = []
        for user_id, role in users:
            name = "System Admin" if role == "admin" else fake.name()
            rows.append((user_id, name, rng.choice(CURRENCIES), rng.choice(ZONES), rng.choice(PREFS)))
        cur.executemany(
            "INSERT INTO UserProfiles (user_id, display_name, preferred_currency, timezone, reminder_preference)"
            " VALUES (%s, %s, %s, %s, %s)",
            rows,
        )
    return len(rows)
