"""Shared pytest fixtures (owner: Eren).

The tests run against TEST_DATABASE_URL (never your development database): the schema is
re-created and seeded once per test session.
"""
import os
import sys
from pathlib import Path

import psycopg
import pytest
from dotenv import load_dotenv
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "db"))
load_dotenv(ROOT / ".env")

from app import create_app  # noqa: E402
from init_db import init_db  # noqa: E402
from seed import seed_db  # noqa: E402


@pytest.fixture(scope="session")
def test_url():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    init_db(url, reset=True)
    seed_db(url)
    return url


@pytest.fixture(scope="session")
def app(test_url):
    return create_app({"DATABASE_URL": test_url, "TESTING": True, "SECRET_KEY": "test"})


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def conn(test_url):
    """Plain connection whose changes are rolled back after each test."""
    c = psycopg.connect(test_url, row_factory=dict_row)
    yield c
    c.rollback()
    c.close()


def login(client, email="user1@example.com", password="Demo1234!"):
    return client.post("/login", data={"email": email, "password": password})


@pytest.fixture()
def user_client(app):
    c = app.test_client()
    login(c, "user1@example.com")
    return c


@pytest.fixture()
def admin_client(app):
    c = app.test_client()
    login(c, "admin@example.com")
    return c
