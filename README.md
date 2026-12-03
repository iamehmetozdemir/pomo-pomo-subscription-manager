# Pomo Pomo – Personal Subscription Management Platform

BBF302E Database Systems · Fall 2026 · Team **Pomo Pomo**
Flask + PostgreSQL (psycopg 3, raw parameterized SQL, **no ORM**, no SQLite) with Jinja templates.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
createdb pomopomo                    # or: psql -c "CREATE DATABASE pomopomo"
cp .env.example .env                 # then edit DATABASE_URL / SECRET_KEY
python db/init_db.py --reset         # creates the 10 tables from db/schema/*.sql
python db/seed.py                    # inserts the demo data (fixed random seed)
flask --app run run                  # http://127.0.0.1:5000
```

Tests (use a separate database, set `TEST_DATABASE_URL` in `.env`): `python -m pytest -q`

## Demo accounts (demo data only)

| Role | E-mail | Password |
|---|---|---|
| Admin | `admin@example.com` | `Demo1234!` |
| User | `user1@example.com` … `user14@example.com` | `Demo1234!` |

`user7` and `user12` are deactivated accounts (login is refused on purpose).

## Layout

```
run.py                      entry point
app/__init__.py             app factory, automatic blueprint discovery, CSRF, error pages
app/db.py                   psycopg 3 helpers (query_all, query_one, execute, transaction, load_query)
app/auth.py                 login_required / user_required / admin_required
app/routes/                 one module per feature, each exposes `bp`
app/templates/, app/static/ Jinja templates and CSS
db/schema/NN_*.sql          one CREATE TABLE file per table (numbered by dependency order)
db/seed/NN_*.py             one seed module per table, run in order by db/seed.py
db/queries/cqNN_*.sql       the seven complex queries (CQ-01 … CQ-07)
tests/                      pytest suite
docs/                       ER diagram, Milestone 2 document, report guide
```

## Team ownership

| Member | Tables | Requirements | Complex queries |
|---|---|---|---|
| Mehmet Devran Özdemir | Subscriptions, Categories | FR-04, FR-09 | CQ-01, CQ-02 |
| Ahmet Selahattin Çınar | Providers, Plans | FR-03, FR-10 | CQ-03, CQ-07 |
| Fehmi Kartal | PaymentMethods, PaymentHistory | FR-05, FR-06 | CQ-04 |
| Muhammed Sait Çağlar | Users, UserProfiles | FR-01, FR-02, FR-11 | CQ-05 |
| Eren Esat Durmuş | SubscriptionChanges, Reminders | FR-07, FR-08 | CQ-06 |

Every member commits only their own files with their own GitHub account.
