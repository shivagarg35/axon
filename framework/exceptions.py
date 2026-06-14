# framework/exceptions.py
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field

class FrameworkException(Exception):
    """Base exception for all framework-related errors."""
    def __init__(self, status: int = 500, message: str = "Internal Server Error", details: dict | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.details = details or {}
        # Add unique error ID for tracking
        self.error_id = str(uuid.uuid4())
        self.timestamp = datetime.utcnow().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for JSON serialization."""
        return {
            "error_id": self.error_id,
            "timestamp": self.timestamp,
            "status": self.status,
            "error": self.__class__.__name__,
            "message": self.message,
            "details": self.details,
        }


class HTTPException(FrameworkException):
    """Represents an HTTP error with a status code."""
    def __init__(self, status: int, message: str = None, details: dict | None = None):
        message = message or self._default_message(status)
        super().__init__(status=status, message=message, details=details)

    def _default_message(self, status: int) -> str:
        defaults = {
            400: "Bad Request",
            401: "Unauthorized",
            403: "Forbidden",
            404: "Not Found",
            405: "Method Not Allowed",
            409: "Conflict",
            410: "Gone",
            415: "Unsupported Media Type",
            422: "Unprocessable Entity",
            429: "Too Many Requests",
            500: "Internal Server Error",
            503: "Service Unavailable",
            504: "Gateway Timeout",
            413: "Request Entity Too Large",
            414: "URI Too Long"
        }
        return defaults.get(status, "Error")


# -----------------------------
# Common HTTP exceptions
# -----------------------------
class BadRequest(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(400, message, details)


class Unauthorized(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(401, message, details)


class Forbidden(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(403, message, details)


class NotFound(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(404, message, details)


class MethodNotAllowed(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(405, message, details)


class Conflict(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(409, message, details)


class Gone(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(410, message, details)


class UnsupportedMediaType(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(415, message, details)


class UnprocessableEntity(HTTPException):
    def __init__(self, message: str = "Validation failed", details: dict | None = None):
        super().__init__(422, message, details)


class RequestEntityTooLarge(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(413, message, details)


class URITooLong(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(414, message, details)


class TooManyRequests(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(429, message, details)


class InternalServerError(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(500, message, details)


class ServiceUnavailable(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(503, message, details)


class GatewayTimeout(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(504, message, details)


# -----------------------------
# Additional HTTP exceptions
# -----------------------------
class NotAcceptable(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(406, message, details)


class RequestTimeout(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(408, message, details)


class PreconditionFailed(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(412, message, details)


class ExpectationFailed(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(417, message, details)


class NotImplemented(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(501, message, details)


class BadGateway(HTTPException):
    def __init__(self, message: str = None, details: dict | None = None):
        super().__init__(502, message, details)


# -----------------------------
# Validation / parameter errors
# -----------------------------
class ValidationError(UnprocessableEntity):
    def __init__(self, message: str = "Validation failed", details: dict | None = None):
        super().__init__(message, details)


class MissingParameter(BadRequest):
    def __init__(self, message: str = "Missing required parameter", details: dict | None = None):
        super().__init__(message, details)


class InvalidParameter(BadRequest):
    def __init__(self, message: str = "Invalid parameter value", details: dict | None = None):
        super().__init__(message, details)


@dataclass
class ValidationErrorDetail:
    """Structured validation error detail."""
    field: str
    value: Any
    message: str
    code: str = "invalid"


class DetailedValidationError(UnprocessableEntity):
    """Enhanced validation error with field-specific details."""
    def __init__(self, errors: List[ValidationErrorDetail], message: str = "Validation failed"):
        error_details = {
            "validation_errors": [
                {"field": e.field, "value": e.value, "message": e.message, "code": e.code}
                for e in errors
            ]
        }
        super().__init__(message, error_details)


# -----------------------------
# Resource / state exceptions
# -----------------------------
class ResourceLocked(HTTPException):
    def __init__(self, message: str = "Resource is locked", details: dict | None = None):
        super().__init__(423, message, details)


class DependencyError(HTTPException):
    def __init__(self, message: str = "Dependency failure", details: dict | None = None):
        super().__init__(424, message, details)


class RateLimited(TooManyRequests):
    def __init__(self, retry_after: Optional[int] = None, message: str = None, details: dict | None = None):
        details = details or {}
        if retry_after:
            details["retry_after"] = retry_after
        super().__init__(message, details)


class CircuitBreakerOpen(ServiceUnavailable):
    def __init__(self, service: str, message: str = None, details: dict | None = None):
        details = details or {}
        details["service"] = service
        message = message or f"Circuit breaker open for {service}"
        super().__init__(message, details)


# -----------------------------
# Authentication / authorization
# -----------------------------
class AuthenticationError(Unauthorized):
    def __init__(self, message: str = "Authentication failed", details: dict | None = None):
        super().__init__(message, details)


class TokenExpired(Unauthorized):
    def __init__(self, message: str = "Token expired", details: dict | None = None):
        super().__init__(message, details)


class InvalidToken(Unauthorized):
    def __init__(self, message: str = "Invalid token", details: dict | None = None):
        super().__init__(message, details)


class InsufficientPermissions(Forbidden):
    def __init__(self, required_permissions: List[str] = None, message: str = None, details: dict | None = None):
        details = details or {}
        if required_permissions:
            details["required_permissions"] = required_permissions
        message = message or "Insufficient permissions"
        super().__init__(message, details)


# -----------------------------
# Framework-specific exceptions
# -----------------------------
class MiddlewareError(FrameworkException):
    """Error occurred in middleware execution."""
    def __init__(self, middleware_name: str, original_error: Exception, message: str = None):
        details = {
            "middleware": middleware_name,
            "original_error": str(original_error),
            "original_error_type": type(original_error).__name__
        }
        message = message or f"Error in {middleware_name} middleware"
        super().__init__(500, message, details)


class RouteNotFound(NotFound):
    def __init__(self, method: str, path: str, message: str = None):
        details = {"method": method, "path": path}
        message = message or f"Route not found: {method} {path}"
        super().__init__(message, details)


class HandlerError(FrameworkException):
    """Error occurred in route handler execution."""
    def __init__(self, handler_name: str, original_error: Exception, message: str = None):
        details = {
            "handler": handler_name,
            "original_error": str(original_error),
            "original_error_type": type(original_error).__name__
        }
        message = message or f"Error in handler {handler_name}"
        super().__init__(500, message, details)


class ConfigurationError(FrameworkException):
    """Framework configuration error."""
    def __init__(self, config_key: str, message: str = None, details: dict | None = None):
        details = details or {}
        details["config_key"] = config_key
        message = message or f"Configuration error for {config_key}"
        super().__init__(500, message, details)


# -----------------------------
# Utility functions
# -----------------------------
def create_http_exception(status_code: int, message: str = None, details: dict = None) -> HTTPException:
    """Factory function to create HTTP exceptions by status code."""
    exception_map = {
        400: BadRequest, 401: Unauthorized, 403: Forbidden, 404: NotFound,
        405: MethodNotAllowed, 406: NotAcceptable, 408: RequestTimeout,
        409: Conflict, 410: Gone, 412: PreconditionFailed, 413: RequestEntityTooLarge,
        414: URITooLong, 415: UnsupportedMediaType, 417: ExpectationFailed,
        422: UnprocessableEntity, 423: ResourceLocked, 424: DependencyError,
        429: TooManyRequests, 500: InternalServerError, 501: NotImplemented,
        502: BadGateway, 503: ServiceUnavailable, 504: GatewayTimeout
    }

    exception_class = exception_map.get(status_code, HTTPException)
    if exception_class == HTTPException:
        return HTTPException(status_code, message, details)
    return exception_class(message, details)
