# framework/exceptions.py

class FrameworkException(Exception):
    """Base exception for all framework-related errors."""
    def __init__(self, status: int = 500, message: str = "Internal Server Error", details: dict | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.details = details or {}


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
            504: "Gateway Timeout"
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


# -----------------------------
# Resource / state exceptions
# -----------------------------
class ResourceLocked(HTTPException):
    def __init__(self, message: str = "Resource is locked", details: dict | None = None):
        super().__init__(423, message, details)


class DependencyError(HTTPException):
    def __init__(self, message: str = "Dependency failure", details: dict | None = None):
        super().__init__(424, message, details)


# -----------------------------
# Authentication / authorization
# -----------------------------
class AuthenticationError(Unauthorized):
    def __init__(self, message: str = "Authentication failed", details: dict | None = None):
        super().__init__(message, details)


class TokenExpired(Unauthorized):
    def __init__(self, message: str = "Token expired", details: dict | None = None):
        super().__init__(message, details)
