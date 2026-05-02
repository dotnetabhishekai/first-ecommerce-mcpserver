"""
Customer service — business logic for customer CRUD operations.
"""

import sqlite3
import database


def create_customer(name, email, phone=None, address=None) -> dict:
    """Create a new customer. Returns the created customer dict or {"error": "..."}."""
    if not isinstance(name, str):
        return {"error": "Invalid type for argument name: expected str"}
    if not isinstance(email, str):
        return {"error": "Invalid type for argument email: expected str"}
    if phone is not None and not isinstance(phone, str):
        return {"error": "Invalid type for argument phone: expected str"}
    if address is not None and not isinstance(address, str):
        return {"error": "Invalid type for argument address: expected str"}

    if not name or not name.strip():
        return {"error": "Missing required field: name"}
    if not email or not email.strip():
        return {"error": "Missing required field: email"}

    try:
        conn = database.get_connection()
        try:
            cursor = conn.execute(
                "INSERT INTO customers (name, email, phone, address) VALUES (?, ?, ?, ?)",
                (name, email, phone, address),
            )
            conn.commit()
            customer_id = cursor.lastrowid
        finally:
            conn.close()
    except sqlite3.IntegrityError as e:
        msg = str(e)
        if "UNIQUE" in msg.upper() or "unique" in msg:
            return {"error": "Email already registered"}
        return {"error": f"Database error: {e}"}
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    return get_customer(customer_id)


def get_customer(customer_id) -> dict:
    """Retrieve a customer by id. Returns the customer dict or {"error": "..."}."""
    if not isinstance(customer_id, int):
        return {"error": "Invalid type for argument customer_id: expected int"}

    try:
        conn = database.get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM customers WHERE id = ?", (customer_id,)
            ).fetchone()
        finally:
            conn.close()
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    if row is None:
        return {"error": f"Customer with id {customer_id} not found"}
    return dict(row)


def list_customers() -> list:
    """Return all customers as a list of dicts."""
    try:
        conn = database.get_connection()
        try:
            rows = conn.execute("SELECT * FROM customers").fetchall()
        finally:
            conn.close()
    except sqlite3.Error as e:
        return [{"error": f"Database error: {e}"}]

    return [dict(row) for row in rows]


def update_customer(customer_id, **fields) -> dict:
    """Update a customer's fields. Returns the updated customer dict or {"error": "..."}."""
    if not isinstance(customer_id, int):
        return {"error": "Invalid type for argument customer_id: expected int"}

    # Validate types for provided fields
    if "name" in fields:
        if not isinstance(fields["name"], str):
            return {"error": "Invalid type for argument name: expected str"}
        if not fields["name"].strip():
            return {"error": "Missing required field: name"}

    if "email" in fields:
        if not isinstance(fields["email"], str):
            return {"error": "Invalid type for argument email: expected str"}
        if not fields["email"].strip():
            return {"error": "Missing required field: email"}

    if "phone" in fields and fields["phone"] is not None:
        if not isinstance(fields["phone"], str):
            return {"error": "Invalid type for argument phone: expected str"}

    if "address" in fields and fields["address"] is not None:
        if not isinstance(fields["address"], str):
            return {"error": "Invalid type for argument address: expected str"}

    allowed = {"name", "email", "phone", "address"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return get_customer(customer_id)

    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [customer_id]

    try:
        conn = database.get_connection()
        try:
            cursor = conn.execute(
                f"UPDATE customers SET {set_clause} WHERE id = ?", values
            )
            conn.commit()
            affected = cursor.rowcount
        finally:
            conn.close()
    except sqlite3.IntegrityError as e:
        msg = str(e)
        if "UNIQUE" in msg.upper() or "unique" in msg:
            return {"error": "Email already registered"}
        return {"error": f"Database error: {e}"}
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    if affected == 0:
        return {"error": f"Customer with id {customer_id} not found"}
    return get_customer(customer_id)


def delete_customer(customer_id) -> dict:
    """Delete a customer by id. Returns {"deleted": True} or {"error": "..."}."""
    if not isinstance(customer_id, int):
        return {"error": "Invalid type for argument customer_id: expected int"}

    try:
        conn = database.get_connection()
        try:
            cursor = conn.execute(
                "DELETE FROM customers WHERE id = ?", (customer_id,)
            )
            conn.commit()
            affected = cursor.rowcount
        finally:
            conn.close()
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    if affected == 0:
        return {"error": f"Customer with id {customer_id} not found"}
    return {"deleted": True, "id": customer_id}
