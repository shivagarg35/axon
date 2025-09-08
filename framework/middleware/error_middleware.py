# Built-in middleware examples
import traceback
from framework.exceptions import FrameworkException
from framework.types import Handler, Request, Response


async def error_middleware(req: Request, call_next: Handler) -> Response:
    try:
        return await call_next(req)
    except FrameworkException as exc:
        payload = {
            "status": exc.status,
            "error": exc.__class__.__name__,
            "message": exc.message,
            "details": exc.details,
        }
        return Response(
            status=exc.status,
            headers={"Content-Type": "application/json"},
            body=payload
        )
    except Exception as exc:
        payload = {
            "status": 500,
            "error": "InternalServerError",
            "message": str(exc),
            "details": {"traceback": traceback.format_exc()},
        }
        return Response(
            status=500,
            headers={"Content-Type": "application/json"},
            body=payload
        )