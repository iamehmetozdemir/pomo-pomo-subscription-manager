"""Payment methods (FR-05), payment history (FR-06) and CQ-04 statistics - owner: Fehmi.

Private data: every statement is restricted to the session user, either directly
(PaymentMethods.user_id) or through Subscriptions.user_id (PaymentHistory).
Only masked payment details are stored; the database rejects full card numbers.
"""
from datetime import date, datetime, timezone

import psycopg
from flask import Blueprint, abort, flash, g, redirect, render_template, request

from app import db
from app.auth import user_required
from app.utils import CURRENCIES, clean, parse_date, parse_decimal, pick

bp = Blueprint("payments", __name__)

METHOD_TYPES = ("credit_card", "debit_card", "bank_transfer", "digital_wallet")
PAY_STATUSES = ("paid", "failed", "pending", "refunded")


# ---------------------------------------------------------------- payment methods
@bp.route("/payment-methods")
@user_required
def methods():
    rows = db.query_all(
        "SELECT payment_method_id, label, method_type, masked_details, is_default"
        " FROM PaymentMethods WHERE user_id = %s ORDER BY is_default DESC, label",
        (g.user["user_id"],),
    )
    return render_template("payments/methods.html", methods=rows, types=METHOD_TYPES)


@bp.route("/payment-methods/new", methods=["POST"])
@user_required
def create_method():
    label = clean(request.form.get("label"))
    mtype = pick(request.form.get("method_type"), METHOD_TYPES)
    if not label or not mtype:
        flash("Label and type are required.", "error")
        return redirect("/payment-methods")
    make_default = request.form.get("is_default") == "on"
    try:
        with db.transaction() as cur:
            if make_default:  # only one default per user: clear the old one first
                cur.execute("UPDATE PaymentMethods SET is_default = FALSE WHERE user_id = %s AND is_default",
                            (g.user["user_id"],))
            cur.execute(
                "INSERT INTO PaymentMethods (user_id, label, method_type, masked_details, is_default)"
                " VALUES (%s, %s, %s, %s, %s)",
                (g.user["user_id"], label, mtype, clean(request.form.get("masked_details")), make_default),
            )
        flash("Payment method saved.", "success")
    except psycopg.errors.UniqueViolation:
        flash("You already have a payment method with this label.", "error")
    except psycopg.errors.CheckViolation:
        flash("Masked details may only contain masking characters and at most the last four digits.", "error")
    return redirect("/payment-methods")


@bp.route("/payment-methods/<int:method_id>/edit", methods=["GET", "POST"])
@user_required
def edit_method(method_id):
    row = db.query_one("SELECT * FROM PaymentMethods WHERE payment_method_id = %s AND user_id = %s",
                       (method_id, g.user["user_id"]))
    if row is None:
        abort(404)
    if request.method == "POST":
        label = clean(request.form.get("label"))
        mtype = pick(request.form.get("method_type"), METHOD_TYPES)
        make_default = request.form.get("is_default") == "on"
        if not label or not mtype:
            flash("Label and type are required.", "error")
        else:
            try:
                with db.transaction() as cur:
                    if make_default:
                        cur.execute("UPDATE PaymentMethods SET is_default = FALSE"
                                    " WHERE user_id = %s AND is_default AND payment_method_id <> %s",
                                    (g.user["user_id"], method_id))
                    cur.execute(
                        "UPDATE PaymentMethods SET label=%s, method_type=%s, masked_details=%s, is_default=%s"
                        " WHERE payment_method_id = %s AND user_id = %s",
                        (label, mtype, clean(request.form.get("masked_details")), make_default,
                         method_id, g.user["user_id"]),
                    )
                flash("Payment method updated.", "success")
                return redirect("/payment-methods")
            except psycopg.errors.UniqueViolation:
                flash("You already have a payment method with this label.", "error")
            except psycopg.errors.CheckViolation:
                flash("Masked details may only contain masking characters and at most the last four digits.", "error")
    return render_template("payments/method_form.html", m=row, types=METHOD_TYPES)


