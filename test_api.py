"""
Comprehensive test suite for BookVault API.
Run with: python -m unittest tests/test_api.py -v
"""

import json, os, sys, sqlite3, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import create_app

API_KEY = "test-api-key-12345"
HEADERS = {"X-API-Key": API_KEY, "Content-Type": "application/json"}

def make_book(**overrides):
    base = {"title": "Test Book", "author": "Test Author", "isbn": "1234567890",
            "genre": "Fiction", "year": 2020, "pages": 300,
            "rating": 4.2, "description": "A test book.", "available": True}
    base.update(overrides)
    return base

class BaseTestCase(unittest.TestCase):
    def setUp(self):
        # Fresh temp DB file per test — fully isolated
        self._db_fd, self._db_path = tempfile.mkstemp(suffix=".db")
        self.app = create_app("testing")
        self.app.config["DB_PATH"] = self._db_path
        self.app.config["DB_URI"]  = False
        self.client = self.app.test_client()

    def tearDown(self):
        os.close(self._db_fd)
        os.unlink(self._db_path)

    def post_book(self, **overrides):
        return self.client.post("/api/v1/books", data=json.dumps(make_book(**overrides)), headers=HEADERS)

    def get_json(self, res):
        return json.loads(res.data)


class TestAuthentication(BaseTestCase):
    def test_missing_api_key_returns_401(self):
        res = self.client.get("/api/v1/books")
        self.assertEqual(res.status_code, 401)
        self.assertFalse(self.get_json(res)["success"])

    def test_invalid_api_key_returns_403(self):
        self.assertEqual(self.client.get("/api/v1/books", headers={"X-API-Key": "wrong"}).status_code, 403)

    def test_valid_api_key_passes(self):
        self.assertEqual(self.client.get("/api/v1/books", headers={"X-API-Key": API_KEY}).status_code, 200)

    def test_health_check_no_auth(self):
        self.assertEqual(self.client.get("/health").status_code, 200)


class TestCreateBook(BaseTestCase):
    def test_create_book_success(self):
        res = self.post_book()
        self.assertEqual(res.status_code, 201)
        data = self.get_json(res)
        self.assertTrue(data["success"])
        self.assertEqual(data["data"]["title"], "Test Book")
        self.assertIsNotNone(data["data"]["id"])

    def test_create_missing_title_returns_422(self):
        res = self.post_book(title="")
        self.assertEqual(res.status_code, 422)
        self.assertIn("title", [e["field"] for e in self.get_json(res)["errors"]])

    def test_create_missing_author_returns_422(self):
        res = self.client.post("/api/v1/books", data=json.dumps({"title": "No Author"}), headers=HEADERS)
        self.assertEqual(res.status_code, 422)

    def test_create_invalid_rating_returns_422(self):
        self.assertEqual(self.post_book(rating=9.9).status_code, 422)

    def test_create_invalid_year_returns_422(self):
        self.assertEqual(self.post_book(year=999).status_code, 422)

    def test_create_duplicate_isbn_returns_409(self):
        self.post_book(isbn="DUP-ISBN")
        self.assertEqual(self.post_book(title="Another", isbn="DUP-ISBN").status_code, 409)

    def test_create_minimal_book(self):
        res = self.client.post("/api/v1/books", data=json.dumps({"title": "Min", "author": "A"}), headers=HEADERS)
        self.assertEqual(res.status_code, 201)

    def test_create_invalid_json_returns_400(self):
        self.assertEqual(self.client.post("/api/v1/books", data="not json", headers=HEADERS).status_code, 400)


class TestGetBook(BaseTestCase):
    def test_get_book_success(self):
        book_id = self.get_json(self.post_book())["data"]["id"]
        res = self.client.get(f"/api/v1/books/{book_id}", headers=HEADERS)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.get_json(res)["data"]["id"], book_id)

    def test_get_nonexistent_returns_404(self):
        self.assertEqual(self.client.get("/api/v1/books/99999", headers=HEADERS).status_code, 404)

    def test_list_books_empty(self):
        data = self.get_json(self.client.get("/api/v1/books", headers=HEADERS))
        self.assertEqual(data["data"], [])
        self.assertEqual(data["meta"]["total"], 0)

    def test_list_returns_all(self):
        for i in range(3):
            self.post_book(isbn=f"i{i}", title=f"Book {i}")
        data = self.get_json(self.client.get("/api/v1/books", headers=HEADERS))
        self.assertEqual(data["meta"]["total"], 3)

    def test_pagination(self):
        for i in range(15):
            self.post_book(isbn=f"p{i}")
        data = self.get_json(self.client.get("/api/v1/books?page=1&per_page=5", headers=HEADERS))
        self.assertEqual(len(data["data"]), 5)
        self.assertEqual(data["meta"]["total"], 15)
        self.assertEqual(data["meta"]["total_pages"], 3)
        self.assertTrue(data["meta"]["has_next"])

    def test_filter_by_genre(self):
        self.post_book(isbn="g1", genre="Fiction")
        self.post_book(isbn="g2", genre="Fiction")
        self.post_book(isbn="g3", genre="Non-Fiction")
        data = self.get_json(self.client.get("/api/v1/books?genre=Fiction", headers=HEADERS))
        self.assertEqual(data["meta"]["total"], 2)

    def test_filter_by_available(self):
        self.post_book(isbn="a1", available=True)
        self.post_book(isbn="a2", available=False)
        self.post_book(isbn="a3", available=True)
        data = self.get_json(self.client.get("/api/v1/books?available=true", headers=HEADERS))
        self.assertEqual(data["meta"]["total"], 2)

    def test_filter_by_min_rating(self):
        self.post_book(isbn="r1", rating=3.0)
        self.post_book(isbn="r2", rating=4.5)
        self.post_book(isbn="r3", rating=4.8)
        data = self.get_json(self.client.get("/api/v1/books?min_rating=4.0", headers=HEADERS))
        self.assertEqual(data["meta"]["total"], 2)

    def test_sort_by_title(self):
        self.post_book(isbn="s1", title="Zebra")
        self.post_book(isbn="s2", title="Apple")
        self.post_book(isbn="s3", title="Mango")
        data = self.get_json(self.client.get("/api/v1/books?sort_by=title&order=asc", headers=HEADERS))
        titles = [b["title"] for b in data["data"]]
        self.assertEqual(titles, sorted(titles))


