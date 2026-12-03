"""Create the database tables from db/schema/*.sql (applied in numeric order).

Usage:
    python db/init_db.py            # create tables (fails if they already exist)
    python db/init_db.py --reset    # drop the project tables first, then create them
"""
import argparse
import os
import re
import sys
from pathlib import Path

import psycopg
from psycopg import sql
from dotenv import load_dotenv

SCHEMA_DIR = Path(__file__).resolve().parent / "schema"


def schema_files():
    return sorted(SCHEMA_DIR.glob("[0-9][0-9]_*.sql"))


def table_names(files):
    names = []
    for f in files:
        names += re.findall(r"CREATE TABLE\s+(\w+)", f.read_text(encoding="utf-8"), re.I)
    return names


def init_db(database_url, reset=False):
    files = schema_files()
    with psycopg.connect(database_url, autocommit=True) as conn:
        if reset:
            for name in reversed(table_names(files)):
                conn.execute(sql.SQL("DROP TABLE IF EXISTS {} CASCADE").format(sql.Identifier(name.lower())))
        for f in files:
            conn.execute(f.read_text(encoding="utf-8"))
            print(f"applied {f.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="drop existing project tables first")
    args = parser.parse_args()
    load_dotenv()
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL is not set (copy .env.example to .env)")
    init_db(url, reset=args.reset)
