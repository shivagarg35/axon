# Axon — Async HTTP Framework from Scratch

A lightweight, production-inspired async HTTP/1.1 framework built entirely from raw Python sockets — no third-party dependencies. Built to understand how frameworks like FastAPI and Sanic work under the hood.

---

## Why I Built This

Most Python web frameworks are black boxes. I wanted to understand what actually happens between a TCP connection landing and a response going back — routing, middleware, error handling, logging, graceful shutdown. So I built it all from scratch.

---

## Features

- **Async TCP server** — built on `asyncio` and raw `socket`, event-driven accept loop
- **Trie-based router** — O(log n) path matching with typed dynamic segments (`:id<int>`, `:slug<str>`)
- **Composable middleware pipeline** — works like Express/Django: wrap handlers in any order
- **Non-blocking logger** — background thread with a queue, JSON-structured output, pluggable external handlers (ELK, Sentry, etc.)
- **Rich exception hierarchy** — 30+ typed HTTP exceptions (`RateLimited`, `CircuitBreakerOpen`, `TokenExpired`, etc.) with unique error IDs and timestamps
- **Graceful shutdown** — SIGINT/SIGTERM handling, drains in-flight requests before exit
- **Zero dependencies** — Python 3.10+ standard library only

---

## Quick Start

```bash
# Python 3.10+ required, no pip installs needed
python app.py
```

```bash
# Test it
curl http://localhost:8082/health
curl http://localhost:8082/users/items/42
curl http://localhost:8082/products/7
```

---

## Project Structure

```
python_framework/
├── framework/
│   ├── router.py          # Trie-based HTTP router with typed path params
│   ├── types.py           # Request / Response dataclasses
│   ├── exceptions.py      # Full HTTP exception hierarchy (30+ types)
│   ├── logger.py          # Non-blocking threaded JSON logger
│   └── middleware/
│       ├── middleware.py         # Middleware pipeline builder
│       ├── logging_middleware.py # Request/response timing logger
│       └── error_middleware.py   # Centralized error handler + request validation
├── server.py              # Raw asyncio TCP server
├── app.py                 # App entry point — wires router + middleware
├── user.py                # Example: /users routes
└── product.py             # Example: /products routes
```

---

## How It Works

### 1. TCP Server (`server.py`)

Built on `asyncio` with a non-blocking socket. The event loop calls `_schedule_accept` whenever a connection is ready — no blocking `accept()` calls. Each connection spawns a coroutine task; the server tracks all active tasks for graceful shutdown.

```python
loop.add_reader(self.sock.fileno(), lambda: self._schedule_accept(loop))
```

HTTP parsing is done manually — reads raw bytes, splits headers from body on `\r\n\r\n`, parses the request line and headers.

### 2. Trie Router (`framework/router.py`)

Routes are stored in a trie for efficient prefix matching. Dynamic segments are stored under the `:` key with type metadata:

```
GET /users/items/:id<int>
        users → items → : (param_name="id", param_type=int)
```

Type coercion happens at match time — if `:id<int>` receives `"abc"`, it returns `400 Bad Request` immediately.

```python
@router.get('/items/:id<int>')
async def get_item(req: Request) -> Response:
    item_id = req.params['id']  # already an int, coerced at route match time
    ...
```

Sub-routers mount cleanly with deep trie merging (no shared node references):

```python
router.include_router(user_router)    # mounts /users/*
router.include_router(product_router) # mounts /products/*
```

### 3. Middleware Pipeline (`framework/middleware/`)

Middleware wraps handlers in a chain — each layer calls `call_next` to continue, or returns early to short-circuit:

```python
middleware.add(error_middleware)    # outermost: catches all exceptions
middleware.add(logging_middleware)  # logs method, path, status, duration
```

Adding new middleware is one line. The pipeline is built in reverse so the first-added middleware is the outermost wrapper.

### 4. Non-Blocking Logger (`framework/logger.py`)

Log calls never block request handling. Messages go into a `queue.Queue`; a daemon thread drains it and writes to stdout or a file. Supports pluggable external handlers:

```python
logger.set_external_handler(lambda entry: send_to_elk(entry))
logger.info("Request processed", context={"user_id": 42})
# Output: {"timestamp": "2024-01-15T10:30:00", "level": "INFO", "message": "...", "user_id": 42}
```

### 5. Exception Hierarchy (`framework/exceptions.py`)

Every error carries a unique `error_id` (UUID) and `timestamp` for tracing. Common distributed-systems patterns are first-class:

```python
raise RateLimited(retry_after=60)
raise CircuitBreakerOpen(service="payments")
raise InsufficientPermissions(required_permissions=["admin:write"])
raise DetailedValidationError([
    ValidationErrorDetail(field="email", value="bad", message="Invalid format")
])
```

All exceptions serialize cleanly to JSON via `.to_dict()`.

---

## Configuration

Set via environment variables:

| Variable       | Default       | Description                              |
|----------------|---------------|------------------------------------------|
| `APP_HOST`     | `127.0.0.1`   | Bind address                             |
| `APP_PORT`     | `8082`        | Bind port                                |
| `APP_LOG_FILE` | *(stdout)*    | Log file path (optional)                 |
| `DEBUG`        | `false`       | Include tracebacks in 500 responses      |

---

## Adding a Route

```python
from framework.router import Router
from framework.types import Request, Response

my_router = Router(prefix="/orders")

@my_router.get("/:order_id<int>")
async def get_order(req: Request) -> Response:
    return Response(200, {"order_id": req.params["order_id"]})
```

Then in `app.py`:
```python
router.include_router(my_router)
```

---

## Requirements

- Python 3.10+
- No external dependencies
