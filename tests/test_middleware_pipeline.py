import pytest
from conftest import make_request
from framework.middleware.middleware import AppMiddleware
from framework.types import Request, Response

pytestmark = pytest.mark.asyncio


async def test_empty_stack_returns_handler_response():
    mw = AppMiddleware()
    async def handler(req: Request) -> Response:
        return Response(200, "direct")
    pipeline = mw.build(handler)
    req = make_request()
    resp = await pipeline(req)
    assert resp.status == 200
    assert resp.body == b"direct"


async def test_single_middleware_wraps_response():
    mw = AppMiddleware()
    async def prepend_mw(req: Request, call_next) -> Response:
        resp = await call_next(req)
        original = resp.body.decode()
        resp.body = ("mw:" + original).encode()
        return resp
    mw.add(prepend_mw)
    async def handler(req: Request) -> Response:
        return Response(200, "hello")
    pipeline = mw.build(handler)
    req = make_request()
    resp = await pipeline(req)
    assert resp.body == b"mw:hello"


async def test_single_middleware_before_and_after_run():
    mw = AppMiddleware()
    calls = []
    async def tracking_mw(req: Request, call_next) -> Response:
        calls.append("before")
        resp = await call_next(req)
        calls.append("after")
        return resp
    mw.add(tracking_mw)
    async def handler(req: Request) -> Response:
        calls.append("handler")
        return Response(200, "ok")
    pipeline = mw.build(handler)
    await pipeline(make_request())
    assert calls == ["before", "handler", "after"]


async def test_multiple_middleware_call_order():
    mw = AppMiddleware()
    order = []
    async def mw_a(req: Request, call_next) -> Response:
        order.append("mw_a_before")
        resp = await call_next(req)
        order.append("mw_a_after")
        return resp
    async def mw_b(req: Request, call_next) -> Response:
        order.append("mw_b_before")
        resp = await call_next(req)
        order.append("mw_b_after")
        return resp
    mw.add(mw_a)
    mw.add(mw_b)
    async def handler(req: Request) -> Response:
        order.append("handler")
        return Response(200, "ok")
    pipeline = mw.build(handler)
    await pipeline(make_request())
    assert order == ["mw_a_before", "mw_b_before", "handler", "mw_b_after", "mw_a_after"]


async def test_closure_correctness_same_middleware_twice():
    mw = AppMiddleware()
    calls = []
    async def tracking_mw(req: Request, call_next) -> Response:
        calls.append("before")
        resp = await call_next(req)
        calls.append("after")
        return resp
    mw.add(tracking_mw)
    mw.add(tracking_mw)
    async def handler(req: Request) -> Response:
        calls.append("handler")
        return Response(200, "ok")
    pipeline = mw.build(handler)
    await pipeline(make_request())
    assert calls == ["before", "before", "handler", "after", "after"]


async def test_response_passthrough():
    mw = AppMiddleware()
    async def noop_mw(req: Request, call_next) -> Response:
        return await call_next(req)
    mw.add(noop_mw)
    async def handler(req: Request) -> Response:
        return Response(201, {"key": "val"})
    pipeline = mw.build(handler)
    resp = await pipeline(make_request())
    assert resp.status == 201
    import json
    assert json.loads(resp.body) == {"key": "val"}


async def test_middleware_short_circuits():
    mw = AppMiddleware()
    handler_called = []
    async def blocking_mw(req: Request, call_next) -> Response:
        return Response(403, "blocked")
    mw.add(blocking_mw)
    async def handler(req: Request) -> Response:
        handler_called.append(True)
        return Response(200, "ok")
    pipeline = mw.build(handler)
    resp = await pipeline(make_request())
    assert resp.status == 403
    assert resp.body == b"blocked"
    assert handler_called == []
