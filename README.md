# Ecommerce MCP Server

A Python MCP server exposing e-commerce CRUD operations (Products, Customers, Orders) backed by SQLite.

## Prerequisites

- Python 3.10+
- pip

## Setup

```bash
pip install -r requirements.txt
```

This installs:
- `mcp==1.9.4` — MCP Python SDK
- `hypothesis==6.135.0` — property-based testing
- `pytest==8.3.5` — test runner

## Running the Server

The server uses **stdio transport**, meaning an MCP client launches it as a subprocess and communicates over stdin/stdout.

```bash
python server.py
```

On startup the server will:
1. Initialize the SQLite schema in `ecommerce.db` (creates tables if they don't exist)
2. Register all 15 tools
3. Begin listening for MCP messages over stdio

> The database file `ecommerce.db` is created in the working directory on first run and persists across restarts.

## Connecting via an MCP Client

### Claude Desktop

Claude Desktop can connect to local MCP servers via its config file.

**1. Find the config file**

| OS | Path |
|---|---|
| Windows | `%APPDATA%\Claude\claude_desktop_config.json` |
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |

**2. Add the server entry**

Open the config file and add the `ecommerce` server under `mcpServers`. Use the full absolute path to `server.py`:

```json
{
  "mcpServers": {
    "ecommerce": {
      "command": "python",
      "args": ["C:/path/to/project/server.py"]
    }
  }
}
```

Replace `C:/path/to/project/server.py` with the actual absolute path on your machine. On macOS/Linux use a forward-slash path, e.g. `/home/user/project/server.py`.

**3. Restart Claude Desktop**

Fully quit and relaunch Claude Desktop. The ecommerce tools will appear in the tools panel (hammer icon).

**4. Test it in chat**

You can now ask Claude to use the tools directly in conversation:

```
Create a product called "Wireless Mouse" with price 29.99 and stock_quantity 100.
```

```
List all products.
```

```
Create a customer named "Alice" with email alice@example.com, then create an order for her with the product you just created.
```

Claude will call the MCP tools automatically and show you the results.

> The `ecommerce.db` file is created in the same directory as `server.py` on first use.

### Kiro / VS Code (MCP config)

Add the server to your `.kiro/settings/mcp.json`:

```json
{
  "mcpServers": {
    "ecommerce": {
      "command": "python",
      "args": ["server.py"],
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

Adjust the path in `args` if running from a different working directory, e.g. `["C:/path/to/project/server.py"]`.

### MCP Inspector (manual testing)

The [MCP Inspector](https://github.com/modelcontextprotocol/inspector) lets you call tools interactively:

```bash
npx @modelcontextprotocol/inspector python server.py
```

Then open the Inspector UI in your browser to browse and invoke tools.

## Available Tools

### Products
| Tool | Description |
|---|---|
| `create_product` | Create a product (`name`, `price`, `stock_quantity`, optional `description`, `category`) |
| `get_product` | Get a product by `product_id` |
| `list_products` | List all products |
| `update_product` | Update any subset of product fields by `product_id` |
| `delete_product` | Delete a product by `product_id` |

### Customers
| Tool | Description |
|---|---|
| `create_customer` | Create a customer (`name`, `email`, optional `phone`, `address`) |
| `get_customer` | Get a customer by `customer_id` |
| `list_customers` | List all customers |
| `update_customer` | Update any subset of customer fields by `customer_id` |
| `delete_customer` | Delete a customer by `customer_id` |

### Orders
| Tool | Description |
|---|---|
| `create_order` | Create an order (`customer_id`, `items` list of `{product_id, quantity}`) |
| `get_order` | Get an order by `order_id` (includes items) |
| `list_orders` | List all orders (each includes items) |
| `update_order_status` | Update order status (`pending`, `confirmed`, `shipped`, `delivered`, `cancelled`) |
| `delete_order` | Delete an order and its items by `order_id` |

## Running Tests

All tests use an in-memory SQLite database — no file is created or modified.

```bash
# Run all tests
python -m pytest tests/ -v

# Run only validation / property-based tests
python -m pytest tests/test_validation.py -v

# Run with a specific number of hypothesis examples
python -m pytest tests/ -v --hypothesis-seed=0
```

### Test Coverage

`tests/test_validation.py` covers two correctness properties:

- **Property 14** — every tool result (success and error paths) is JSON-serializable
- **Property 15** — passing a wrong-type argument to any tool returns `{"error": "Invalid type for argument <name>: expected <type>"}`

Each property test runs 50–100 randomly generated examples via `hypothesis`.

## Error Responses

All errors are returned as structured dicts — exceptions are never propagated to the MCP client.

| Situation | Response |
|---|---|
| Missing required field | `{"error": "Missing required field: <field>"}` |
| Negative price / stock | `{"error": "price must be non-negative"}` |
| Entity not found | `{"error": "<Entity> with id <n> not found"}` |
| Duplicate email | `{"error": "Email already registered"}` |
| Invalid order status | `{"error": "Invalid status. Must be one of: cancelled, confirmed, delivered, pending, shipped"}` |
| Wrong argument type | `{"error": "Invalid type for argument <name>: expected <type>"}` |
| Unexpected DB error | `{"error": "Database error: <sqlite message>"}` |
