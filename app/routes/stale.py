"""CQ-07: active subscriptions that were not reviewed or paid recently - owner: Ahmet."""
from flask import Blueprint, g, render_template, request

from app import db
from app.auth import user_required

bp = Blueprint("stale", __name__)


@bp.route("/review/stale")
@user_required
def stale_subscriptions():
    review_days = min(max(request.args.get("review_days", 90, type=int), 1), 1000)
    paid_days = min(max(request.args.get("paid_days", 60, type=int), 1), 1000)
    rows = db.query_all(
        db.load_query("cq07_stale_subscriptions"),
        {"user_id": g.user["user_id"], "review_days": review_days, "paid_days": paid_days},
    )
    return render_template("stale/index.html", rows=rows, review_days=review_days, paid_days=paid_days)
