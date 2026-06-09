"""
API Key authentication middleware.
"""

from functools import wraps
from flask import request, current_app, jsonify


def require_api_key(f):
    """
    Decorator that requires a valid API key in the request header.

    Usage:
        @require_api_key
        def my_route(): ...

    The client must send:
        X-API-Key: your-api-key
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get("X-API-Key")

        if not api_key:
            return jsonify({
                "success": False,
                "error": "Missing API key",
                "hint": "Include your API key in the X-API-Key header"
            }), 401

        valid_keys = current_app.config.get("API_KEYS", [])
        if api_key not in valid_keys:
            return jsonify({
                "success": False,
                "error": "Invalid API key"
            }), 403

        return f(*args, **kwargs)
    return decorated
