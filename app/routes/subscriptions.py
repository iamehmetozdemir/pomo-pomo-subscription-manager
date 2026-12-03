"""Subscription CRUD (FR-04), filter/sort (FR-10 view), review marker - owner: Mehmet.

Every statement is restricted to the session user (AND user_id = %s).
A change of plan, price or status writes a SubscriptionChanges row in the SAME transaction.
"""
from datetime import date, timedelta

import psycopg
from dateutil.relativedelta import relativedelta
from flask import Blueprint, abort, flash, g, redirect, render_template, request

from app import db
from app.auth import user_required
from app.utils import CURRENCIES, INTERVALS, clean, parse_date, parse_decimal, pick

bp = Blueprint("subscriptions", __name__, url_prefix="/subscriptions")

STATUSES = ("active", "paused", "cancelled")
SORTS = {  # whitelist for ORDER BY
    "renewal": "s.next_renewal_date, s.subscription_id",
    "price_desc": "s.price DESC, s.subscription_id",
    "price_asc": "s.price, s.subscription_id",
    "name": "pr.name, p.plan_name",
    "start": "s.start_date DESC",
}


def _advance(start, interval):
    """First renewal date: one billing interval after the start date."""
    if interval == "weekly":
        return start + timedelta(weeks=1)
    return start + relativedelta(months={"monthly": 1, "quarterly": 3, "yearly": 12}[interval])


def _plans():
    return db.query_all(
        "SELECT p.plan_id, pr.name AS provider, p.plan_name, p.default_price, p.currency, p.billing_interval"
        " FROM Plans p JOIN Providers pr ON pr.provider_id = p.provider_id"
        " WHERE pr.is_active ORDER BY pr.name, p.plan_name"
    )


def _categories():
    return db.query_all("SELECT category_id, name FROM Categories ORDER BY name")


def _own(subscription_id):
    row = db.query_one(
        "SELECT s.*, p.plan_name, pr.name AS provider FROM Subscriptions s"
        " JOIN Plans p ON p.plan_id = s.plan_id JOIN Providers pr ON pr.provider_id = p.provider_id"
        " WHERE s.subscription_id = %s AND s.user_id = %s",
        (subscription_id, g.user["user_id"]),
    )
    if row is None:
        abort(404)  # not found OR belongs to somebody else: do not reveal which
    return row


@bp.route("")
@user_required
def index():
    status = pick(request.args.get("status"), STATUSES)
    category = request.args.get("category", type=int)
    provider = clean(request.args.get("provider"))
    due_before = parse_date(request.args.get("due_before")) if request.args.get("due_before") else None
    max_price = parse_decimal(request.args.get("max_price")) if request.args.get("max_price") else None
    sort = pick(request.args.get("sort"), SORTS, "renewal")
    conditions, params = ["s.user_id = %s"], [g.user["user_id"]]
    if status:
        conditions.append("s.status = %s")
        params.append(status)
    if category:
        conditions.append("s.category_id = %s")
        params.append(category)
    if provider:
        conditions.append("pr.name ILIKE %s")
        params.append(f"%{provider}%")
    if due_before:
        conditions.append("s.next_renewal_date <= %s")
        params.append(due_before)
    if max_price is not None:
        conditions.append("s.price <= %s")
        params.append(max_price)
    rows = db.query_all(
        "SELECT s.subscription_id, COALESCE(s.custom_name, pr.name || ' ' || p.plan_name) AS name,"
        " pr.name AS provider, c.name AS category, s.price, s.currency, s.billing_interval,"
        " s.next_renewal_date, s.status"
        " FROM Subscriptions s JOIN Plans p ON p.plan_id = s.plan_id"
        " JOIN Providers pr ON pr.provider_id = p.provider_id"
        " JOIN Categories c ON c.category_id = s.category_id"
        " WHERE " + " AND ".join(conditions) + " ORDER BY " + SORTS[sort] + " LIMIT 200",
        params,
    )
    return render_template("subscriptions/index.html", rows=rows, categories=_categories(),
                           statuses=STATUSES, sorts=SORTS, f=request.args)


