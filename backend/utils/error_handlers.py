"""
error_handlers.py
------------------
Central place for turning exceptions into clean JSON error responses, and
for registering Flask-wide error handlers (404, 500, etc).
"""

from flask import jsonify


def json_error(message, status_code=400):
    """Helper to build a consistent JSON error response shape."""
    response = jsonify({"success": False, "error": message})
    response.status_code = status_code
    return response


def register_error_handlers(app):
    """Attach app-wide handlers so unexpected errors never leak a raw stack trace to the client."""

    @app.errorhandler(404)
    def handle_404(error):
        return json_error("The requested resource was not found.", 404)

    @app.errorhandler(405)
    def handle_405(error):
        return json_error("That HTTP method isn't allowed on this endpoint.", 405)

    @app.errorhandler(500)
    def handle_500(error):
        return json_error("Something went wrong on our end. Please try again.", 500)
