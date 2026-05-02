"""
Database layer for the ecommerce MCP server.
Provides connection management and schema initialization.
"""

import sqlite3
import os

# Always resolve the DB path relative to this file's directory,
# so the server works regardless of the working directory it's launched from.
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ecommerce.db")


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """
    Return a sqlite3 connection with row_factory set to sqlite3.Row
    and foreign key enforcement enabled.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(db_path: str = DB_PATH) -> None:
    """
    Initialize the database schema using CREATE TABLE IF NOT EXISTS.
    Safe to call multiple times (idempotent).
    """
    conn = get_connection(db_path)
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS products (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                name            TEXT    NOT NULL,
                description     TEXT,
                price           REAL    NOT NULL CHECK(price >= 0),
                stock_quantity  INTEGER NOT NULL CHECK(stock_quantity >= 0),
                category        TEXT
            );

            CREATE TABLE IF NOT EXISTS customers (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name    TEXT    NOT NULL,
                email   TEXT    NOT NULL UNIQUE,
                phone   TEXT,
                address TEXT
            );

            CREATE TABLE IF NOT EXISTS orders (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL REFERENCES customers(id),
                status      TEXT    NOT NULL DEFAULT 'pending',
                created_at  TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS order_items (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id    INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                product_id  INTEGER NOT NULL REFERENCES products(id),
                quantity    INTEGER NOT NULL CHECK(quantity > 0),
                unit_price  REAL    NOT NULL CHECK(unit_price >= 0)
            );
        """)
        conn.commit()
    finally:
        conn.close()
