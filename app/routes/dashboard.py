"""Dashboard (FR-09): active count, CQ-01 spend by category, CQ-02 upcoming renewals - owner: Mehmet."""
from flask import Blueprint, g, render_template, request

from app import db
from app.auth import user_required

bp = Blueprint("dashboard", __name__)


@bp.route("/dashboard")
@user_required
def index():
    uid = g.user["user_id"]
    days = min(max(request.args.get("days", 30, type=int), 1), 365)
    active = db.query_one(
        "SELECT COUNT(*) AS n FROM Subscriptions WHERE user_id = %s AND status = 'active'", (uid,)
    )["n"]
    by_category = db.query_all(db.load_query("cq01_monthly_spend_by_category"), {"user_id": uid})
    renewals = db.query_all(db.load_query("cq02_upcoming_renewals"), {"user_id": uid, "days": days})
    totals = {}
    for r in by_category:
        totals[r["currency"]] = totals.get(r["currency"], 0) + r["monthly_total"]
    return render_template("dashboard/index.html", active=active, by_category=by_category,
                           renewals=renewals, totals=totals, days=days)
