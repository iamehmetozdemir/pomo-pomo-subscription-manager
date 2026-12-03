"""Seed Providers: 30 real-world provider names with generated URLs (owner: Ahmet)."""
import re

PROVIDERS = [
    "Netflix", "Spotify", "YouTube Premium", "Disney Plus", "Amazon Prime", "Apple Music", "iCloud",
    "Google One", "Dropbox", "Microsoft 365", "Adobe Creative Cloud", "Notion", "Slack", "GitHub",
    "Duolingo", "Coursera", "Udemy", "MasterClass", "Headspace", "Calm", "Strava", "Peloton",
    "PlayStation Plus", "Xbox Game Pass", "Nintendo Switch Online", "The Economist", "Medium",
    "Audible", "BluTV", "Exxen",
]
INACTIVE = {"Peloton", "Medium", "Exxen"}  # discontinued/unavailable: tests the is_active filter


def run(conn, fake, rng):
    rows = []
    for name in PROVIDERS:
        slug = re.sub(r"[^a-z0-9]", "", name.lower())
        rows.append((name, f"https://www.{slug}.com", f"https://help.{slug}.com", name not in INACTIVE))
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO Providers (name, website_url, support_url, is_active) VALUES (%s, %s, %s, %s)", rows
        )
    return len(rows)
