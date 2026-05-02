"""
Order service — business logic for order CRUD operations.
"""

import sqlite3
from datetime import datetime, timezone
import database

VALID_ORDER_STATUSES = {"pending", "confirmed", "shipped", "delivered", "cancelled"}


def create_order(customer_id, items: list) -> dict:
    """Create a new order. Returns the created order dict or {"error": "..."}."""
    if not isinstance(customer_id, int):
        return {"error": "Invalid type for argument customer_id: expected int"}
    if not isinstance(items, list):
        return {"error": "Invalid type for argument items: expected list"}

    if not items:
        return {"error": "Order must contain at least one item"}

    try:
        conn = database.get_connection()
        try:
            # Verify customer exists
            customer_row = conn.execute(
                "SELECT id FROM customers WHERE id = ?", (customer_id,)
            ).fetchone()
            if customer_row is None:
                return {"error": f"Customer with id {customer_id} not found"}

            # Validate each item and look up product prices
            resolved_items = []
            for item in items:
                if not isinstance(item, dict):
                    return {"error": "Invalid type for argument items: expected list of dicts"}
                product_id = item.get("product_id")
                quantity = item.get("quantity")
                if product_id is None:
                    return {"error": "Missing required field: product_id in order item"}
                if quantity is None:
                    return {"error": "Missing required field: quantity in order item"}
                if not isinstance(product_id, int):
                    return {"error": "Invalid type for argument product_id: expected int"}
                if not isinstance(quantity, int):
                    return {"error": "Invalid type for argument quantity: expected int"}
                if quantity <= 0:
                    return {"error": "quantity must be greater than 0"}

                product_row = conn.execute(
                    "SELECT id, price FROM products WHERE id = ?", (product_id,)
                ).fetchone()
                if product_row is None:
                    return {"error": f"Product with id {product_id} not found"}

                resolved_items.append({
                    "product_id": product_id,
                    "quantity": quantity,
                    "unit_price": product_row["price"],
                })

            # Insert order
            created_at = datetime.now(timezone.utc).isoformat()
            cursor = conn.execute(
                "INSERT INTO orders (customer_id, status, created_at) VALUES (?, ?, ?)",
                (customer_id, "pending", created_at),
            )
            order_id = cursor.lastrowid

            # Insert order items
            for resolved in resolved_items:
                conn.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                    (order_id, resolved["product_id"], resolved["quantity"], resolved["unit_price"]),
                )

            conn.commit()
        finally:
            conn.close()
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    return get_order(order_id)


def get_order(order_id) -> dict:
    """Retrieve an order by id, including its items. Returns the order dict or {"error": "..."}."""
    if not isinstance(order_id, int):
        return {"error": "Invalid type for argument order_id: expected int"}

    try:
        conn = database.get_connection()
        try:
            order_row = conn.execute(
                "SELECT * FROM orders WHERE id = ?", (order_id,)
            ).fetchone()
            if order_row is None:
                return {"error": f"Order with id {order_id} not found"}

            item_rows = conn.execute(
                "SELECT product_id, quantity, unit_price FROM order_items WHERE order_id = ?",
                (order_id,),
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    order = dict(order_row)
    order["items"] = [dict(row) for row in item_rows]
    return order


def list_orders() -> list:
    """Return all orders as a list of dicts (each including their items)."""
    try:
        conn = database.get_connection()
        try:
            order_rows = conn.execute("SELECT * FROM orders").fetchall()
            orders = []
            for order_row in order_rows:
                order = dict(order_row)
                item_rows = conn.execute(
                    "SELECT product_id, quantity, unit_price FROM order_items WHERE order_id = ?",
                    (order["id"],),
                ).fetchall()
                order["items"] = [dict(row) for row in item_rows]
                orders.append(order)
        finally:
            conn.close()
    except sqlite3.Error as e:
        return [{"error": f"Database error: {e}"}]

    return orders


def update_order_status(order_id, status) -> dict:
    """Update an order's status. Returns the updated order dict or {"error": "..."}."""
    if not isinstance(order_id, int):
        return {"error": "Invalid type for argument order_id: expected int"}
    if not isinstance(status, str):
        return {"error": "Invalid type for argument status: expected str"}

    if status not in VALID_ORDER_STATUSES:
        valid = ", ".join(sorted(VALID_ORDER_STATUSES))
        return {"error": f"Invalid status. Must be one of: {valid}"}

    try:
        conn = database.get_connection()
        try:
            cursor = conn.execute(
                "UPDATE orders SET status = ? WHERE id = ?", (status, order_id)
            )
            conn.commit()
            affected = cursor.rowcount
        finally:
            conn.close()
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    if affected == 0:
        return {"error": f"Order with id {order_id} not found"}
    return get_order(order_id)


def delete_order(order_id) -> dict:
    """Delete an order by id (cascades to order_items). Returns {"deleted": True} or {"error": "..."}."""
    if not isinstance(order_id, int):
        return {"error": "Invalid type for argument order_id: expected int"}

    try:
        conn = database.get_connection()
        try:
            cursor = conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))
            conn.commit()
            affected = cursor.rowcount
        finally:
            conn.close()
    except sqlite3.Error as e:
        return {"error": f"Database error: {e}"}

    if affected == 0:
        return {"error": f"Order with id {order_id} not found"}
    return {"deleted": True, "id": order_id}
