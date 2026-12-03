"""Seed Categories: 10 curated categories (owner: Mehmet)."""

CATEGORIES = [
    ("Entertainment", "Video streaming and TV"),
    ("Music", "Music and podcasts"),
    ("Software", "Apps and developer tools"),
    ("Cloud storage", "Online file storage and backup"),
    ("News", "News, magazines and reading"),
    ("Education", "Courses and language learning"),
    ("Fitness", "Sports, health and wellbeing"),
    ("Gaming", "Game subscriptions"),
    ("Productivity", "Work and organisation tools"),
    ("Other", "Anything that fits nowhere else"),
]


def run(conn, fake, rng):
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO Categories (name, description) VALUES (%s, %s)", CATEGORIES)
    return len(CATEGORIES)
