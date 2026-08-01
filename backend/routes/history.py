"""
history.py
----------
Blueprint for the optional "recent projects / prompt history" feature.
Backed by SQLite. If the database is unavailable for any reason, these
endpoints simply return an empty list instead of failing the whole app.
"""

from flask import Blueprint, jsonify

from backend.models.db import get_recent_history, get_history_entry, delete_history_entry
from backend.utils.error_handlers import json_error

history_bp = Blueprint("history", __name__, url_prefix="/api/history")


@history_bp.route("", methods=["GET"])
def list_history():
    """Return the most recent generations (metadata only, not full results)."""
    entries = get_recent_history(limit=15)
    return jsonify({"success": True, "history": entries})


@history_bp.route("/<int:entry_id>", methods=["GET"])
def get_one(entry_id):
    """Return one full history entry, including its generated result, by id."""
    entry = get_history_entry(entry_id)
    if entry is None:
        return json_error("History entry not found.", 404)
    return jsonify({"success": True, "entry": entry})


@history_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_one(entry_id):
    """Delete one history entry by id."""
    deleted = delete_history_entry(entry_id)
    if not deleted:
        return json_error("History entry not found.", 404)
    return jsonify({"success": True})
