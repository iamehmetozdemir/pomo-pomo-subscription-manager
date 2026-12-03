"""Database access helpers: psycopg 3 + raw, parameterized SQL (no ORM).

The connection runs in autocommit mode, so a single statement is committed
immediately and `transaction()` opens a real BEGIN ... COMMIT block for
multi-statement writes (rolled back automatically on any exception).
"""
from contextlib import contextmanager
from pathlib import Path

import psycopg
from flask import current_app, g
from psycopg.rows import dict_row

QUERY_DIR = Path(__file__).resolve().parent.parent / "db" / "queries"


def get_conn():
    if "db" not in g:
        g.db = psycopg.connect(
            current_app.config["DATABASE_URL"], autocommit=True, row_factory=dict_row
        )
    return g.db


def close_conn(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query_all(sql, params=None):
    with get_conn().cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def query_one(sql, params=None):
    with get_conn().cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def execute(sql, params=None):
    """Run one INSERT/UPDATE/DELETE. Returns the row (if RETURNING) or the row count."""
    with get_conn().cursor() as cur:
        cur.execute(sql, params)
        if cur.description is not None:
            return cur.fetchone()
        return cur.rowcount


@contextmanager
def transaction():
    """Yield a cursor inside one transaction: commit on success, rollback on error."""
    conn = get_conn()
    with conn.transaction():
        with conn.cursor() as cur:
            yield cur


def load_query(name):
    """Read db/queries/<name>.sql (complex queries live in their own files)."""
    return (QUERY_DIR / f"{name}.sql").read_text(encoding="utf-8")


def ping():
    return query_one("SELECT 1 AS ok")["ok"]
