"""
Flask Application Factory.
"""

from flask import Flask, jsonify, g
from app.config import config
from app.models import init_db
import sqlite3
import os


def create_app(config_name="default"):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    if config_name == "testing":
        # Shared in-memory DB via URI so all requests see the same data
        app.config["DB_PATH"] = "file::memory:?cache=shared"
        app.config["DB_URI"]  = True
    else:
        app.config["DB_PATH"] = os.path.join(
            os.path.dirname(__file__), "..", "bookvault_dev.db"
        )
        app.config["DB_URI"] = False

    @app.before_request
    def open_db():
        if app.config.get("DB_URI"):
            g.db = sqlite3.connect(app.config["DB_PATH"], uri=True)
        else:
            g.db = sqlite3.connect(app.config["DB_PATH"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        init_db(g.db)

    @app.teardown_request
    def close_db(exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    from app.routes import books_bp
    app.register_blueprint(books_bp)

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"success": False, "error": "Endpoint not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"success": False, "error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({"success": False, "error": "Internal server error"}), 500

    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "api": app.config["API_TITLE"], "version": app.config["API_VERSION"]})

    @app.route("/")
    def index():
        return jsonify({
            "name": app.config["API_TITLE"], "version": app.config["API_VERSION"],
            "endpoints": {
                "list_books":  "GET    /api/v1/books",
                "create_book": "POST   /api/v1/books",
                "get_book":    "GET    /api/v1/books/<id>",
                "update_book": "PUT    /api/v1/books/<id>",
                "patch_book":  "PATCH  /api/v1/books/<id>",
                "delete_book": "DELETE /api/v1/books/<id>",
                "search":      "GET    /api/v1/books/search?q=...",
                "stats":       "GET    /api/v1/books/stats",
            }
        })

    return app
