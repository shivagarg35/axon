import asyncio
import json
import pytest
from unittest.mock import MagicMock, patch

from conftest import make_request, async_handler_raises
from framework.middleware.error_middleware import error_middleware, _validate_request, _is_debug_mode
from framework.exceptions import NotFound, URITooLong, RequestEntityTooLarge
from framework.types import Response


async def test_happy_path_returns_response_unchanged():
    async def call_next(req):
        return Response(200, "ok")

    req = make_request()
    resp = await error_middleware(req, call_next)
    assert resp.status == 200


async def test_framework_exception_from_handler_status():
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(NotFound("item missing")))
    assert resp.status == 404


async def test_framework_exception_from_handler_body():
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(NotFound("item missing")))
    data = json.loads(resp.body)
    assert "error_id" in data
    assert data["message"] == "item missing"


async def test_framework_exception_from_handler_content_type_header():
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(NotFound("item missing")))
    assert resp.headers.get("Content-Type") == "application/json"


async def test_validate_request_path_exactly_2048_no_exception():
    req = make_request(path="/" + "a" * 2047)
    async def call_next(req):
        return Response(200, "ok")
    resp = await error_middleware(req, call_next)
    assert resp.status == 200


async def test_validate_request_path_2049_uri_too_long():
    req = make_request(path="/" + "a" * 2048)
    async def call_next(req):
        return Response(200, "ok")
    resp = await error_middleware(req, call_next)
    assert resp.status == 414


async def test_validate_request_body_exactly_10mb_no_exception():
    body = b"x" * (10 * 1024 * 1024)
    req = make_request(body=body)
    async def call_next(req):
        return Response(200, "ok")
    resp = await error_middleware(req, call_next)
    assert resp.status == 200


async def test_validate_request_body_over_10mb_too_large():
    body = b"x" * (10 * 1024 * 1024 + 1)
    req = make_request(body=body)
    async def call_next(req):
        return Response(200, "ok")
    resp = await error_middleware(req, call_next)
    assert resp.status == 413


async def test_timeout_error_returns_408():
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(asyncio.TimeoutError()))
    assert resp.status == 408


async def test_timeout_error_body_contains_timeout_error():
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(asyncio.TimeoutError()))
    data = json.loads(resp.body)
    assert "timeout_error" in data["details"]


async def test_cancelled_error_reraises():
    req = make_request()
    with pytest.raises(asyncio.CancelledError):
        await error_middleware(req, async_handler_raises(asyncio.CancelledError()))


async def test_unexpected_exception_returns_500():
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(RuntimeError("boom")))
    assert resp.status == 500


async def test_unexpected_exception_body_error_type():
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(RuntimeError("boom")))
    data = json.loads(resp.body)
    assert data["error"] == "HandlerError"


async def test_unexpected_exception_body_original_error():
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(RuntimeError("boom")))
    data = json.loads(resp.body)
    assert data["details"]["original_error"] == "boom"


async def test_unexpected_exception_body_message():
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(RuntimeError("boom")))
    data = json.loads(resp.body)
    assert data["message"] == "Unexpected error occurred"


async def test_debug_mode_traceback_present(monkeypatch):
    monkeypatch.setenv("DEBUG", "true")
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(RuntimeError("boom")))
    data = json.loads(resp.body)
    assert "traceback" in data["details"]


async def test_debug_mode_traceback_absent_without_env(monkeypatch):
    monkeypatch.delenv("DEBUG", raising=False)
    req = make_request()
    resp = await error_middleware(req, async_handler_raises(RuntimeError("boom")))
    data = json.loads(resp.body)
    assert "traceback" not in data["details"]


async def test_logger_called_on_exception():
    mock_logger = MagicMock()
    with patch("framework.middleware.error_middleware.logger", mock_logger):
        exc = NotFound("item missing")
        req = make_request()
        await error_middleware(req, async_handler_raises(exc))
        mock_logger.error.assert_called_once()
        call_arg = mock_logger.error.call_args[0][0]
        assert exc.error_id in call_arg


def test_validate_request_valid_path_and_empty_body():
    req = make_request(path="/", body=b"")
    _validate_request(req)


def test_validate_request_path_exactly_2048_no_raise():
    req = make_request(path="a" * 2048)
    _validate_request(req)


def test_validate_request_path_2049_raises_uri_too_long():
    req = make_request(path="a" * 2049)
    with pytest.raises(URITooLong):
        _validate_request(req)


def test_validate_request_body_exactly_10mb_no_raise():
    req = make_request(body=b"x" * (10 * 1024 * 1024))
    _validate_request(req)


def test_validate_request_body_over_10mb_raises_entity_too_large():
    req = make_request(body=b"x" * (10 * 1024 * 1024 + 1))
    with pytest.raises(RequestEntityTooLarge):
        _validate_request(req)


def test_is_debug_mode_no_env(monkeypatch):
    monkeypatch.delenv("DEBUG", raising=False)
    assert _is_debug_mode() is False


def test_is_debug_mode_true(monkeypatch):
    monkeypatch.setenv("DEBUG", "true")
    assert _is_debug_mode() is True


def test_is_debug_mode_1(monkeypatch):
    monkeypatch.setenv("DEBUG", "1")
    assert _is_debug_mode() is True


def test_is_debug_mode_yes(monkeypatch):
    monkeypatch.setenv("DEBUG", "yes")
    assert _is_debug_mode() is True


def test_is_debug_mode_false(monkeypatch):
    monkeypatch.setenv("DEBUG", "false")
    assert _is_debug_mode() is False


def test_is_debug_mode_0(monkeypatch):
    monkeypatch.setenv("DEBUG", "0")
    assert _is_debug_mode() is False
