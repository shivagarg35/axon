from __future__ import annotations
import pytest
from framework.types import Request, Response


def make_request(method="GET", path="/", headers=None, body=b"", params=None):
    return Request(
        method=method,
        path=path,
        http_version="HTTP/1.1",
        headers=headers if headers is not None else {},
        body=body,
        params=params if params is not None else {},
    )


@pytest.fixture
async def async_handler_200():
    async def handler(req):
        return Response(200, "ok")
    return handler


def async_handler_raises(exc):
    async def handler(req):
        raise exc
    return handler
