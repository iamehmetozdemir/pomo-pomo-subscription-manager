"""Provider/plan catalog: browse, search, filter, sort (FR-10), admin maintenance (FR-03),
and CQ-03 (most expensive plans by estimated monthly cost) - owner: Ahmet."""
import psycopg
from flask import Blueprint, abort, flash, redirect, render_template, request

from app import db
from app.auth import admin_required, login_required, user_required
from app.utils import CURRENCIES, INTERVALS, clean, parse_decimal, pick

bp = Blueprint("catalog", __name__)

# ORDER BY comes only from this whitelist, never from user text.
PLAN_SORT = {
    "provider": "pr.name, p.plan_name",
    "plan": "p.plan_name, pr.name",
    "price_asc": "p.default_price, pr.name",
    "price_desc": "p.default_price DESC, pr.name",
}


@bp.route("/catalog")
@login_required
def index():
    q = clean(request.args.get("q"))
    currency = pick(request.args.get("currency"), CURRENCIES)
    interval = pick(request.args.get("interval"), INTERVALS)
    sort = pick(request.args.get("sort"), PLAN_SORT, "provider")
    conditions, params = ["pr.is_active"], []          # constant SQL fragments, values stay parameters
    if q:
        conditions.append("(pr.name ILIKE %s OR p.plan_name ILIKE %s)")
        params += [f"%{q}%", f"%{q}%"]
    if currency:
        conditions.append("p.currency = %s")
        params.append(currency)
    if interval:
        conditions.append("p.billing_interval = %s")
        params.append(interval)
    sql = (
        "SELECT pr.provider_id, pr.name AS provider, pr.website_url, p.plan_id, p.plan_name,"
        " p.description, p.default_price, p.currency, p.billing_interval"
        " FROM Plans p JOIN Providers pr ON pr.provider_id = p.provider_id"
        " WHERE " + " AND ".join(conditions) + " ORDER BY " + PLAN_SORT[sort] + " LIMIT 200"
    )
    plans = db.query_all(sql, params)
    return render_template("catalog/index.html", plans=plans, q=q or "", currency=currency,
                           interval=interval, sort=sort, currencies=CURRENCIES,
                           intervals=INTERVALS, sorts=PLAN_SORT)


@bp.route("/catalog/top")
@login_required
def top_plans():
    """CQ-03: aggregates over all active subscriptions, one currency at a time."""
    currency = pick(request.args.get("currency"), CURRENCIES, "TRY")
    rows = db.query_all(db.load_query("cq03_top_plans_by_cost"), {"currency": currency, "limit": 10})
    return render_template("catalog/top.html", rows=rows, currency=currency, currencies=CURRENCIES)


# ---------------------------------------------------------------- admin: providers
@bp.route("/admin/providers", methods=["GET", "POST"])
@admin_required
def providers():
    if request.method == "POST":
        name = clean(request.form.get("name"))
        if not name:
            flash("Provider name is required.", "error")
        else:
            try:
                db.execute(
                    "INSERT INTO Providers (name, website_url, support_url) VALUES (%s, %s, %s)",
                    (name, clean(request.form.get("website_url")), clean(request.form.get("support_url"))),
                )
                flash("Provider added.", "success")
            except psycopg.errors.UniqueViolation:
                flash("A provider with this name already exists.", "error")
        return redirect("/admin/providers")
    rows = db.query_all(
        "SELECT pr.provider_id, pr.name, pr.website_url, pr.is_active, COUNT(p.plan_id) AS plan_count"
        " FROM Providers pr LEFT JOIN Plans p ON p.provider_id = pr.provider_id"
        " GROUP BY pr.provider_id, pr.name, pr.website_url, pr.is_active ORDER BY pr.name"
    )
    return render_template("catalog/providers.html", providers=rows)


