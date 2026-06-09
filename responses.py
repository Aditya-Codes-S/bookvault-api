"""
Standardized API response helpers.
All responses follow the same envelope format:
{
    "success": true/false,
    "data": ...,        # on success
    "error": "...",     # on failure
    "meta": {...}       # pagination info, etc.
}
"""

from flask import jsonify


def success_response(data, status_code=200, meta=None):
    """Return a successful JSON response."""
    body = {"success": True, "data": data}
    if meta:
        body["meta"] = meta
    return jsonify(body), status_code


def error_response(message, status_code=400, errors=None):
    """Return an error JSON response."""
    body = {"success": False, "error": message}
    if errors:
        body["errors"] = errors
    return jsonify(body), status_code


def paginate_query(query, page, per_page, max_per_page=100):
    """
    Paginate a SQLAlchemy query.
    Returns (items, meta_dict).
    """
    per_page = min(per_page, max_per_page)
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    meta = {
        "page":        pagination.page,
        "per_page":    pagination.per_page,
        "total":       pagination.total,
        "total_pages": pagination.pages,
        "has_next":    pagination.has_next,
        "has_prev":    pagination.has_prev,
    }
    return pagination.items, meta
