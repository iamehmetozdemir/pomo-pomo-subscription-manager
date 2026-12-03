"""Change history (FR-07), reminders (FR-08) and CQ-06 price alerts - owner: Eren.

Reminders have no user_id column: the owner is Subscriptions.user_id, so every statement
joins through Subscriptions and filters by the session user.
SubscriptionChanges rows are never updated; only erroneous entries may be deleted.
"""
from datetime import date, datetime, timedelta, timezone

import psycopg
from flask import Blueprint, abort, flash, g, redirect, render_template, request

from app import db
from app.auth import user_required
from app.utils import clean, parse_datetime, pick

bp = Blueprint("history_reminders", __name__)

CHANNELS = ("in_app", "email", "sms")
REMINDER_STATUSES = ("pending", "completed")


def _own_subscription(subscription_id):
    row = db.query_one(
        "SELECT s.subscription_id, COALESCE(s.custom_name, pr.name || ' ' || p.plan_name) AS name"
        " FROM Subscriptions s JOIN Plans p ON p.plan_id = s.plan_id"
        " JOIN Providers pr ON pr.provider_id = p.provider_id"
        " WHERE s.subscription_id = %s AND s.user_id = %s",
        (subscription_id, g.user["user_id"]),
    )
    if row is None:
        abort(404)
    return row


# ---------------------------------------------------------------- change history
@bp.route("/subscriptions/<int:subscription_id>/changes")
@user_required
def changes(subscription_id):
    sub = _own_subscription(subscription_id)
    rows = db.query_all(
        "SELECT change_id, changed_at, change_type, old_value, new_value, note"
        " FROM SubscriptionChanges WHERE subscription_id = %s ORDER BY changed_at DESC, change_id DESC",
        (subscription_id,),
    )
    return render_template("history/changes.html", sub=sub, rows=rows)


@bp.route("/changes/<int:change_id>/delete", methods=["POST"])
@user_required
def delete_change(change_id):
    """Only erroneous entries may be deleted (there is no UPDATE for this table)."""
    row = db.query_one(
        "DELETE FROM SubscriptionChanges sc USING Subscriptions s"
        " WHERE sc.change_id = %s AND s.subscription_id = sc.subscription_id AND s.user_id = %s"
        " RETURNING sc.subscription_id",
        (change_id, g.user["user_id"]),
    )
    if row is None:
        abort(404)
    flash("Erroneous history entry deleted.", "success")
    return redirect(f"/subscriptions/{row['subscription_id']}/changes")


# ---------------------------------------------------------------- reminders
@bp.route("/reminders")
@user_required
def reminders():
    status = pick(request.args.get("status"), REMINDER_STATUSES)
    conditions, params = ["s.user_id = %s"], [g.user["user_id"]]
    if status:
        conditions.append("r.status = %s")
        params.append(status)
    rows = db.query_all(
        "SELECT r.reminder_id, r.remind_at, r.channel, r.status, r.completed_at, s.next_renewal_date,"
        " COALESCE(s.custom_name, pr.name || ' ' || p.plan_name) AS subscription"
        " FROM Reminders r JOIN Subscriptions s ON s.subscription_id = r.subscription_id"
        " JOIN Plans p ON p.plan_id = s.plan_id JOIN Providers pr ON pr.provider_id = p.provider_id"
        " WHERE " + " AND ".join(conditions) + " ORDER BY r.status DESC, r.remind_at LIMIT 200",
        params,
    )
    return render_template("reminders/index.html", rows=rows, status=status, statuses=REMINDER_STATUSES)


