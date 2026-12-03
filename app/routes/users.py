"""Profile and account management (FR-02, FR-11) and CQ-05 - owner: Sait."""
import psycopg
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session
from werkzeug.security import check_password_hash

from app import db
from app.auth import admin_required, user_required
from app.utils import CURRENCIES, clean, pick

bp = Blueprint("users", __name__)

TIMEZONES = ["Europe/Istanbul", "Europe/Berlin", "Europe/London", "America/New_York", "UTC"]
PREFERENCES = ("in_app", "email", "sms")


@bp.route("/profile", methods=["GET", "POST"])
@user_required
def profile():
    uid = g.user["user_id"]
    if request.method == "POST":
        name = clean(request.form.get("display_name"))
        currency = pick(request.form.get("preferred_currency"), CURRENCIES)
        zone = pick(request.form.get("timezone"), TIMEZONES)
        pref = pick(request.form.get("reminder_preference"), PREFERENCES)
        if not (name and currency and zone and pref):
            flash("All profile fields are required.", "error")
        else:
            db.execute(
                "UPDATE UserProfiles SET display_name = %s, preferred_currency = %s, timezone = %s,"
                " reminder_preference = %s WHERE user_id = %s",
                (name, currency, zone, pref, uid),
            )
            flash("Profile updated.", "success")
        return redirect("/profile")
    row = db.query_one(
        "SELECT u.email, u.created_at, up.display_name, up.preferred_currency, up.timezone,"
        " up.reminder_preference FROM Users u JOIN UserProfiles up ON up.user_id = u.user_id"
        " WHERE u.user_id = %s",
        (uid,),
    )
    return render_template("users/profile.html", p=row, currencies=CURRENCIES,
                           timezones=TIMEZONES, preferences=PREFERENCES)


@bp.route("/profile/delete", methods=["POST"])
@user_required
def delete_account():
    uid = g.user["user_id"]
    row = db.query_one("SELECT password_hash FROM Users WHERE user_id = %s", (uid,))
    if not check_password_hash(row["password_hash"], request.form.get("password", "")):
        flash("Wrong password: the account was not deleted.", "error")
        return redirect("/profile")
    db.execute("DELETE FROM Users WHERE user_id = %s", (uid,))  # ON DELETE CASCADE removes the rest
    session.clear()
    flash("Your account and all its data were deleted.", "success")
    return redirect("/")


@bp.route("/admin/users")
@admin_required
def admin_users():
    rows = db.query_all(
        "SELECT u.user_id, u.email, u.role, u.is_active, u.created_at, up.display_name,"
        " COUNT(s.subscription_id) AS subscription_count"
        " FROM Users u"
        " LEFT JOIN UserProfiles up ON up.user_id = u.user_id"
        " LEFT JOIN Subscriptions s ON s.user_id = u.user_id"
        " GROUP BY u.user_id, u.email, u.role, u.is_active, u.created_at, up.display_name"
        " ORDER BY u.user_id"
    )
    return render_template("users/admin_users.html", users=rows)


@bp.route("/admin/users/<int:user_id>/active", methods=["POST"])
@admin_required
def toggle_active(user_id):
    if user_id == g.user["user_id"]:
        flash("You cannot deactivate your own account.", "error")
        return redirect("/admin/users")
    n = db.execute("UPDATE Users SET is_active = NOT is_active WHERE user_id = %s", (user_id,))
    if n == 0:
        abort(404)
    flash("Account status changed.", "success")
    return redirect("/admin/users")


@bp.route("/admin/users/<int:user_id>/role", methods=["POST"])
@admin_required
def change_role(user_id):
    role = pick(request.form.get("role"), ("user", "admin"))
    if role is None:
        abort(400)
    if user_id == g.user["user_id"]:
        flash("You cannot change your own role.", "error")
        return redirect("/admin/users")
    n = db.execute("UPDATE Users SET role = %s WHERE user_id = %s", (role, user_id))
    if n == 0:
        abort(404)
    flash("Role changed.", "success")
    return redirect("/admin/users")


@bp.route("/admin/commitments")
@admin_required
def commitments():
    """CQ-05: users above the average active monthly commitment (aggregates only)."""
    currency = pick(request.args.get("currency"), CURRENCIES, "TRY")
    rows = db.query_all(db.load_query("cq05_top_commitments"), {"currency": currency, "limit": 10})
    return render_template("users/commitments.html", rows=rows, currency=currency, currencies=CURRENCIES)
