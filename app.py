from framework.middleware.error_middleware import error_middleware
from framework.middleware.logging_middleware import logging_middleware
from framework.router import Router
from framework.middleware.middleware import AppMiddleware
from framework.logger import logger
from framework.types import Request, Response
from user import user_router
from product import product_router
from server import SimpleHTTPServer, HOST, PORT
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


async def main():
    print(f"⚡ Axon running on http://{HOST}:{PORT}", flush=True)
    server = SimpleHTTPServer(HOST, PORT, router, middleware)
    await server.start()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    finally:
        logger.stop()


