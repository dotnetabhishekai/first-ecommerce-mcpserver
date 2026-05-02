# How the Ecommerce MCP Server Works

This document walks through the architecture, data flow, and real examples of how the ecommerce MCP server operates.

---

## What is MCP?

Model Context Protocol (MCP) is an open standard that lets AI assistants (like Claude or Kiro) call external tools — functions that read or write real data — during a conversation. Instead of the AI guessing or hallucinating data, it invokes a tool and gets back a structured result.

This server exposes 15 such tools covering a full e-commerce CRUD API.

---

## Architecture

```
┌─────────────────────┐        stdio         ┌──────────────────────────┐
│   MCP Client        │ ◄──────────────────► │  server.py (FastMCP)     │
│ (Kiro / Claude)     │    JSON-RPC over      │  15 registered tools     │
└─────────────────────┘    stdin / stdout     └────────────┬─────────────┘
                                                           │
                                              ┌────────────▼─────────────┐
                                              │  Service Layer           │
                                              │  product_service.py      │
                                              │  customer_service.py     │
                                              │  order_service.py        │
                                              └────────────┬─────────────┘
                                                           │
                                              ┌────────────▼─────────────┐
                                              │  database.py             │
                                              │  SQLite → ecommerce.db   │
                                              └──────────────────────────┘
```

The client never touches the database directly. Every operation goes through:

1. **MCP tool call** — client sends a JSON-RPC request naming the tool and its arguments
2. **server.py** — receives the call, delegates to the appropriate service function
3. **Service layer** — validates inputs, runs business logic, executes SQL
4. **database.py** — manages the SQLite connection and schema
5. **Response** — a plain Python dict is returned up the chain and serialized to JSON for the client

---

## Startup Sequence

When the MCP client launches `server.py`:

```python
# server.py
if __name__ == "__main__":
    database.init_schema()   # creates tables if they don't exist
    mcp.run()                # starts stdio listener
```

`init_schema()` runs `CREATE TABLE IF NOT EXISTS` for all four tables, so it's safe to call on every startup — existing data is never touched.

```python
# database.py
def init_schema(db_path: str = DB_PATH) -> None:
    conn = get_connection(db_path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS products (...);
        CREATE TABLE IF NOT EXISTS customers (...);
        CREATE TABLE IF NOT EXISTS orders (...);
        CREATE TABLE IF NOT EXISTS order_items (...);
    """)
```

---

## Database Schema

Four tables, with referential integrity enforced via foreign keys:

```
products          customers
────────          ─────────
id (PK)           id (PK)
name              name
description       email (UNIQUE)
price ≥ 0         phone
stock_quantity ≥ 0 address
category

orders                    order_items
──────                    ───────────
id (PK)                   id (PK)
customer_id → customers   order_id → orders (CASCADE DELETE)
status                    product_id → products
created_at (ISO 8601)     quantity > 0
                          unit_price ≥ 0
```

`ON DELETE CASCADE` on `order_items.order_id` means deleting an order automatically removes all its line items.

---

## Tool Registration

Each service function maps 1:1 to an MCP tool via the `@mcp.tool()` decorator:

```python
# server.py
@mcp.tool()
def create_product(name: str, description: str = "", price: float = 0.0,
                   stock_quantity: int = 0, category: str = "") -> dict:
    """Create a new product in the catalog."""
    return product_service.create_product(
        name=name,
        description=description or None,
        price=price,
        stock_quantity=stock_quantity,
        category=category or None,
    )
```

The type annotations in the function signature become the tool's input schema — the MCP client uses them to know what arguments to pass.

---

## Request / Response Flow — Worked Examples

### 1. Creating a product

Client asks: *"Add a keyboard, 108 keys, $20, 5 in stock"*

Tool called: `create_product`

```json
// request arguments
{
  "name": "keyboard",
  "description": "108 keys",
  "price": 20.0,
  "stock_quantity": 5
}
```

Inside `product_service.create_product`:
1. Type checks pass (`name` is str, `price` is float, `stock_quantity` is int)
2. Value checks pass (price ≥ 0, stock ≥ 0, name not empty)
3. SQL insert runs, new id returned
4. `get_product(id)` called to return the full record