class TestUpdateBook(BaseTestCase):
    def test_put_book_success(self):
        book_id = self.get_json(self.post_book())["data"]["id"]
        updated = make_book(title="Updated Title", author="New Author")
        res = self.client.put(f"/api/v1/books/{book_id}", data=json.dumps(updated), headers=HEADERS)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.get_json(res)["data"]["title"], "Updated Title")

    def test_patch_partial_update(self):
        book_id = self.get_json(self.post_book())["data"]["id"]
        res = self.client.patch(f"/api/v1/books/{book_id}",
                                data=json.dumps({"rating": 5.0, "available": False}), headers=HEADERS)
        self.assertEqual(res.status_code, 200)
        d = self.get_json(res)["data"]
        self.assertEqual(d["rating"], 5.0)
        self.assertFalse(d["available"])
        self.assertEqual(d["title"], "Test Book")

    def test_put_nonexistent_returns_404(self):
        res = self.client.put("/api/v1/books/99999", data=json.dumps(make_book()), headers=HEADERS)
        self.assertEqual(res.status_code, 404)

    def test_patch_empty_body_returns_400(self):
        book_id = self.get_json(self.post_book())["data"]["id"]
        res = self.client.patch(f"/api/v1/books/{book_id}", data=json.dumps({}), headers=HEADERS)
        self.assertEqual(res.status_code, 400)


class TestDeleteBook(BaseTestCase):
    def test_delete_success(self):
        book_id = self.get_json(self.post_book())["data"]["id"]
        self.assertEqual(self.client.delete(f"/api/v1/books/{book_id}", headers=HEADERS).status_code, 200)
        self.assertEqual(self.client.get(f"/api/v1/books/{book_id}", headers=HEADERS).status_code, 404)

    def test_delete_nonexistent_returns_404(self):
        self.assertEqual(self.client.delete("/api/v1/books/99999", headers=HEADERS).status_code, 404)


class TestSearch(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.post_book(isbn="q1", title="Python Programming", author="Guido")
        self.post_book(isbn="q2", title="JavaScript Basics",  author="Brendan")
        self.post_book(isbn="q3", title="Clean Code",         author="Robert", description="Python tips")

    def test_search_by_title(self):
        data = self.get_json(self.client.get("/api/v1/books/search?q=Python", headers=HEADERS))
        self.assertEqual(data["meta"]["total"], 2)

    def test_search_by_author(self):
        data = self.get_json(self.client.get("/api/v1/books/search?q=Guido", headers=HEADERS))
        self.assertEqual(data["meta"]["total"], 1)

    def test_search_no_results(self):
        data = self.get_json(self.client.get("/api/v1/books/search?q=Fortran", headers=HEADERS))
        self.assertEqual(data["meta"]["total"], 0)

    def test_search_missing_query_returns_400(self):
        self.assertEqual(self.client.get("/api/v1/books/search", headers=HEADERS).status_code, 400)

    def test_search_too_short_returns_400(self):
        self.assertEqual(self.client.get("/api/v1/books/search?q=a", headers=HEADERS).status_code, 400)


class TestStats(BaseTestCase):
    def test_stats_empty(self):
        data = self.get_json(self.client.get("/api/v1/books/stats", headers=HEADERS))
        self.assertEqual(data["data"]["total_books"], 0)

    def test_stats_with_books(self):
        self.post_book(isbn="st1", rating=4.0, available=True)
        self.post_book(isbn="st2", rating=5.0, available=False)
        data = self.get_json(self.client.get("/api/v1/books/stats", headers=HEADERS))
        self.assertEqual(data["data"]["total_books"], 2)
        self.assertEqual(data["data"]["available_books"], 1)
        self.assertEqual(data["data"]["average_rating"], 4.5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
