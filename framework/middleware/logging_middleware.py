from framework.types import Handler, Request, Response
from framework.logger import logger


async def logging_middleware(req: Request, call_next: Handler) -> Response:
    # assume there's a global logger queue
    import time
    start = time.time()
    resp = await call_next(req)
    duration = (time.time() - start) * 1000
    logger.info(f"{req.method} {req.path} -> {resp.status} {duration:.2f}ms")
    return resp