```json
// response
{
  "id": 3,
  "name": "keyboard",
  "description": "108 keys",
  "price": 20.0,
  "stock_quantity": 5,
  "category": null
}
```

---

### 2. Creating an order (with price snapshotting)

Tool called: `create_order`

```json
// request arguments
{
  "customer_id": 1,
  "items": [
    { "product_id": 3, "quantity": 2 }
  ]
}
```

Inside `order_service.create_order`:
1. Verifies customer id `1` exists in the database
2. For each item, looks up the product and **snapshots the current price**
3. Inserts the order row, then inserts order_items with the snapshotted `unit_price`
4. All inserts happen in a single transaction — either all succeed or none do

```json
// response
{
  "id": 1,
  "customer_id": 1,
  "status": "pending",
  "created_at": "2026-05-01T18:40:00+00:00",
  "items": [
    { "product_id": 3, "quantity": 2, "unit_price": 20.0 }
  ]
}
```

If the keyboard's price is later changed to $25, this order still shows `unit_price: 20.0` — the snapshot is permanent.

---

### 3. Validation and error responses

All errors come back as a plain dict with an `"error"` key — no exceptions are raised to the client.

```python
# Wrong type
product_service.get_product("abc")
# → {"error": "Invalid type for argument product_id: expected int"}

# Missing required field
product_service.create_product(name="", price=10.0, stock_quantity=1)
# → {"error": "Missing required field: name"}

# Negative value
product_service.create_product(name="Widget", price=-5.0, stock_quantity=1)
# → {"error": "price must be non-negative"}

# Not found
product_service.get_product(99999)
# → {"error": "Product with id 99999 not found"}

# Duplicate email
customer_service.create_customer(name="Bob", email="existing@example.com")
# → {"error": "Email already registered"}

# Invalid order status
order_service.update_order_status(order_id=1, status="unknown")
# → {"error": "Invalid status. Must be one of: cancelled, confirmed, delivered, pending, shipped"}
```

Validation runs in this order in every service function:
1. Type check → return error immediately if wrong type
2. Value check → return error if value is invalid (empty, negative, etc.)
3. Database operation → wrapped in `try/except sqlite3.Error`
4. Row existence check → return not-found error if `rowcount == 0`

---

## The 15 Tools at a Glance

### Products
| Tool | Required args | Optional args |
|---|---|---|
| `create_product` | `name` | `description`, `price`, `stock_quantity`, `category` |
| `get_product` | `product_id` | — |
| `list_products` | — | — |
| `update_product` | `product_id` | `name`, `description`, `price`, `stock_quantity`, `category` |
| `delete_product` | `product_id` | — |

### Customers
| Tool | Required args | Optional args |
|---|---|---|
| `create_customer` | `name`, `email` | `phone`, `address` |
| `get_customer` | `customer_id` | — |
| `list_customers` | — | — |
| `update_customer` | `customer_id` | `name`, `email`, `phone`, `address` |
| `delete_customer` | `customer_id` | — |

### Orders
| Tool | Required args | Optional args |
|---|---|---|
| `create_order` | `customer_id`, `items` | — |
| `get_order` | `order_id` | — |
| `list_orders` | — | — |
| `update_order_status` | `order_id`, `status` | — |
| `delete_order` | `order_id` | — |

Valid order statuses: `pending` → `confirmed` → `shipped` → `delivered` (or `cancelled` at any point)

---

## Example Conversation with an AI Client

```
User:  Add a product called "Wireless Mouse", price $35, stock 50, category electronics.

AI:    [calls create_product] → returns id 1

User:  Create a customer Alice with email alice@example.com.

AI:    [calls create_customer] → returns id 1

User:  Place an order for Alice with 2 Wireless Mice.

AI:    [calls create_order with customer_id=1, items=[{product_id:1, quantity:2}]]
       → returns order with status "pending", unit_price snapshotted at $35

User:  Mark the order as shipped.

AI:    [calls update_order_status with order_id=1, status="shipped"]
       → returns updated order

User:  Show me all orders.

AI:    [calls list_orders] → returns all orders with their items
```

The AI never writes SQL or reads files — it only calls tools and reasons over the structured responses.
