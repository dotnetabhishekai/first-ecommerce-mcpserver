"""
MCP Server entry point for the ecommerce MCP server.
Registers all product, customer, and order tools and starts the server.
"""

from mcp.server.fastmcp import FastMCP
import database
import product_service
import customer_service
import order_service

mcp = FastMCP("ecommerce-mcp-server")


# ---------------------------------------------------------------------------
# Product tools
# ---------------------------------------------------------------------------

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


@mcp.tool()
def get_product(product_id: int) -> dict:
    """Retrieve a product by its id."""
    return product_service.get_product(product_id)


@mcp.tool()
def list_products() -> list:
    """List all products in the catalog."""
    return product_service.list_products()


@mcp.tool()
def update_product(product_id: int, name: str = None, description: str = None,
                   price: float = None, stock_quantity: int = None,
                   category: str = None) -> dict:
    """Update one or more fields of an existing product."""
    fields = {k: v for k, v in {
        "name": name,
        "description": description,
        "price": price,
        "stock_quantity": stock_quantity,
        "category": category,
    }.items() if v is not None}
    return product_service.update_product(product_id, **fields)


@mcp.tool()
def delete_product(product_id: int) -> dict:
    """Delete a product by its id."""
    return product_service.delete_product(product_id)


# ---------------------------------------------------------------------------
# Customer tools
# ---------------------------------------------------------------------------

@mcp.tool()
def create_customer(name: str, email: str, phone: str = None,
                    address: str = None) -> dict:
    """Create a new customer."""
    return customer_service.create_customer(
        name=name,
        email=email,
        phone=phone or None,
        address=address or None,
    )


@mcp.tool()
def get_customer(customer_id: int) -> dict:
    """Retrieve a customer by their id."""
    return customer_service.get_customer(customer_id)


@mcp.tool()
def list_customers() -> list:
    """List all customers."""
    return customer_service.list_customers()


@mcp.tool()
def update_customer(customer_id: int, name: str = None, email: str = None,
                    phone: str = None, address: str = None) -> dict:
    """Update one or more fields of an existing customer."""
    fields = {k: v for k, v in {
        "name": name,
        "email": email,
        "phone": phone,
        "address": address,
    }.items() if v is not None}
    return customer_service.update_customer(customer_id, **fields)


@mcp.tool()
def delete_customer(customer_id: int) -> dict:
    """Delete a customer by their id."""
    return customer_service.delete_customer(customer_id)


# ---------------------------------------------------------------------------
# Order tools
# ---------------------------------------------------------------------------

@mcp.tool()
def create_order(customer_id: int, items: list) -> dict:
    """Create a new order for a customer with a list of items (each with product_id and quantity)."""
    return order_service.create_order(customer_id=customer_id, items=items)


@mcp.tool()
def get_order(order_id: int) -> dict:
    """Retrieve an order by its id, including all order items."""
    return order_service.get_order(order_id)


@mcp.tool()
def list_orders() -> list:
    """List all orders, each including their items."""
    return order_service.list_orders()


@mcp.tool()
def update_order_status(order_id: int, status: str) -> dict:
    """Update the status of an existing order. Valid statuses: pending, confirmed, shipped, delivered, cancelled."""
    return order_service.update_order_status(order_id=order_id, status=status)


@mcp.tool()
def delete_order(order_id: int) -> dict:
    """Delete an order and all its associated items by order id."""
    return order_service.delete_order(order_id)


# ---------------------------------------------------------------------------
# Server startup
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    database.init_schema()
    mcp.run()
