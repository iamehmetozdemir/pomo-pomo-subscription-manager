"""Home page and health check (project foundation)."""
from flask import Blueprint, jsonify, redirect, render_template, session

from app import db

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    if session.get("user_id"):
        return redirect("/dashboard")
    return render_template("index.html")


@bp.route("/health")
def health():
    """Runs SELECT 1 through Flask: proves the app can reach PostgreSQL."""
    return jsonify(status="ok", database=db.ping() == 1)
