"""
Product service — business logic for product CRUD operations.
"""

import sqlite3
import database


def create_product(name, description=None, price=0.0, stock_quantity=0, category=None) -> dict:
    """Create a new product. Returns the created product dict or {"error": "..."}."""
    if not isinstance(name, str):
        return {"error": "Invalid type for argument name: expected str"}
    if not isinstance(price, (int, float)):
        return {"error": "Invalid type for argument price: expected float"}
    if not isinstance(stock_quantity, int):
        return {"error": "Invalid type for argument stock_quantity: expected int"}

    if not name or not name.strip():
        return {"error": "Missing required field: name"}
    if price < 0:
        return {"error": "price must be non-negative"}
    if stock_quantity < 0:
        return {"error": "stock_quantity must be non-negative"}

    try:
        conn = database.get_connection()
        try:
            cursor = conn.execute(
                "INSERT INTO products (name, description, price, stock_quantity, category) VALUES (?, ?, ?, ?, ?)",
                (name, description, price, stock_quantity, category),
            )
            conn.commit()
            product_id = cursor.lastrowid
        finally:
            conn.close()
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    return get_product(product_id)


def get_product(product_id) -> dict:
    """Retrieve a product by id. Returns the product dict or {"error": "..."}."""
    if not isinstance(product_id, int):
        return {"error": "Invalid type for argument product_id: expected int"}

    try:
        conn = database.get_connection()
        try:
            row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        finally:
            conn.close()
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    if row is None:
        return {"error": f"Product with id {product_id} not found"}
    return dict(row)


def list_products() -> list:
    """Return all products as a list of dicts."""
    try:
        conn = database.get_connection()
        try:
            rows = conn.execute("SELECT * FROM products").fetchall()
        finally:
            conn.close()
    except sqlite3.Error as e:
        return [{"error": f"Database error: {e}"}]

    return [dict(row) for row in rows]


def update_product(product_id, **fields) -> dict:
    """Update a product's fields. Returns the updated product dict or {"error": "..."}."""
    if not isinstance(product_id, int):
        return {"error": "Invalid type for argument product_id: expected int"}

    # Validate types and values for provided fields
    if "price" in fields:
        if not isinstance(fields["price"], (int, float)):
            return {"error": "Invalid type for argument price: expected float"}
        if fields["price"] < 0:
            return {"error": "price must be non-negative"}

    if "stock_quantity" in fields:
        if not isinstance(fields["stock_quantity"], int):
            return {"error": "Invalid type for argument stock_quantity: expected int"}
        if fields["stock_quantity"] < 0:
            return {"error": "stock_quantity must be non-negative"}

    if "name" in fields and (not isinstance(fields["name"], str) or not fields["name"].strip()):
        return {"error": "Missing required field: name"}

    allowed = {"name", "description", "price", "stock_quantity", "category"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return get_product(product_id)

    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [product_id]

    try:
        conn = database.get_connection()
        try:
            cursor = conn.execute(
                f"UPDATE products SET {set_clause} WHERE id = ?", values
            )
            conn.commit()
            affected = cursor.rowcount
        finally:
            conn.close()
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    if affected == 0:
        return {"error": f"Product with id {product_id} not found"}
    return get_product(product_id)


def delete_product(product_id) -> dict:
    """Delete a product by id. Returns {"deleted": True} or {"error": "..."}."""
    if not isinstance(product_id, int):
        return {"error": "Invalid type for argument product_id: expected int"}

    try:
        conn = database.get_connection()
        try:
            cursor = conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
            conn.commit()
            affected = cursor.rowcount
        finally:
            conn.close()
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    if affected == 0:
        return {"error": f"Product with id {product_id} not found"}
    return {"deleted": True, "id": product_id}
