import json
from framework.middleware.error_middleware import error_middleware
from framework.middleware.logging_middleware import logging_middleware
from framework.router import Router
from framework.middleware.middleware import AppMiddleware
from framework.logger import LoggerThread, log_queue
from framework.types import Request, Response
from user import user_router
from product import product_router
from server import SimpleHTTPServer, HOST, PORT, LOG_FILE
import asyncio




router = Router()


@router.get('/health')
async def health(req: Request) -> Response:
    return Response(status=200, headers={"content-type":"application/json"}, body={"status":"ok"})


router.include_router(user_router)
router.include_router(product_router)

# build middleware pipeline
middleware = AppMiddleware()
middleware.add(error_middleware)
middleware.add(logging_middleware)

logger_thread = LoggerThread(filename=LOG_FILE)

async def main():
    logger_thread.start()
    server = SimpleHTTPServer(HOST, PORT, router, middleware)
    await server.start()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    finally:
        logger_thread.stop()

