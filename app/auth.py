"""Authentication helpers: access decorators (owner: Sait).

The user is loaded in app/routes/auth_routes.py (before_app_request) into g.user.
  login_required  - any logged-in, active account
  user_required   - regular users only (private data; the admin only sees aggregates)
  admin_required  - admin only
"""
from functools import wraps

from flask import abort, flash, g, redirect, request


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            flash("Please log in first.", "error")
            return redirect(f"/login?next={request.path}")
        return view(*args, **kwargs)

    return wrapped


def user_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "user":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped
