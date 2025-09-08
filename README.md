# Minimal Python async HTTP application server built from scratch.
# Features:
# - asyncio-based TCP HTTP/1.1 server
# - simple Router with path params
# - middleware pipeline (logging, error handling)
# - background logger thread (non-blocking writes)
# - graceful shutdown, signals
# - config via environment variables
# - example endpoints: /health, /metrics, /items/{id}
# Requirements: Python 3.10+
# Run: python server.py