def _form_context(r, preselect):
    subs = db.query_all(
        "SELECT s.subscription_id, COALESCE(s.custom_name, pr.name || ' ' || p.plan_name) AS name,"
        " s.next_renewal_date FROM Subscriptions s JOIN Plans p ON p.plan_id = s.plan_id"
        " JOIN Providers pr ON pr.provider_id = p.provider_id"
        " WHERE s.user_id = %s AND s.status <> 'cancelled' ORDER BY name",
        (g.user["user_id"],),
    )
    default_time = (datetime.now() + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
    return dict(r=r, subs=subs, channels=CHANNELS, preselect=preselect, default_time=default_time)


@bp.route("/reminders/new", methods=["GET", "POST"])
@user_required
def new_reminder():
    if request.method == "POST":
        try:
            sub_id = request.form.get("subscription_id", type=int)
            remind_at = parse_datetime(request.form.get("remind_at"))
            channel = pick(request.form.get("channel"), CHANNELS)
            if not (sub_id and remind_at and channel):
                raise ValueError("Subscription, time and channel are required.")
            row = db.execute(
                "INSERT INTO Reminders (subscription_id, remind_at, channel)"
                " SELECT s.subscription_id, %s::timestamptz, %s FROM Subscriptions s"
                " WHERE s.subscription_id = %s AND s.user_id = %s RETURNING reminder_id",
                (remind_at, channel, sub_id, g.user["user_id"]),
            )
            if row is None:
                raise ValueError("That subscription is not yours.")
            flash("Reminder created.", "success")
            return redirect("/reminders")
        except ValueError as e:
            flash(str(e), "error")
    return render_template("reminders/form.html",
                           **_form_context(None, request.args.get("subscription_id", type=int)))


@bp.route("/reminders/<int:reminder_id>/edit", methods=["GET", "POST"])
@user_required
def edit_reminder(reminder_id):
    row = db.query_one(
        "SELECT r.* FROM Reminders r JOIN Subscriptions s ON s.subscription_id = r.subscription_id"
        " WHERE r.reminder_id = %s AND s.user_id = %s",
        (reminder_id, g.user["user_id"]),
    )
    if row is None:
        abort(404)
    if request.method == "POST":
        try:
            remind_at = parse_datetime(request.form.get("remind_at"))
            channel = pick(request.form.get("channel"), CHANNELS)
            if not (remind_at and channel):
                raise ValueError("Time and channel are required.")
            # rescheduling puts the reminder back to pending (status and completed_at stay consistent)
            db.execute(
                "UPDATE Reminders r SET remind_at = %s, channel = %s, status = 'pending', completed_at = NULL"
                " FROM Subscriptions s WHERE r.reminder_id = %s AND s.subscription_id = r.subscription_id"
                " AND s.user_id = %s",
                (remind_at, channel, reminder_id, g.user["user_id"]),
            )
            flash("Reminder rescheduled.", "success")
            return redirect("/reminders")
        except ValueError as e:
            flash(str(e), "error")
    return render_template("reminders/form.html", **_form_context(row, None))


@bp.route("/reminders/<int:reminder_id>/complete", methods=["POST"])
@user_required
def complete_reminder(reminder_id):
    n = db.execute(
        "UPDATE Reminders r SET status = 'completed', completed_at = now() FROM Subscriptions s"
        " WHERE r.reminder_id = %s AND s.subscription_id = r.subscription_id AND s.user_id = %s",
        (reminder_id, g.user["user_id"]),
    )
    if n == 0:
        abort(404)
    flash("Reminder marked as completed.", "success")
    return redirect("/reminders")


@bp.route("/reminders/<int:reminder_id>/delete", methods=["POST"])
@user_required
def delete_reminder(reminder_id):
    n = db.execute(
        "DELETE FROM Reminders r USING Subscriptions s"
        " WHERE r.reminder_id = %s AND s.subscription_id = r.subscription_id AND s.user_id = %s",
        (reminder_id, g.user["user_id"]),
    )
    if n == 0:
        abort(404)
    flash("Reminder deleted.", "success")
    return redirect("/reminders")


@bp.route("/alerts")
@user_required
def alerts():
    """CQ-06: price increases of subscriptions that also have a reminder in the next 7 days."""
    rows = db.query_all(db.load_query("cq06_price_increase_alerts"), {"user_id": g.user["user_id"]})
    return render_template("history/alerts.html", rows=rows)
