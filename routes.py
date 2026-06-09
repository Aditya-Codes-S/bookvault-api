"""
Books API Blueprint — full CRUD + search + filter + pagination + stats
"""

from datetime import datetime
from flask import Blueprint, request, jsonify, g, current_app

from app.auth import require_api_key
from app.validators import validate_book_create, validate_book_update
from app.responses import success_response, error_response

books_bp = Blueprint("books", __name__, url_prefix="/api/v1/books")


def db():
    return g.db


def row_to_dict(row):
    if row is None:
        return None
    d = dict(row)
    d["available"] = bool(d["available"])
    return d


def now():
    return datetime.utcnow().isoformat()


# ══════════════════════════════════════════════
#  GET /api/v1/books
# ══════════════════════════════════════════════
@books_bp.route("", methods=["GET"])
@require_api_key
def list_books():
    filters, params = [], []

    genre = request.args.get("genre")
    if genre:
        filters.append("LOWER(genre) = LOWER(?)")
        params.append(genre)

    author = request.args.get("author")
    if author:
        filters.append("author LIKE ?")
        params.append(f"%{author}%")

    available = request.args.get("available")
    if available is not None:
        filters.append("available = ?")
        params.append(1 if available.lower() == "true" else 0)

    year = request.args.get("year")
    if year:
        try:
            filters.append("year = ?")
            params.append(int(year))
        except ValueError:
            return error_response("Invalid year parameter", 400)

    min_rating = request.args.get("min_rating")
    if min_rating:
        try:
            filters.append("rating >= ?")
            params.append(float(min_rating))
        except ValueError:
            return error_response("Invalid min_rating", 400)

    max_rating = request.args.get("max_rating")
    if max_rating:
        try:
            filters.append("rating <= ?")
            params.append(float(max_rating))
        except ValueError:
            return error_response("Invalid max_rating", 400)

    sort_fields = {"title", "author", "year", "rating", "pages", "created_at"}
    sort_by = request.args.get("sort_by", "created_at")
    order   = request.args.get("order", "desc").upper()

    if sort_by not in sort_fields:
        return error_response(f"Invalid sort_by. Choose from: {', '.join(sort_fields)}", 400)
    if order not in ("ASC", "DESC"):
        order = "DESC"

    where = ("WHERE " + " AND ".join(filters)) if filters else ""

    # Count total
    count_row = db().execute(f"SELECT COUNT(*) FROM books {where}", params).fetchone()
    total = count_row[0]

    try:
        page     = max(1, int(request.args.get("page", 1)))
        per_page = min(int(request.args.get("per_page", current_app.config["DEFAULT_PAGE_SIZE"])),
                       current_app.config["MAX_PAGE_SIZE"])
    except ValueError:
        return error_response("Invalid pagination parameters", 400)

    offset = (page - 1) * per_page
    total_pages = max(1, (total + per_page - 1) // per_page)

    rows = db().execute(
        f"SELECT * FROM books {where} ORDER BY {sort_by} {order} LIMIT ? OFFSET ?",
        params + [per_page, offset]
    ).fetchall()

    meta = {
        "page": page, "per_page": per_page, "total": total,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1,
    }
    return success_response([row_to_dict(r) for r in rows], meta=meta)


# ══════════════════════════════════════════════
#  POST /api/v1/books
# ══════════════════════════════════════════════
@books_bp.route("", methods=["POST"])
@require_api_key
def create_book():
    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be valid JSON", 400)

    cleaned, errors = validate_book_create(data)
    if errors:
        return error_response("Validation failed", 422, errors=errors)

    if cleaned.get("isbn"):
        existing = db().execute("SELECT id FROM books WHERE isbn = ?", [cleaned["isbn"]]).fetchone()
        if existing:
            return error_response(f"ISBN '{cleaned['isbn']}' already exists (id: {existing['id']})", 409)

    ts = now()
    cur = db().execute(
        """INSERT INTO books (title, author, isbn, genre, year, pages, rating, description, available, created_at, updated_at)
           VALUES (:title, :author, :isbn, :genre, :year, :pages, :rating, :description, :available, :created_at, :updated_at)""",
        {
            "title": cleaned["title"], "author": cleaned["author"],
            "isbn": cleaned.get("isbn"), "genre": cleaned.get("genre"),
            "year": cleaned.get("year"), "pages": cleaned.get("pages"),
            "rating": cleaned.get("rating"), "description": cleaned.get("description"),
            "available": int(cleaned.get("available", True)),
            "created_at": ts, "updated_at": ts,
        }
    )
    db().commit()
    book = db().execute("SELECT * FROM books WHERE id = ?", [cur.lastrowid]).fetchone()
    return success_response(row_to_dict(book), status_code=201)


# ══════════════════════════════════════════════
#  GET /api/v1/books/stats
# ══════════════════════════════════════════════
@books_bp.route("/stats", methods=["GET"])
@require_api_key
def get_stats():
    total     = db().execute("SELECT COUNT(*) FROM books").fetchone()[0]
    available = db().execute("SELECT COUNT(*) FROM books WHERE available = 1").fetchone()[0]
    avg_r     = db().execute("SELECT AVG(rating) FROM books WHERE rating IS NOT NULL").fetchone()[0]
    avg_p     = db().execute("SELECT AVG(pages)  FROM books WHERE pages  IS NOT NULL").fetchone()[0]
    genres    = db().execute(
        "SELECT genre, COUNT(*) as cnt FROM books WHERE genre IS NOT NULL GROUP BY genre ORDER BY cnt DESC"
    ).fetchall()
    top_authors = db().execute(
        "SELECT author, COUNT(*) as cnt FROM books GROUP BY author ORDER BY cnt DESC LIMIT 5"
    ).fetchall()

    return success_response({
        "total_books":       total,
        "available_books":   available,
        "unavailable_books": total - available,
        "average_rating":    round(avg_r, 2) if avg_r else None,
        "average_pages":     round(avg_p)    if avg_p else None,
        "genres":            [{"genre": r["genre"], "count": r["cnt"]} for r in genres],
        "top_authors":       [{"author": r["author"], "count": r["cnt"]} for r in top_authors],
    })


# ══════════════════════════════════════════════
#  GET /api/v1/books/search
# ══════════════════════════════════════════════
@books_bp.route("/search", methods=["GET"])
@require_api_key
def search_books():
    q = request.args.get("q", "").strip()
    if not q:
        return error_response("Search query 'q' is required", 400)
    if len(q) < 2:
        return error_response("Search query must be at least 2 characters", 400)

    like = f"%{q}%"
    where = "WHERE title LIKE ? OR author LIKE ? OR description LIKE ? OR genre LIKE ? OR isbn LIKE ?"
    params = [like, like, like, like, like]

    total = db().execute(f"SELECT COUNT(*) FROM books {where}", params).fetchone()[0]

    try:
        page     = max(1, int(request.args.get("page", 1)))
        per_page = min(int(request.args.get("per_page", current_app.config["DEFAULT_PAGE_SIZE"])),
                       current_app.config["MAX_PAGE_SIZE"])
    except ValueError:
        return error_response("Invalid pagination parameters", 400)

    offset      = (page - 1) * per_page
    total_pages = max(1, (total + per_page - 1) // per_page)

    rows = db().execute(
        f"SELECT * FROM books {where} ORDER BY title ASC LIMIT ? OFFSET ?",
        params + [per_page, offset]
    ).fetchall()

    meta = {
        "query": q, "page": page, "per_page": per_page, "total": total,
        "total_pages": total_pages, "has_next": page < total_pages, "has_prev": page > 1,
    }
    return success_response([row_to_dict(r) for r in rows], meta=meta)


# ══════════════════════════════════════════════
#  GET /api/v1/books/<id>
# ══════════════════════════════════════════════
@books_bp.route("/<int:book_id>", methods=["GET"])
@require_api_key
def get_book(book_id):
    book = db().execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
    if not book:
        return error_response(f"Book with id {book_id} not found", 404)
    return success_response(row_to_dict(book))


# ══════════════════════════════════════════════
#  PUT /api/v1/books/<id>
# ══════════════════════════════════════════════
@books_bp.route("/<int:book_id>", methods=["PUT"])
@require_api_key
def replace_book(book_id):
    book = db().execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
    if not book:
        return error_response(f"Book with id {book_id} not found", 404)

    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be valid JSON", 400)

    cleaned, errors = validate_book_create(data)
    if errors:
        return error_response("Validation failed", 422, errors=errors)

    if cleaned.get("isbn"):
        existing = db().execute(
            "SELECT id FROM books WHERE isbn = ? AND id != ?", [cleaned["isbn"], book_id]
        ).fetchone()
        if existing:
            return error_response(f"ISBN '{cleaned['isbn']}' already used by book id {existing['id']}", 409)

    db().execute(
        """UPDATE books SET title=:title, author=:author, isbn=:isbn, genre=:genre,
           year=:year, pages=:pages, rating=:rating, description=:description,
           available=:available, updated_at=:updated_at WHERE id=:id""",
        {
            "title": cleaned["title"], "author": cleaned["author"],
            "isbn": cleaned.get("isbn"), "genre": cleaned.get("genre"),
            "year": cleaned.get("year"), "pages": cleaned.get("pages"),
            "rating": cleaned.get("rating"), "description": cleaned.get("description"),
            "available": int(cleaned.get("available", True)),
            "updated_at": now(), "id": book_id,
        }
    )
    db().commit()
    book = db().execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
    return success_response(row_to_dict(book))


# ══════════════════════════════════════════════
#  PATCH /api/v1/books/<id>
# ══════════════════════════════════════════════
@books_bp.route("/<int:book_id>", methods=["PATCH"])
@require_api_key
def update_book(book_id):
    book = db().execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
    if not book:
        return error_response(f"Book with id {book_id} not found", 404)

    data = request.get_json(silent=True)
    if not data:
        return error_response("Request body must be valid JSON", 400)

    cleaned, errors = validate_book_update(data)
    if errors:
        return error_response("Validation failed", 422, errors=errors)
    if not cleaned:
        return error_response("No valid fields provided for update", 400)

    if cleaned.get("isbn"):
        existing = db().execute(
            "SELECT id FROM books WHERE isbn = ? AND id != ?", [cleaned["isbn"], book_id]
        ).fetchone()
        if existing:
            return error_response(f"ISBN already used by book id {existing['id']}", 409)

    fields = ", ".join(f"{k} = :{k}" for k in cleaned)
    cleaned["updated_at"] = now()
    cleaned["id"] = book_id
    db().execute(f"UPDATE books SET {fields}, updated_at = :updated_at WHERE id = :id", cleaned)
    db().commit()

    book = db().execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
    return success_response(row_to_dict(book))


# ══════════════════════════════════════════════
#  DELETE /api/v1/books/<id>
# ══════════════════════════════════════════════
@books_bp.route("/<int:book_id>", methods=["DELETE"])
@require_api_key
def delete_book(book_id):
    book = db().execute("SELECT * FROM books WHERE id = ?", [book_id]).fetchone()
    if not book:
        return error_response(f"Book with id {book_id} not found", 404)

    db().execute("DELETE FROM books WHERE id = ?", [book_id])
    db().commit()
    return success_response({"message": f"Book '{book['title']}' deleted successfully", "id": book_id})
