"""
generate.py
-----------
Blueprint responsible for the core feature of the app: turning a natural
language project brief into a full backend API blueprint via OpenAI.
"""

from flask import Blueprint, request, jsonify

from backend.services.ai_service import generate_api_blueprint, AIServiceError
from backend.models.db import save_history_entry
from backend.utils.error_handlers import json_error
from config import config

generate_bp = Blueprint("generate", __name__, url_prefix="/api")

VALID_LANGUAGES = {"Python", "Java", "Node"}
VALID_FRAMEWORKS = {"Flask", "FastAPI", "Express"}
VALID_DATABASES = {"SQLite", "PostgreSQL", "MySQL"}
VALID_AUTH = {"None", "JWT"}


def _validate_payload(data):
    """Validate the incoming form data. Returns an error string, or None if valid."""
    if not data:
        return "No data was submitted."

    project_name = (data.get("project_name") or "").strip()
    description = (data.get("description") or "").strip()
    language = (data.get("language") or "").strip()
    framework = (data.get("framework") or "").strip()
    database_type = (data.get("database") or "").strip()
    auth_type = (data.get("auth") or "").strip()

    if not project_name:
        return "Project name is required."
    if len(project_name) > 100:
        return "Project name must be under 100 characters."
    if not description:
        return "Project description is required."
    if len(description) > config.MAX_DESCRIPTION_LENGTH:
        return f"Project description must be under {config.MAX_DESCRIPTION_LENGTH} characters."
    if language not in VALID_LANGUAGES:
        return f"Language must be one of: {', '.join(VALID_LANGUAGES)}."
    if framework not in VALID_FRAMEWORKS:
        return f"Framework must be one of: {', '.join(VALID_FRAMEWORKS)}."
    if database_type not in VALID_DATABASES:
        return f"Database must be one of: {', '.join(VALID_DATABASES)}."
    if auth_type not in VALID_AUTH:
        return f"Authentication must be one of: {', '.join(VALID_AUTH)}."

    return None


@generate_bp.route("/generate", methods=["POST"])
def generate():
    """
    Main endpoint: receives project details, asks the AI to design the backend,
    optionally stores the result in history, and returns it to the frontend.
    """
    data = request.get_json(silent=True)

    validation_error = _validate_payload(data)
    if validation_error:
        return json_error(validation_error, 400)

    project_name = data["project_name"].strip()
    description = data["description"].strip()
    language = data["language"].strip()
    framework = data["framework"].strip()
    database_type = data["database"].strip()
    auth_type = data["auth"].strip()

    try:
        result = generate_api_blueprint(
            project_name, description, language, framework, database_type, auth_type
        )
    except AIServiceError as error:
        return json_error(str(error), 502)
    except Exception as error:  # noqa: BLE001 - final safety net, never leak a raw 500
        return json_error(f"Unexpected server error: {error}", 500)

    # History is a "nice to have" -- never let a storage failure break the response.
    history_id = save_history_entry(
        project_name, description, language, framework, database_type, auth_type, result
    )

    return jsonify({
        "success": True,
        "history_id": history_id,
        "project_name": project_name,
        "result": result,
    })
