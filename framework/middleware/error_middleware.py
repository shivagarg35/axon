import traceback
import asyncio
from typing import Optional
from framework.logger import logger
from framework.exceptions import FrameworkException
from framework.types import Handler, Request, Response
from framework.exceptions import HandlerError, RequestTimeout


async def error_middleware(req: Request, call_next: Handler) -> Response:
    try:
        _validate_request(req)
    except FrameworkException as exc:
        _log_exception(exc, req)
        return Response(
            status=exc.status,
            headers={"Content-Type": "application/json"},
            body=exc.to_dict()
        )

    try:
        return await call_next(req)
    except FrameworkException as exc:
        # Log framework exceptions
        _log_exception(exc, req)

        # Use the built-in to_dict method for consistent formatting
        payload = exc.to_dict()

        return Response(
            status=exc.status,
            headers={"Content-Type": "application/json"},
            body=payload
        )
    except asyncio.CancelledError:
        # Handle cancellation gracefully
        raise
    except asyncio.TimeoutError as exc:
        # Handle timeout errors
        error = RequestTimeout("Request timed out", {"timeout_error": str(exc)})
        _log_exception(error, req)
        return Response(
            status=error.status,
            headers={"Content-Type": "application/json"},
            body=error.to_dict()
        )
    except Exception as exc:
        # Wrap unexpected exceptions
        handler_error = HandlerError(
            handler_name=getattr(call_next, '__name__', 'unknown'),
            original_error=exc,
            message="Unexpected error occurred"
        )

        # Add traceback in development mode
        if _is_debug_mode():
            handler_error.details["traceback"] = traceback.format_exc()

        _log_exception(handler_error, req, exc)

        return Response(
            status=handler_error.status,
            headers={"Content-Type": "application/json"},
            body=handler_error.to_dict()
        )


def _log_exception(exc: FrameworkException, req: Request, original_exc: Optional[Exception] = None):
    """Log exception with request context."""
    
    log_entry = (
        f"ERROR [{exc.error_id}] {req.method} {req.path} -> "
        f"{exc.status} {exc.__class__.__name__}: {exc.message}"
    )
    
    # Add original exception info if available
    if original_exc:
        log_entry += f" (Original: {type(original_exc).__name__}: {str(original_exc)})"
    
    logger.error(log_entry)        


def _is_debug_mode() -> bool:
    """Check if we're in debug mode."""
    import os
    return os.environ.get('DEBUG', '').lower() in ('true', '1', 'yes')


def _validate_request(req: Request):
    """Basic request validation."""
    from framework.exceptions import RequestEntityTooLarge, URITooLong
    
    # Check URI length
    if len(req.path) > 2048:  # Common URI length limit
        raise URITooLong("Request URI too long")
    
    # Check request body size (if implemented)
    max_body_size = 10 * 1024 * 1024  # 10MB default
    if len(req.body) > max_body_size:
        raise RequestEntityTooLarge(f"Request body too large (max: {max_body_size} bytes)")
