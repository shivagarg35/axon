from framework.types import Handler, Request, Response


async def logging_middleware(req: Request, call_next: Handler) -> Response:
    # assume there's a global logger queue
    from framework.logger import log_queue
    import time
    start = time.time()
    resp = await call_next(req)
    duration = (time.time() - start) * 1000
    log_queue.put_nowait(f"{req.method} {req.path} -> {resp.status} {duration:.2f}ms")
    return resp