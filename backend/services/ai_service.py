"""
ai_service.py
--------------
Handles all communication with the Google Gemini API using plain HTTP
requests (no heavy SDK). This avoids dependency issues like needing a Rust
compiler for cryptography, which some google-generativeai installs require.
"""

import json
import re
import requests

from config import config
from backend.services.prompt_builder import build_system_prompt, build_user_prompt, REQUIRED_SECTIONS


class AIServiceError(Exception):
    """Raised whenever generation fails for a reason the user should be told about."""
    pass


GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _extract_json(raw_text):
    """
    The model is instructed to return pure JSON, but we defensively strip
    markdown code fences in case it wraps the JSON anyway.
    """
    text = raw_text.strip()

    fence_match = re.match(r"^```(?:json)?\s*(.*)```$", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()

    return json.loads(text)


def generate_api_blueprint(project_name, description, language, framework, database_type, auth_type):
    """
    Calls Gemini with a carefully designed prompt and returns a dict containing
    every required section. Raises AIServiceError with a friendly message on failure.
    """
    if not config.GEMINI_API_KEY:
        raise AIServiceError(
            "The server is missing a Gemini API key. Set the GEMINI_API_KEY environment "
            "variable and restart the app."
        )

    system_prompt = build_system_prompt()
    user_prompt = build_user_prompt(
        project_name, description, language, framework, database_type, auth_type
    )

    url = GEMINI_ENDPOINT.format(model=config.GEMINI_MODEL)

    payload = {
        "system_instruction": {
            "parts": [{"text": system_prompt}]
        },
        "contents": [
            {
                "role": "user",
                "parts": [{"text": user_prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.4,
            "responseMimeType": "application/json",
        },
    }

    try:
        response = requests.post(
            url,
            params={"key": config.GEMINI_API_KEY},
            json=payload,
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
    except requests.exceptions.RequestException as error:
        raise AIServiceError(f"Could not reach Gemini: {error}") from error

    if response.status_code != 200:
        raise AIServiceError(f"Gemini returned an error ({response.status_code}): {response.text}")

    data = response.json()

    try:
        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as error:
        raise AIServiceError(f"Unexpected response shape from Gemini: {data}") from error

    try:
        result = _extract_json(raw_text)
    except json.JSONDecodeError as error:
        raise AIServiceError(
            f"The AI returned a response that wasn't valid JSON: {error}"
        ) from error

    missing = [key for key in REQUIRED_SECTIONS if key not in result]
    if missing:
        raise AIServiceError(
            f"The AI response was missing required sections: {', '.join(missing)}"
        )

    for key in REQUIRED_SECTIONS:
        if not isinstance(result[key], str):
            result[key] = json.dumps(result[key], indent=2)

    return result