@bp.route("/new", methods=["GET", "POST"])
@user_required
def new():
    if request.method == "POST":
        try:
            plan_id = request.form.get("plan_id", type=int)
            category_id = request.form.get("category_id", type=int)
            start = parse_date(request.form.get("start_date")) or date.today()
            plan = db.query_one(
                "SELECT default_price, currency, billing_interval FROM Plans WHERE plan_id = %s", (plan_id,)
            )
            if plan is None or not category_id:
                raise ValueError("Choose a plan and a category.")
            price = parse_decimal(request.form.get("price"))
            price = plan["default_price"] if price is None else price
            currency = pick(request.form.get("currency"), CURRENCIES, plan["currency"])
            interval = pick(request.form.get("billing_interval"), INTERVALS, plan["billing_interval"])
            renewal = parse_date(request.form.get("next_renewal_date")) or _advance(start, interval)
            row = db.execute(
                "INSERT INTO Subscriptions (user_id, plan_id, category_id, custom_name, price, currency,"
                " billing_interval, start_date, next_renewal_date) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)"
                " RETURNING subscription_id",
                (g.user["user_id"], plan_id, category_id, clean(request.form.get("custom_name")),
                 price, currency, interval, start, renewal),
            )
            flash("Subscription created.", "success")
            return redirect(f"/subscriptions/{row['subscription_id']}")
        except ValueError as e:
            flash(str(e), "error")
        except psycopg.errors.CheckViolation:
            flash("Invalid values: the price cannot be negative and the renewal date cannot precede the start date.", "error")
    return render_template("subscriptions/form.html", s=None, plans=_plans(), categories=_categories(),
                           currencies=CURRENCIES, intervals=INTERVALS, statuses=STATUSES,
                           preselect=request.args.get("plan_id", type=int), today=date.today())


@bp.route("/<int:subscription_id>")
@user_required
def detail(subscription_id):
    s = _own(subscription_id)
    cat = db.query_one("SELECT name FROM Categories WHERE category_id = %s", (s["category_id"],))
    return render_template("subscriptions/detail.html", s=s, category=cat["name"])


@bp.route("/<int:subscription_id>/edit", methods=["GET", "POST"])
@user_required
def edit(subscription_id):
    old = _own(subscription_id)
    if request.method == "POST":
        try:
            plan_id = request.form.get("plan_id", type=int)
            category_id = request.form.get("category_id", type=int)
            price = parse_decimal(request.form.get("price"))
            status = pick(request.form.get("status"), STATUSES)
            currency = pick(request.form.get("currency"), CURRENCIES)
            interval = pick(request.form.get("billing_interval"), INTERVALS)
            start = parse_date(request.form.get("start_date"))
            renewal = parse_date(request.form.get("next_renewal_date"))
            new_plan = db.query_one("SELECT plan_name FROM Plans WHERE plan_id = %s", (plan_id,))
            if not (new_plan and category_id and price is not None and status and currency
                    and interval and start and renewal):
                raise ValueError("All fields except the custom name are required.")
            with db.transaction() as cur:
                cur.execute(
                    "UPDATE Subscriptions SET plan_id=%s, category_id=%s, custom_name=%s, price=%s,"
                    " currency=%s, billing_interval=%s, start_date=%s, next_renewal_date=%s, status=%s,"
                    " last_reviewed_at = now() WHERE subscription_id = %s AND user_id = %s",
                    (plan_id, category_id, clean(request.form.get("custom_name")), price, currency,
                     interval, start, renewal, status, subscription_id, g.user["user_id"]),
                )
                changes = []
                if plan_id != old["plan_id"]:
                    changes.append(("plan", old["plan_name"], new_plan["plan_name"]))
                if price != old["price"]:
                    changes.append(("price", f"{old['price']:.2f}", f"{price:.2f}"))
                if status != old["status"]:
                    changes.append(("status", old["status"], status))
                for kind, before, after in changes:
                    cur.execute(
                        "INSERT INTO SubscriptionChanges (subscription_id, change_type, old_value, new_value)"
                        " VALUES (%s, %s, %s, %s)",
                        (subscription_id, kind, before, after),
                    )
            flash("Subscription updated." + (f" {len(changes)} change(s) recorded." if changes else ""), "success")
            return redirect(f"/subscriptions/{subscription_id}")
        except ValueError as e:
            flash(str(e), "error")
        except psycopg.errors.CheckViolation:
            flash("Invalid values: the price cannot be negative and the renewal date cannot precede the start date.", "error")
    return render_template("subscriptions/form.html", s=old, plans=_plans(), categories=_categories(),
                           currencies=CURRENCIES, intervals=INTERVALS, statuses=STATUSES,
                           preselect=None, today=date.today())


@bp.route("/<int:subscription_id>/review", methods=["POST"])
@user_required
def review(subscription_id):
    n = db.execute(
        "UPDATE Subscriptions SET last_reviewed_at = now() WHERE subscription_id = %s AND user_id = %s",
        (subscription_id, g.user["user_id"]),
    )
    if n == 0:
        abort(404)
    flash("Marked as reviewed.", "success")
    return redirect(f"/subscriptions/{subscription_id}")


@bp.route("/<int:subscription_id>/delete", methods=["POST"])
@user_required
def delete(subscription_id):
    n = db.execute(
        "DELETE FROM Subscriptions WHERE subscription_id = %s AND user_id = %s",
        (subscription_id, g.user["user_id"]),
    )
    if n == 0:
        abort(404)
    flash("Subscription deleted together with its payments, history and reminders.", "success")
    return redirect("/subscriptions")
