"""
app.py
------
Application entry point. Creates the Flask app, registers blueprints,
initializes the (optional) SQLite database, and serves the frontend.

Run locally with:   python app.py
Run in production:  gunicorn app:app
"""

import os
from flask import Flask, render_template
from flask_cors import CORS

from config import config
from backend.routes.generate import generate_bp
from backend.routes.history import history_bp
from backend.utils.error_handlers import register_error_handlers
from backend.models.db import init_db


def create_app():
    """Application factory: builds and configures the Flask app instance."""
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config["SECRET_KEY"] = config.SECRET_KEY

    # Allow the frontend to call the API even if served from a different origin
    # (harmless here since we serve both from the same Flask app, but keeps
    # things flexible for local frontend development).
    CORS(app)

    # Blueprints keep each feature area's routes in its own file.
    app.register_blueprint(generate_bp)
    app.register_blueprint(history_bp)

    register_error_handlers(app)

    # Make sure the SQLite history table exists before the first request.
    with app.app_context():
        init_db()

    @app.route("/")
    def index():
        """Serve the single-page frontend."""
        return render_template("index.html")

    @app.route("/health")
    def health():
        """Simple health check endpoint, useful for Render's health checks."""
        return {"status": "ok"}

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=config.DEBUG)