@bp.route("/admin/providers/<int:provider_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_provider(provider_id):
    row = db.query_one("SELECT * FROM Providers WHERE provider_id = %s", (provider_id,))
    if row is None:
        abort(404)
    if request.method == "POST":
        name = clean(request.form.get("name"))
        if not name:
            flash("Provider name is required.", "error")
            return redirect(f"/admin/providers/{provider_id}/edit")
        try:
            db.execute(
                "UPDATE Providers SET name = %s, website_url = %s, support_url = %s, is_active = %s"
                " WHERE provider_id = %s",
                (name, clean(request.form.get("website_url")), clean(request.form.get("support_url")),
                 request.form.get("is_active") == "on", provider_id),
            )
            flash("Provider updated.", "success")
            return redirect("/admin/providers")
        except psycopg.errors.UniqueViolation:
            flash("A provider with this name already exists.", "error")
    return render_template("catalog/provider_form.html", p=row)


@bp.route("/admin/providers/<int:provider_id>/delete", methods=["POST"])
@admin_required
def delete_provider(provider_id):
    try:
        n = db.execute("DELETE FROM Providers WHERE provider_id = %s", (provider_id,))
        if n == 0:
            abort(404)
        flash("Provider deleted.", "success")
    except psycopg.errors.ForeignKeyViolation:
        # ON DELETE RESTRICT: the provider still has plans -> deactivate instead
        db.execute("UPDATE Providers SET is_active = FALSE WHERE provider_id = %s", (provider_id,))
        flash("The provider still has plans, so it was deactivated instead of deleted.", "error")
    return redirect("/admin/providers")


# ---------------------------------------------------------------- admin: plans
def _read_plan_form():
    provider_id = request.form.get("provider_id", type=int)
    plan_name = clean(request.form.get("plan_name"))
    price = parse_decimal(request.form.get("default_price"))
    currency = pick(request.form.get("currency"), CURRENCIES)
    interval = pick(request.form.get("billing_interval"), INTERVALS)
    if not (provider_id and plan_name and price is not None and currency and interval):
        raise ValueError("Provider, plan name, price, currency and interval are required.")
    return provider_id, plan_name, clean(request.form.get("description")), price, currency, interval


@bp.route("/admin/plans", methods=["GET", "POST"])
@admin_required
def plans():
    if request.method == "POST":
        try:
            db.execute(
                "INSERT INTO Plans (provider_id, plan_name, description, default_price, currency,"
                " billing_interval) VALUES (%s, %s, %s, %s, %s, %s)",
                _read_plan_form(),
            )
            flash("Plan added.", "success")
        except ValueError as e:
            flash(str(e), "error")
        except psycopg.errors.UniqueViolation:
            flash("This provider already has a plan with that name.", "error")
        except psycopg.errors.CheckViolation:
            flash("The price must not be negative.", "error")
        return redirect("/admin/plans")
    rows = db.query_all(
        "SELECT p.plan_id, pr.name AS provider, p.plan_name, p.default_price, p.currency,"
        " p.billing_interval,"
        " (SELECT COUNT(*) FROM Subscriptions s WHERE s.plan_id = p.plan_id) AS in_use"
        " FROM Plans p JOIN Providers pr ON pr.provider_id = p.provider_id ORDER BY pr.name, p.plan_name"
    )
    provs = db.query_all("SELECT provider_id, name FROM Providers ORDER BY name")
    return render_template("catalog/plans.html", plans=rows, providers=provs,
                           currencies=CURRENCIES, intervals=INTERVALS)


@bp.route("/admin/plans/<int:plan_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_plan(plan_id):
    row = db.query_one("SELECT * FROM Plans WHERE plan_id = %s", (plan_id,))
    if row is None:
        abort(404)
    if request.method == "POST":
        try:
            db.execute(
                "UPDATE Plans SET provider_id = %s, plan_name = %s, description = %s, default_price = %s,"
                " currency = %s, billing_interval = %s WHERE plan_id = %s",
                _read_plan_form() + (plan_id,),
            )
            flash("Plan updated.", "success")
            return redirect("/admin/plans")
        except ValueError as e:
            flash(str(e), "error")
        except psycopg.errors.UniqueViolation:
            flash("This provider already has a plan with that name.", "error")
        except psycopg.errors.CheckViolation:
            flash("The price must not be negative.", "error")
    provs = db.query_all("SELECT provider_id, name FROM Providers ORDER BY name")
    return render_template("catalog/plan_form.html", p=row, providers=provs,
                           currencies=CURRENCIES, intervals=INTERVALS)


@bp.route("/admin/plans/<int:plan_id>/delete", methods=["POST"])
@admin_required
def delete_plan(plan_id):
    try:
        n = db.execute("DELETE FROM Plans WHERE plan_id = %s", (plan_id,))
        if n == 0:
            abort(404)
        flash("Plan deleted.", "success")
    except psycopg.errors.ForeignKeyViolation:
        flash("This plan is used by subscriptions and cannot be deleted.", "error")
    return redirect("/admin/plans")
