"""Foundation tests (Mehmet): health route, blueprint discovery, ORM-free code."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_health_runs_select_1(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.get_json() == {"status": "ok", "database": True}


def test_blueprints_are_discovered(app):
    names = set(app.blueprints)
    assert {"main", "auth", "users", "catalog", "subscriptions", "payments"} <= names


def test_unknown_page_gives_404_page(client):
    assert client.get("/nope").status_code == 404


def test_no_orm_and_no_sqlite_imports():
    banned = ("sqlalchemy", "peewee", "django.db", "sqlite3", "flask_sqlalchemy")
    for f in list((ROOT / "app").rglob("*.py")) + list((ROOT / "db").rglob("*.py")):
        text = f.read_text(encoding="utf-8").lower()
        assert not any(f"import {b}" in text or f"from {b}" in text for b in banned), f
