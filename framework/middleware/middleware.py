import json
import traceback
from typing import List

from framework.exceptions import FrameworkException
from framework.types import Handler, MiddlewareCallable, Request, Response

class AppMiddleware:
    def __init__(self):
        self._stack: List[MiddlewareCallable] = []

    def add(self, mw: MiddlewareCallable):
        self._stack.append(mw)

    def build(self, final_handler: Handler) -> Handler:
        handler = final_handler
        # wrap in reverse order
        for mw in reversed(self._stack):
            current = handler
            async def make(mw=mw, current=current):
                async def wrapped(req: Request) -> Response:
                    return await mw(req, current)
                return wrapped
            handler = awaitable_wrapper(mw, current)
        return handler

# helper to create closure properly
def awaitable_wrapper(mw, current):
    async def wrapped(req: Request) -> Response:
        return await mw(req, current)
    return wrapped



