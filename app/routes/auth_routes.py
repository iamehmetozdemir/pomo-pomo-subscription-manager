"""Register, log in and log out (FR-01) - owner: Sait."""
import psycopg
from flask import Blueprint, flash, g, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from app import db
from app.utils import clean

bp = Blueprint("auth", __name__)


@bp.before_app_request
def load_user():
    """Put the logged-in account (or None) into g.user for every request."""
    g.user = None
    user_id = session.get("user_id")
    if user_id is not None:
        g.user = db.query_one(
            "SELECT u.user_id, u.email, u.role, up.display_name"
            " FROM Users u LEFT JOIN UserProfiles up ON up.user_id = u.user_id"
            " WHERE u.user_id = %s AND u.is_active",
            (user_id,),
        )
        if g.user is None:  # deleted or deactivated meanwhile
            session.clear()


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = (clean(request.form.get("email")) or "").lower()
        name = clean(request.form.get("display_name"))
        password = request.form.get("password", "")
        if not email or not name or len(password) < 8:
            flash("E-mail, display name and a password of at least 8 characters are required.", "error")
            return render_template("auth/register.html"), 400
        try:
            with db.transaction() as cur:  # user + profile are created together or not at all
                cur.execute(
                    "INSERT INTO Users (email, password_hash) VALUES (%s, %s) RETURNING user_id",
                    (email, generate_password_hash(password)),
                )
                user_id = cur.fetchone()["user_id"]
                cur.execute(
                    "INSERT INTO UserProfiles (user_id, display_name) VALUES (%s, %s)", (user_id, name)
                )
        except psycopg.errors.UniqueViolation:
            flash("This e-mail address is already registered.", "error")
            return render_template("auth/register.html"), 409
        except psycopg.errors.CheckViolation:
            flash("Please enter a valid e-mail address.", "error")
            return render_template("auth/register.html"), 400
        flash("Account created. You can log in now.", "success")
        return redirect("/login")
    return render_template("auth/register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (clean(request.form.get("email")) or "").lower()
        password = request.form.get("password", "")
        user = db.query_one(
            "SELECT user_id, password_hash, role, is_active FROM Users WHERE email = %s", (email,)
        )
        if user and user["is_active"] and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["user_id"]
            nxt = request.args.get("next", "")
            if nxt.startswith("/") and not nxt.startswith("//"):
                return redirect(nxt)
            return redirect("/admin/users" if user["role"] == "admin" else "/dashboard")
        flash("Wrong e-mail or password, or the account is deactivated.", "error")
        return render_template("auth/login.html"), 401
    return render_template("auth/login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect("/")
