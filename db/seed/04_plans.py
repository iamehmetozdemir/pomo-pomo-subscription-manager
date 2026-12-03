"""Seed Plans: 45 plans, 1-2 per provider, dummy prices (owner: Ahmet)."""

# provider -> list of (plan_name, price, currency, interval)
PLANS = {
    "Netflix": [("Standard", 229.99, "TRY", "monthly"), ("Premium", 299.99, "TRY", "monthly")],
    "Spotify": [("Individual", 59.99, "TRY", "monthly"), ("Family", 99.99, "TRY", "monthly")],
    "YouTube Premium": [("Individual", 57.99, "TRY", "monthly"), ("Student", 29.99, "TRY", "monthly")],
    "Disney Plus": [("Standard", 189.99, "TRY", "monthly")],
    "Amazon Prime": [("Monthly", 7.99, "USD", "monthly"), ("Annual", 79.00, "USD", "yearly")],
    "Apple Music": [("Individual", 54.99, "TRY", "monthly")],
    "iCloud": [("50 GB", 12.99, "TRY", "monthly"), ("200 GB", 39.99, "TRY", "monthly")],
    "Google One": [("100 GB", 29.99, "TRY", "monthly"), ("2 TB", 99.99, "TRY", "monthly")],
    "Dropbox": [("Plus", 11.99, "USD", "monthly")],
    "Microsoft 365": [("Personal", 99.99, "TRY", "monthly"), ("Family", 1299.00, "TRY", "yearly")],
    "Adobe Creative Cloud": [("Photography", 19.99, "USD", "monthly"), ("All Apps", 59.99, "USD", "monthly")],
    "Notion": [("Plus", 10.00, "USD", "monthly")],
    "Slack": [("Pro", 8.75, "USD", "monthly")],
    "GitHub": [("Pro", 4.00, "USD", "monthly"), ("Team", 4.00, "USD", "monthly")],
    "Duolingo": [("Super", 12.99, "USD", "monthly"), ("Super Yearly", 83.99, "USD", "yearly")],
    "Coursera": [("Plus Monthly", 59.00, "USD", "monthly")],
    "Udemy": [("Personal Plan", 16.58, "USD", "monthly")],
    "MasterClass": [("Standard", 120.00, "USD", "yearly")],
    "Headspace": [("Monthly", 12.99, "USD", "monthly")],
    "Calm": [("Premium", 69.99, "USD", "yearly")],
    "Strava": [("Subscription", 11.99, "USD", "monthly")],
    "Peloton": [("App One", 12.99, "USD", "monthly")],
    "PlayStation Plus": [("Essential", 8.99, "EUR", "monthly"), ("Extra", 13.99, "EUR", "monthly")],
    "Xbox Game Pass": [("Core", 9.99, "EUR", "monthly"), ("Ultimate", 17.99, "EUR", "monthly")],
    "Nintendo Switch Online": [("Individual", 19.99, "EUR", "yearly")],
    "The Economist": [("Digital", 15.00, "EUR", "monthly"), ("Weekly Edition", 4.50, "EUR", "weekly")],
    "Medium": [("Member", 5.00, "USD", "monthly")],
    "Audible": [("Plus", 7.95, "USD", "monthly"), ("Premium Plus", 14.95, "USD", "monthly")],
    "BluTV": [("Quarterly", 399.00, "TRY", "quarterly"), ("Yearly", 1199.00, "TRY", "yearly")],
    "Exxen": [("Premium", 149.00, "TRY", "monthly")],
}


def run(conn, fake, rng):
    with conn.cursor() as cur:
        cur.execute("SELECT name, provider_id FROM Providers")
        ids = dict(cur.fetchall())
        rows = []
        for provider, plans in PLANS.items():
            for plan_name, price, currency, interval in plans:
                rows.append((ids[provider], plan_name, f"{provider} {plan_name} plan", price, currency, interval))
        cur.executemany(
            "INSERT INTO Plans (provider_id, plan_name, description, default_price, currency, billing_interval)"
            " VALUES (%s, %s, %s, %s, %s, %s)",
            rows,
        )
    return len(rows)
