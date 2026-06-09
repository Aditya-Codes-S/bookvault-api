"""
Input validation for API requests.
"""

from typing import Tuple, Optional


class ValidationError(Exception):
    """Raised when request data fails validation."""
    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(message)


def validate_book_create(data: dict) -> Tuple[dict, list]:
    """
    Validate data for creating a new book.
    Returns (cleaned_data, errors).
    """
    errors = []
    cleaned = {}

    # ── Required fields ──────────────────────────────────────
    title = data.get("title", "").strip()
    if not title:
        errors.append({"field": "title", "message": "Title is required"})
    elif len(title) > 255:
        errors.append({"field": "title", "message": "Title must be under 255 characters"})
    else:
        cleaned["title"] = title

    author = data.get("author", "").strip()
    if not author:
        errors.append({"field": "author", "message": "Author is required"})
    elif len(author) > 255:
        errors.append({"field": "author", "message": "Author must be under 255 characters"})
    else:
        cleaned["author"] = author

    # ── Optional fields ──────────────────────────────────────
    if "isbn" in data and data["isbn"] is not None:
        isbn = str(data["isbn"]).strip()
        if isbn and len(isbn) > 20:
            errors.append({"field": "isbn", "message": "ISBN must be under 20 characters"})
        else:
            cleaned["isbn"] = isbn or None

    if "genre" in data and data["genre"] is not None:
        genre = str(data["genre"]).strip()
        if len(genre) > 100:
            errors.append({"field": "genre", "message": "Genre must be under 100 characters"})
        else:
            cleaned["genre"] = genre or None

    if "year" in data and data["year"] is not None:
        try:
            year = int(data["year"])
            if not (1000 <= year <= 2100):
                errors.append({"field": "year", "message": "Year must be between 1000 and 2100"})
            else:
                cleaned["year"] = year
        except (ValueError, TypeError):
            errors.append({"field": "year", "message": "Year must be a valid integer"})

    if "pages" in data and data["pages"] is not None:
        try:
            pages = int(data["pages"])
            if pages <= 0:
                errors.append({"field": "pages", "message": "Pages must be a positive integer"})
            else:
                cleaned["pages"] = pages
        except (ValueError, TypeError):
            errors.append({"field": "pages", "message": "Pages must be a valid integer"})

    if "rating" in data and data["rating"] is not None:
        try:
            rating = float(data["rating"])
            if not (0.0 <= rating <= 5.0):
                errors.append({"field": "rating", "message": "Rating must be between 0.0 and 5.0"})
            else:
                cleaned["rating"] = round(rating, 1)
        except (ValueError, TypeError):
            errors.append({"field": "rating", "message": "Rating must be a valid number"})

    if "description" in data and data["description"] is not None:
        cleaned["description"] = str(data["description"]).strip() or None

    if "available" in data:
        if not isinstance(data["available"], bool):
            errors.append({"field": "available", "message": "Available must be true or false"})
        else:
            cleaned["available"] = data["available"]

    return cleaned, errors


def validate_book_update(data: dict) -> Tuple[dict, list]:
    """
    Validate data for updating a book (all fields optional).
    Returns (cleaned_data, errors).
    """
    # Inject dummy required fields so create validator doesn't complain
    # about missing title/author — we handle them as optional here
    errors = []
    cleaned = {}

    if "title" in data:
        title = str(data["title"]).strip()
        if not title:
            errors.append({"field": "title", "message": "Title cannot be empty"})
        elif len(title) > 255:
            errors.append({"field": "title", "message": "Title must be under 255 characters"})
        else:
            cleaned["title"] = title

    if "author" in data:
        author = str(data["author"]).strip()
        if not author:
            errors.append({"field": "author", "message": "Author cannot be empty"})
        elif len(author) > 255:
            errors.append({"field": "author", "message": "Author must be under 255 characters"})
        else:
            cleaned["author"] = author

    # Reuse create validator for the rest, passing dummy required fields
    dummy = {**data, "title": data.get("title", "x"), "author": data.get("author", "x")}
    _, optional_errors = validate_book_create(dummy)

    # Filter out title/author errors (already handled above)
    for err in optional_errors:
        if err["field"] not in ("title", "author"):
            errors.append(err)

    # Extract optional cleaned fields from create validator
    full_cleaned, _ = validate_book_create(dummy)
    for key, val in full_cleaned.items():
        if key not in ("title", "author") and key in data:
            cleaned[key] = val

    return cleaned, errors