@bp.route("/payment-methods/<int:method_id>/delete", methods=["POST"])
@user_required
def delete_method(method_id):
    n = db.execute("DELETE FROM PaymentMethods WHERE payment_method_id = %s AND user_id = %s",
                   (method_id, g.user["user_id"]))  # history keeps the row, method becomes NULL
    if n == 0:
        abort(404)
    flash("Payment method deleted. Existing payments keep their record without a method.", "success")
    return redirect("/payment-methods")


# ---------------------------------------------------------------- payment history
def _own_subscriptions():
    return db.query_all(
        "SELECT s.subscription_id, COALESCE(s.custom_name, pr.name || ' ' || p.plan_name) AS name,"
        " s.price, s.currency FROM Subscriptions s JOIN Plans p ON p.plan_id = s.plan_id"
        " JOIN Providers pr ON pr.provider_id = p.provider_id WHERE s.user_id = %s ORDER BY name",
        (g.user["user_id"],),
    )


def _own_methods():
    return db.query_all("SELECT payment_method_id, label FROM PaymentMethods WHERE user_id = %s ORDER BY label",
                        (g.user["user_id"],))


def _paid_at(status, raw):
    """paid/refunded rows need a payment time (CHECK); failed/pending rows have none."""
    if status in ("paid", "refunded"):
        return datetime.fromisoformat(raw) if clean(raw) else datetime.now(timezone.utc)
    return None


@bp.route("/payments")
@user_required
def history():
    status = pick(request.args.get("status"), PAY_STATUSES)
    sub_id = request.args.get("subscription_id", type=int)
    date_from = parse_date(request.args.get("date_from")) if request.args.get("date_from") else None
    date_to = parse_date(request.args.get("date_to")) if request.args.get("date_to") else None
    conditions, params = ["s.user_id = %s"], [g.user["user_id"]]
    if status:
        conditions.append("ph.status = %s")
        params.append(status)
    if sub_id:
        conditions.append("ph.subscription_id = %s")
        params.append(sub_id)
    if date_from:
        conditions.append("ph.due_at >= %s")
        params.append(date_from)
    if date_to:
        conditions.append("ph.due_at <= %s")
        params.append(date_to)
    rows = db.query_all(
        "SELECT ph.payment_id, ph.due_at, ph.paid_at, ph.amount, ph.currency, ph.status, ph.note,"
        " COALESCE(s.custom_name, pr.name || ' ' || p.plan_name) AS subscription, pm.label AS method"
        " FROM PaymentHistory ph JOIN Subscriptions s ON s.subscription_id = ph.subscription_id"
        " JOIN Plans p ON p.plan_id = s.plan_id JOIN Providers pr ON pr.provider_id = p.provider_id"
        " LEFT JOIN PaymentMethods pm ON pm.payment_method_id = ph.payment_method_id"
        " WHERE " + " AND ".join(conditions) + " ORDER BY ph.due_at DESC, ph.payment_id DESC LIMIT 200",
        params,
    )
    return render_template("payments/history.html", rows=rows, statuses=PAY_STATUSES,
                           subs=_own_subscriptions(), f=request.args)


