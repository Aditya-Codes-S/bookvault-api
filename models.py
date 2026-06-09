"""
Database schema and helper functions using raw sqlite3.
"""

import sqlite3
from datetime import datetime


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS books (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    author      TEXT    NOT NULL,
    isbn        TEXT    UNIQUE,
    genre       TEXT,
    year        INTEGER,
    pages       INTEGER,
    rating      REAL,
    description TEXT,
    available   INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_books_title  ON books(title);
CREATE INDEX IF NOT EXISTS idx_books_author ON books(author);
CREATE INDEX IF NOT EXISTS idx_books_genre  ON books(genre);
"""


def init_db(conn):
    """Create tables if they don't exist."""
    conn.executescript(CREATE_TABLE_SQL)
    conn.commit()


def row_to_dict(row):
    """Convert sqlite3.Row to a plain dict."""
    if row is None:
        return None
    return dict(row)
