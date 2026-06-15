import asyncio
import signal
import pytest
import socket as socket_module

from server import SimpleHTTPServer
from framework.router import Router
from framework.middleware.middleware import AppMiddleware
from framework.types import Response


async def _run_server_loop(server):
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda s=sig: asyncio.create_task(server.shutdown(s)))
    loop.add_reader(server.sock.fileno(), lambda: server._schedule_accept(loop))
    await server._shutdown.wait()


@pytest.fixture
async def running_server():
    router = Router()

    @router.get("/health")
    async def health(req):
        return Response(200, {"status": "ok"})

    @router.get("/echo/:msg<str>")
    async def echo(req):
        return Response(200, req.params["msg"])

    mw = AppMiddleware()
    server = SimpleHTTPServer("127.0.0.1", 0, router, mw)

    server.sock.close()
    s = socket_module.socket(socket_module.AF_INET, socket_module.SOCK_STREAM)
    s.setsockopt(socket_module.SOL_SOCKET, socket_module.SO_REUSEADDR, 1)
    s.setblocking(False)
    s.bind(("127.0.0.1", 0))
    s.listen(100)
    server.sock = s
    port = s.getsockname()[1]

    server._shutdown = asyncio.Event()

    task = asyncio.create_task(_run_server_loop(server))

    await asyncio.sleep(0.05)

    yield server, port

    await server.shutdown(signal.SIGTERM)
    task.cancel()
    try:
        await task
    except (asyncio.CancelledError, Exception):
        pass


async def send_raw(port, data: bytes) -> bytes:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(data)
    await writer.drain()
    response = await reader.read(4096)
    writer.close()
    await writer.wait_closed()
    return response


def parse_response(raw: bytes):
    header_part, _, body = raw.partition(b"\r\n\r\n")
    status_line = header_part.split(b"\r\n")[0].decode()
    status_code = int(status_line.split()[1])
    return status_code, body


async def test_health_returns_200(running_server):
    server, port = running_server
    raw = await send_raw(port, b"GET /health HTTP/1.1\r\nHost: localhost\r\n\r\n")
    status, body = parse_response(raw)
    assert status == 200
    assert b"ok" in body


async def test_echo_returns_param(running_server):
    server, port = running_server
    raw = await send_raw(port, b"GET /echo/hello HTTP/1.1\r\nHost: localhost\r\n\r\n")
    status, body = parse_response(raw)
    assert status == 200
    assert body == b"hello"


async def test_nonexistent_returns_404(running_server):
    server, port = running_server
    raw = await send_raw(port, b"GET /nonexistent HTTP/1.1\r\nHost: localhost\r\n\r\n")
    status, body = parse_response(raw)
    assert status == 404


async def test_malformed_request_returns_400(running_server):
    server, port = running_server
    raw = await send_raw(port, b"GET /health HTTP/1.1\r\nHost: localhost")
    status, body = parse_response(raw)
    assert status == 400


async def test_query_string_stripped(running_server):
    server, port = running_server
    raw = await send_raw(port, b"GET /health?foo=bar HTTP/1.1\r\nHost: localhost\r\n\r\n")
    status, body = parse_response(raw)
    assert status == 200


async def test_empty_body_handled(running_server):
    server, port = running_server
    raw = await send_raw(port, b"GET /health HTTP/1.1\r\nHost: localhost\r\n\r\n")
    status, body = parse_response(raw)
    assert status == 200


async def test_shutdown_sets_event(running_server):
    server, port = running_server
    await server.shutdown(signal.SIGTERM)
    assert server._shutdown.is_set()
    assert server._is_shutting_down is True


async def test_concurrent_connections(running_server):
    server, port = running_server
    results = await asyncio.gather(
        send_raw(port, b"GET /health HTTP/1.1\r\nHost: localhost\r\n\r\n"),
        send_raw(port, b"GET /health HTTP/1.1\r\nHost: localhost\r\n\r\n"),
    )
    for raw in results:
        status, body = parse_response(raw)
        assert status == 200
