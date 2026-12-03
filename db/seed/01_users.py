"""Seed Users: 1 admin + 14 regular users (owner: Sait).

Demo logins (demo data only): admin@example.com / user1@example.com ... user14@example.com,
all with the password Demo1234!  Passwords are stored as werkzeug hashes.
"""
from werkzeug.security import generate_password_hash

DEMO_PASSWORD = "Demo1234!"
INACTIVE = {7, 12}  # user7 and user12 are deactivated accounts (to test filtering/login)


def run(conn, fake, rng):
    rows = [("admin@example.com", generate_password_hash(DEMO_PASSWORD), "admin", True)]
    for i in range(1, 15):
        rows.append((f"user{i}@example.com", generate_password_hash(DEMO_PASSWORD), "user", i not in INACTIVE))
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO Users (email, password_hash, role, is_active) VALUES (%s, %s, %s, %s)", rows
        )
    return len(rows)
