import pytest
import re
from unittest.mock import patch, MagicMock
from conftest import make_request
from framework.middleware.logging_middleware import logging_middleware
from framework.types import Request, Response

pytestmark = pytest.mark.asyncio


async def test_log_format_get_200():
    with patch("framework.middleware.logging_middleware.logger") as mock_log:
        async def handler(req: Request) -> Response:
            return Response(200, "ok")
        req = make_request(method="GET", path="/foo")
        await logging_middleware(req, handler)
        args, _ = mock_log.info.call_args
        msg = args[0]
        assert "GET /foo -> 200" in msg
        assert "ms" in msg


async def test_log_format_post_404():
    with patch("framework.middleware.logging_middleware.logger") as mock_log:
        async def handler(req: Request) -> Response:
            return Response(404, "not found")
        req = make_request(method="POST", path="/bar")
        await logging_middleware(req, handler)
        args, _ = mock_log.info.call_args
        msg = args[0]
        assert "POST /bar -> 404" in msg


async def test_duration_is_non_negative():
    with patch("framework.middleware.logging_middleware.logger") as mock_log:
        async def handler(req: Request) -> Response:
            return Response(200, "ok")
        req = make_request()
        await logging_middleware(req, handler)
        args, _ = mock_log.info.call_args
        msg = args[0]
        match = re.search(r"([\d.]+)ms", msg)
        assert match is not None
        duration = float(match.group(1))
        assert duration >= 0.0


async def test_response_passthrough():
    with patch("framework.middleware.logging_middleware.logger"):
        async def handler(req: Request) -> Response:
            return Response(201, {"data": "x"})
        req = make_request()
        resp = await logging_middleware(req, handler)
        assert resp.status == 201
        import json
        assert json.loads(resp.body) == {"data": "x"}


async def test_logger_called_exactly_once():
    with patch("framework.middleware.logging_middleware.logger") as mock_log:
        async def handler(req: Request) -> Response:
            return Response(200, "ok")
        req = make_request()
        await logging_middleware(req, handler)
        assert mock_log.info.call_count == 1
