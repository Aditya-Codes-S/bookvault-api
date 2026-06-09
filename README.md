# BookVault API 📚

> A professional RESTful API for managing a book collection — built with Flask and SQLite.
> Features full CRUD, search, filtering, sorting, pagination, API key authentication, and input validation.

---

## Features

- **Full CRUD** — Create, Read, Update (PUT + PATCH), Delete
- **Search** — Full-text search across title, author, description, genre, ISBN
- **Filtering** — Filter by genre, author, availability, rating range, year
- **Sorting** — Sort by any field, ascending or descending
- **Pagination** — Page through results with metadata
- **Stats** — Aggregate statistics across the collection
- **Auth** — API key authentication via `X-API-Key` header
- **Validation** — Detailed per-field error messages (422 Unprocessable Entity)
- **Error handling** — Consistent JSON error responses for all failures

---

## Project Structure

```
bookapi/
├── app/
│   ├── __init__.py        # Flask app factory
│   ├── config.py          # Dev / test / prod configurations
│   ├── models.py          # SQLite schema
│   ├── routes.py          # All API endpoints
│   ├── auth.py            # API key middleware
│   ├── validators.py      # Input validation
│   └── responses.py       # Response helpers + pagination
├── tests/
│   └── test_api.py        # 34 unit tests
├── run.py                 # App entry point
├── seed.py                # Sample data loader
└── requirements.txt
```

---

## Installation & Setup

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/bookvault-api.git
cd bookvault-api
```

### 2. Create a virtual environment
```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On Mac/Linux:
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the API
```bash
python run.py
```

The API starts at `http://127.0.0.1:5000`

### 5. (Optional) Seed sample data
```bash
python seed.py
```

---

## Authentication

All `/api/v1/` endpoints require an API key in the request header:

```
X-API-Key: dev-api-key-12345
```

Default dev keys: `dev-api-key-12345`, `test-api-key-67890`

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/books` | List all books (filterable, sortable, paginated) |
| `POST` | `/api/v1/books` | Create a new book |
| `GET` | `/api/v1/books/<id>` | Get a single book |
| `PUT` | `/api/v1/books/<id>` | Full replace a book |
| `PATCH` | `/api/v1/books/<id>` | Partial update a book |
| `DELETE` | `/api/v1/books/<id>` | Delete a book |
| `GET` | `/api/v1/books/search?q=...` | Full-text search |
| `GET` | `/api/v1/books/stats` | Collection statistics |
| `GET` | `/health` | Health check (no auth needed) |

---

## Usage Examples

### Create a book
```bash
curl -X POST http://localhost:5000/api/v1/books \
  -H "X-API-Key: dev-api-key-12345" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Clean Code",
    "author": "Robert C. Martin",
    "isbn": "9780132350884",
    "genre": "Technology",
    "year": 2008,
    "pages": 431,
    "rating": 4.7,
    "available": true
  }'
```

### List books with filters
```bash
curl "http://localhost:5000/api/v1/books?genre=Technology&sort_by=rating&order=desc&page=1&per_page=5" \
  -H "X-API-Key: dev-api-key-12345"
```

### Search books
```bash
curl "http://localhost:5000/api/v1/books/search?q=clean" \
  -H "X-API-Key: dev-api-key-12345"
```

### Update a field
```bash
curl -X PATCH http://localhost:5000/api/v1/books/1 \
  -H "X-API-Key: dev-api-key-12345" \
  -H "Content-Type: application/json" \
  -d '{"available": false, "rating": 4.9}'
```

### Delete a book
```bash
curl -X DELETE http://localhost:5000/api/v1/books/1 \
  -H "X-API-Key: dev-api-key-12345"
```

---

## Query Parameters (GET /api/v1/books)

| Parameter | Type | Description | Example |
|-----------|------|-------------|---------|
| `genre` | string | Filter by genre (exact) | `?genre=Fiction` |
| `author` | string | Filter by author (partial) | `?author=Martin` |
| `available` | bool | Filter availability | `?available=true` |
| `year` | int | Filter by publication year | `?year=2020` |
| `min_rating` | float | Minimum rating | `?min_rating=4.0` |
| `max_rating` | float | Maximum rating | `?max_rating=5.0` |
| `sort_by` | string | Field to sort by | `?sort_by=rating` |
| `order` | string | `asc` or `desc` | `?order=desc` |
| `page` | int | Page number | `?page=2` |
| `per_page` | int | Results per page (max 100) | `?per_page=20` |

---

## Response Format

All responses follow a consistent envelope:

```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "page": 1,
    "per_page": 10,
    "total": 42,
    "total_pages": 5,
    "has_next": true,
    "has_prev": false
  }
}
```

Error responses:
```json
{
  "success": false,
  "error": "Validation failed",
  "errors": [
    { "field": "rating", "message": "Rating must be between 0.0 and 5.0" }
  ]
}
```

---

## Running the Tests

```bash
python -m unittest tests/test_api.py -v
```

Expected: **34 tests, all passing ✅**

Test coverage includes:
- Authentication (missing key, invalid key, valid key)
- Create (success, missing fields, invalid values, duplicate ISBN)
- Read (single book, list, pagination, all filters, sorting)
- Update (PUT full replace, PATCH partial, validation)
- Delete (success, not found)
- Search (by title, author, description, no results, edge cases)
- Stats (empty DB, with data)

---

## Requirements

- Python 3.8+
- Flask 3.x
- No ORM — uses raw SQLite3 (built into Python standard library)
