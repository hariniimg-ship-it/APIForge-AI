"""
prompt_builder.py
------------------
Builds the carefully-designed prompt we send to OpenAI. Separating prompt
construction from the API call itself (see ai_service.py) makes both pieces
easier to test and tweak independently.

The prompt asks the model to return STRICT JSON with one key per section of
the UI. This makes the frontend simple: each tab just reads one key.
"""

# The exact keys we require in the AI's JSON response.
# Keeping this list in one place means the frontend and backend always agree
# on the section names.
REQUIRED_SECTIONS = [
    "folder_structure",
    "database_schema",
    "sql_statements",
    "models",
    "endpoints",
    "example_request",
    "example_response",
    "server_code",
    "api_documentation",
    "readme",
    "test_cases",
    "security_recommendations",
    "future_improvements",
]


def build_system_prompt():
    """
    The system prompt sets the AI's role and output format rules.
    It never changes between requests, so it lives separately from the
    per-request user prompt below.
    """
    return (
        "You are APIForge AI, an expert backend software architect with deep experience "
        "designing production-grade REST APIs. You generate complete, correct, secure, "
        "and well-organized backend project blueprints from a short description.\n\n"
        "RULES:\n"
        "1. Respond with ONLY a single valid JSON object. No markdown fences, no prose before "
        "or after it, no trailing commas.\n"
        "2. The JSON object must contain EXACTLY these top-level string keys: "
        f"{', '.join(REQUIRED_SECTIONS)}.\n"
        "3. Every value must be a single string (use \\n for newlines). Where the section is "
        "code, write syntax-correct, runnable, idiomatic code for the requested language and "
        "framework, including brief inline comments.\n"
        "4. Be specific to the project the user describes -- do not return generic placeholders "
        "like 'add your fields here'. Invent reasonable fields/entities based on the description.\n"
        "5. Follow security best practices (input validation, parameterized queries, hashed "
        "passwords, environment-based secrets) and mention them explicitly in "
        "security_recommendations.\n"
        "6. Keep every section focused and directly usable by a developer -- no filler."
    )


def build_user_prompt(project_name, description, language, framework, database_type, auth_type):
    """
    Builds the per-request prompt using the developer's form inputs.
    Each section the AI must produce is explicitly described so the model
    knows exactly what quality bar and format each key should meet.
    """
    auth_line = (
        "No authentication is required for this API."
        if auth_type.lower() == "none"
        else "Secure the API using JWT (JSON Web Token) based authentication, including "
        "login/register endpoints, token issuance, and protected-route middleware/decorators."
    )

    return f"""
Design a complete backend API based on this project brief:

- Project name: {project_name}
- Description: {description}
- Programming language: {language}
- Framework: {framework}
- Database: {database_type}
- Authentication: {auth_type}
{auth_line}

Produce a JSON object with exactly these keys, each containing a complete, high-quality string:

1. "folder_structure" -- a clean, production-style project folder/file tree as plain text
   (use indentation and tree characters like the `tree` command).

2. "database_schema" -- a clear description of the database schema: entities, fields, types,
   relationships (one-to-many, many-to-many, etc), and constraints.

3. "sql_statements" -- valid SQL CREATE TABLE statements (with primary keys, foreign keys,
   and constraints) implementing the schema above for {database_type}.

4. "models" -- the data model / ORM class definitions (e.g. SQLAlchemy models, Mongoose
   schemas, or plain classes) appropriate for {language} + {framework}.

5. "endpoints" -- a full list of CRUD API endpoints as a clean table-like text listing method,
   path, and short description for every resource.

6. "example_request" -- one realistic, complete example HTTP request (method, path, headers,
   JSON body) for one of the endpoints above.

7. "example_response" -- the matching example JSON response (including a realistic HTTP status
   code) for the example request above.

8. "server_code" -- the actual runnable {framework} application code implementing the CRUD
   endpoints, organized and commented, using {database_type} and applying the authentication
   rule described above.

9. "api_documentation" -- readable API reference documentation (Markdown) describing every
   endpoint: method, path, parameters, request body, response, and possible errors.

10. "readme" -- a complete README.md (Markdown) for the project: overview, tech stack, setup
    instructions, how to run it, and how to test it.

11. "test_cases" -- example automated test cases (using an idiomatic test framework for
    {language}) covering the main CRUD endpoints, including at least one failure case.

12. "security_recommendations" -- a concrete, prioritized list of security recommendations
    specific to this project (auth, validation, rate limiting, secrets, etc).

13. "future_improvements" -- a prioritized list of realistic next features or scaling
    improvements for this project.

Return ONLY the JSON object.
""".strip()
