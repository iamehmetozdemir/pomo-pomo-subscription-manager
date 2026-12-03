"""Populate the database by running db/seed/NN_*.py in numeric order.

Every seed module exposes run(conn, fake, rng). One connection, one fixed
random seed: the same data is produced on every machine (dates are relative
to today, so renewals and reminders always lie in the near future).

Usage:  python db/seed.py
"""
import importlib.util
import os
import random
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from faker import Faker

SEED_DIR = Path(__file__).resolve().parent / "seed"
SEED = 2026


def seed_files():
    return sorted(SEED_DIR.glob("[0-9][0-9]_*.py"))


def seed_db(database_url):
    fake = Faker("en_US")
    Faker.seed(SEED)
    rng = random.Random(SEED)
    with psycopg.connect(database_url) as conn:  # one transaction: all or nothing
        for f in seed_files():
            spec = importlib.util.spec_from_file_location(f.stem, f)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            count = module.run(conn, fake, rng)
            print(f"{f.name}: {count} rows")
        conn.commit()


if __name__ == "__main__":
    load_dotenv()
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL is not set (copy .env.example to .env)")
    seed_db(url)
