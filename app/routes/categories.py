"""Category maintenance (admin, FR-03 catalog side) - owner: Mehmet."""
import psycopg
from flask import Blueprint, abort, flash, redirect, render_template, request

from app import db
from app.auth import admin_required
from app.utils import clean

bp = Blueprint("categories", __name__, url_prefix="/admin/categories")


@bp.route("", methods=["GET", "POST"])
@admin_required
def index():
    if request.method == "POST":
        name = clean(request.form.get("name"))
        if not name:
            flash("Category name is required.", "error")
        else:
            try:
                db.execute("INSERT INTO Categories (name, description) VALUES (%s, %s)",
                           (name, clean(request.form.get("description"))))
                flash("Category added.", "success")
            except psycopg.errors.UniqueViolation:
                flash("A category with this name already exists.", "error")
        return redirect("/admin/categories")
    rows = db.query_all(
        "SELECT c.category_id, c.name, c.description, COUNT(s.subscription_id) AS in_use"
        " FROM Categories c LEFT JOIN Subscriptions s ON s.category_id = c.category_id"
        " GROUP BY c.category_id, c.name, c.description ORDER BY c.name"
    )
    return render_template("categories/index.html", categories=rows)


@bp.route("/<int:category_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(category_id):
    row = db.query_one("SELECT * FROM Categories WHERE category_id = %s", (category_id,))
    if row is None:
        abort(404)
    if request.method == "POST":
        name = clean(request.form.get("name"))
        if not name:
            flash("Category name is required.", "error")
        else:
            try:
                db.execute("UPDATE Categories SET name = %s, description = %s WHERE category_id = %s",
                           (name, clean(request.form.get("description")), category_id))
                flash("Category updated.", "success")
                return redirect("/admin/categories")
            except psycopg.errors.UniqueViolation:
                flash("A category with this name already exists.", "error")
    return render_template("categories/form.html", c=row)


@bp.route("/<int:category_id>/delete", methods=["POST"])
@admin_required
def delete(category_id):
    """A category in use is deleted only after its subscriptions are moved to another category."""
    move_to = request.form.get("move_to", type=int)
    try:
        with db.transaction() as cur:
            if move_to and move_to != category_id:
                cur.execute("UPDATE Subscriptions SET category_id = %s WHERE category_id = %s",
                            (move_to, category_id))
            cur.execute("DELETE FROM Categories WHERE category_id = %s", (category_id,))
            if cur.rowcount == 0:
                abort(404)
        flash("Category deleted.", "success")
    except psycopg.errors.ForeignKeyViolation:
        flash("The category is still used by subscriptions. Choose another category to move them to.", "error")
    return redirect("/admin/categories")
