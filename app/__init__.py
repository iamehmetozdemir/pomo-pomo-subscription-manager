"""Application factory for the Pomo Pomo subscription manager.

Blueprints are discovered automatically: every module in app/routes/ that
defines a variable called `bp` is registered. A team member therefore adds
routes by adding a file, never by editing this shared module.
"""
import importlib
import os
import pkgutil
import secrets

import psycopg
from dotenv import load_dotenv
from flask import Flask, abort, flash, render_template, request, session

from app import db


def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        DATABASE_URL=os.environ.get(
            "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/pomopomo"
        ),
    )
    if test_config:
        app.config.update(test_config)

    app.teardown_appcontext(db.close_conn)
    _register_blueprints(app)
    _register_helpers(app)
    _register_error_handlers(app)
    return app


def _register_blueprints(app):
    from app import routes

    for info in pkgutil.iter_modules(routes.__path__):
        module = importlib.import_module(f"app.routes.{info.name}")
        blueprint = getattr(module, "bp", None)
        if blueprint is not None:
            app.register_blueprint(blueprint)


def _register_helpers(app):
    @app.before_request
    def csrf_protect():
        # Every state-changing form carries the token rendered by csrf_token().
        if request.method == "POST" and not app.config.get("TESTING"):
            expected = session.get("csrf")
            sent = request.form.get("csrf_token", "")
            if not expected or not secrets.compare_digest(expected, sent):
                abort(400)

    @app.context_processor
    def inject_csrf():
        def csrf_token():
            if "csrf" not in session:
                session["csrf"] = secrets.token_hex(16)
            return session["csrf"]

        return {"csrf_token": csrf_token}

    @app.template_filter("money")
    def money(value):
        return "-" if value is None else f"{value:,.2f}"

    @app.template_filter("dt")
    def fmt_datetime(value):
        return "-" if value is None else value.strftime("%Y-%m-%d %H:%M")

    @app.template_filter("d")
    def fmt_date(value):
        return "-" if value is None else value.strftime("%Y-%m-%d")


def _register_error_handlers(app):
    def page(code, title, message):
        return render_template("errors/error.html", code=code, title=title, message=message), code

    @app.errorhandler(400)
    def bad_request(_e):
        return page(400, "Bad request", "The form could not be verified. Reload the page and try again.")

    @app.errorhandler(403)
    def forbidden(_e):
        return page(403, "Forbidden", "You do not have permission to open this page.")

    @app.errorhandler(404)
    def not_found(_e):
        return page(404, "Not found", "The page or record does not exist (or is not yours).")

    @app.errorhandler(psycopg.Error)
    def database_error(e):
        app.logger.exception("Database error: %s", e)
        return page(500, "Database error", "The database could not complete the request.")