@bp.route("/payments/new", methods=["GET", "POST"])
@user_required
def new_payment():
    if request.method == "POST":
        try:
            sub_id = request.form.get("subscription_id", type=int)
            method_id = request.form.get("payment_method_id", type=int)
            amount = parse_decimal(request.form.get("amount"))
            currency = pick(request.form.get("currency"), CURRENCIES)
            due = parse_date(request.form.get("due_at"))
            status = pick(request.form.get("status"), PAY_STATUSES)
            if not (sub_id and amount is not None and currency and due and status):
                raise ValueError("Subscription, amount, currency, due date and status are required.")
            if method_id and db.query_one(
                    "SELECT 1 AS ok FROM PaymentMethods WHERE payment_method_id = %s AND user_id = %s",
                    (method_id, g.user["user_id"])) is None:
                raise ValueError("That payment method is not yours.")
            row = db.execute(
                "INSERT INTO PaymentHistory (subscription_id, payment_method_id, amount, currency, due_at,"
                " paid_at, status, note)"
                " SELECT s.subscription_id, %s::int, %s::numeric, %s::char(3), %s::date, %s::timestamptz, %s, %s"
                " FROM Subscriptions s WHERE s.subscription_id = %s AND s.user_id = %s"
                " RETURNING payment_id",
                (method_id, amount, currency, due, _paid_at(status, request.form.get("paid_at")), status,
                 clean(request.form.get("note")), sub_id, g.user["user_id"]),
            )
            if row is None:
                raise ValueError("That subscription is not yours.")
            flash("Payment recorded.", "success")
            return redirect("/payments")
        except ValueError as e:
            flash(str(e), "error")
        except psycopg.errors.CheckViolation:
            flash("Invalid values: the amount cannot be negative.", "error")
    return render_template("payments/form.html", p=None, subs=_own_subscriptions(), methods=_own_methods(),
                           currencies=CURRENCIES, statuses=PAY_STATUSES, today=date.today(),
                           preselect=request.args.get("subscription_id", type=int))


@bp.route("/payments/<int:payment_id>/edit", methods=["GET", "POST"])
@user_required
def edit_payment(payment_id):
    row = db.query_one(
        "SELECT ph.* FROM PaymentHistory ph JOIN Subscriptions s ON s.subscription_id = ph.subscription_id"
        " WHERE ph.payment_id = %s AND s.user_id = %s",
        (payment_id, g.user["user_id"]),
    )
    if row is None:
        abort(404)
    if request.method == "POST":
        try:
            amount = parse_decimal(request.form.get("amount"))
            currency = pick(request.form.get("currency"), CURRENCIES)
            due = parse_date(request.form.get("due_at"))
            status = pick(request.form.get("status"), PAY_STATUSES)
            method_id = request.form.get("payment_method_id", type=int)
            if not (amount is not None and currency and due and status):
                raise ValueError("Amount, currency, due date and status are required.")
            if method_id and db.query_one(
                    "SELECT 1 AS ok FROM PaymentMethods WHERE payment_method_id = %s AND user_id = %s",
                    (method_id, g.user["user_id"])) is None:
                raise ValueError("That payment method is not yours.")
            db.execute(
                "UPDATE PaymentHistory ph SET payment_method_id = %s::int, amount = %s, currency = %s,"
                " due_at = %s, paid_at = %s::timestamptz, status = %s, note = %s"
                " FROM Subscriptions s WHERE ph.payment_id = %s AND s.subscription_id = ph.subscription_id"
                " AND s.user_id = %s",
                (method_id, amount, currency, due, _paid_at(status, request.form.get("paid_at")), status,
                 clean(request.form.get("note")), payment_id, g.user["user_id"]),
            )
            flash("Payment updated.", "success")
            return redirect("/payments")
        except ValueError as e:
            flash(str(e), "error")
        except psycopg.errors.CheckViolation:
            flash("Invalid values: the amount cannot be negative.", "error")
    return render_template("payments/form.html", p=row, subs=_own_subscriptions(), methods=_own_methods(),
                           currencies=CURRENCIES, statuses=PAY_STATUSES, today=date.today(), preselect=None)


@bp.route("/payments/<int:payment_id>/delete", methods=["POST"])
@user_required
def delete_payment(payment_id):
    n = db.execute(
        "DELETE FROM PaymentHistory ph USING Subscriptions s"
        " WHERE ph.payment_id = %s AND s.subscription_id = ph.subscription_id AND s.user_id = %s",
        (payment_id, g.user["user_id"]),
    )
    if n == 0:
        abort(404)
    flash("Payment record deleted.", "success")
    return redirect("/payments")


@bp.route("/payments/stats")
@user_required
def stats():
    """CQ-04: paid total and failure rate per due month and currency."""
    months = min(max(request.args.get("months", 12, type=int), 1), 60)
    rows = db.query_all(db.load_query("cq04_payment_stats"), {"user_id": g.user["user_id"], "months": months})
    return render_template("payments/stats.html", rows=rows, months=months)
