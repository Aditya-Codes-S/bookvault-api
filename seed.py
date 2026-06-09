"""
Seed the database with sample books.
Run with: python seed.py
"""

import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from app.extensions import db
from app.models import Book

SAMPLE_BOOKS = [
    {
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "isbn": "9780132350884",
        "genre": "Technology",
        "year": 2008,
        "pages": 431,
        "rating": 4.7,
        "description": "A handbook of agile software craftsmanship.",
        "available": True,
    },
    {
        "title": "The Pragmatic Programmer",
        "author": "David Thomas",
        "isbn": "9780135957059",
        "genre": "Technology",
        "year": 2019,
        "pages": 352,
        "rating": 4.8,
        "description": "Your journey to mastery in software development.",
        "available": True,
    },
    {
        "title": "Design Patterns",
        "author": "Gang of Four",
        "isbn": "9780201633610",
        "genre": "Technology",
        "year": 1994,
        "pages": 395,
        "rating": 4.5,
        "description": "Elements of reusable object-oriented software.",
        "available": False,
    },
    {
        "title": "The Hitchhiker's Guide to the Galaxy",
        "author": "Douglas Adams",
        "isbn": "9780345391803",
        "genre": "Science Fiction",
        "year": 1979,
        "pages": 224,
        "rating": 4.6,
        "description": "A comedic science fiction series.",
        "available": True,
    },
    {
        "title": "Dune",
        "author": "Frank Herbert",
        "isbn": "9780441013593",
        "genre": "Science Fiction",
        "year": 1965,
        "pages": 896,
        "rating": 4.8,
        "description": "A sweeping tale of politics, religion and ecology.",
        "available": True,
    },
    {
        "title": "Atomic Habits",
        "author": "James Clear",
        "isbn": "9780735211292",
        "genre": "Self-Help",
        "year": 2018,
        "pages": 320,
        "rating": 4.8,
        "description": "Tiny changes, remarkable results.",
        "available": True,
    },
    {
        "title": "Sapiens",
        "author": "Yuval Noah Harari",
        "isbn": "9780062316097",
        "genre": "History",
        "year": 2011,
        "pages": 443,
        "rating": 4.6,
        "description": "A brief history of humankind.",
        "available": False,
    },
    {
        "title": "1984",
        "author": "George Orwell",
        "isbn": "9780451524935",
        "genre": "Fiction",
        "year": 1949,
        "pages": 328,
        "rating": 4.7,
        "description": "A dystopian social science fiction novel.",
        "available": True,
    },
]


def seed():
    app = create_app("development")
    with app.app_context():
        existing = Book.query.count()
        if existing > 0:
            print(f"  Database already has {existing} book(s). Skipping seed.")
            print("  To re-seed, delete bookvault_dev.db and run again.")
            return

        for data in SAMPLE_BOOKS:
            db.session.add(Book(**data))

        db.session.commit()
        print(f"  ✅ Seeded {len(SAMPLE_BOOKS)} books successfully!")


if __name__ == "__main__":
    seed()
