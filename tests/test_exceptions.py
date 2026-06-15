import uuid
import pytest
from framework.exceptions import (
    FrameworkException, HTTPException, BadRequest, Unauthorized, Forbidden,
    NotFound, MethodNotAllowed, Conflict, Gone, UnsupportedMediaType,
    UnprocessableEntity, RequestEntityTooLarge, URITooLong, TooManyRequests,
    InternalServerError, ServiceUnavailable, GatewayTimeout, ValidationError,
    MissingParameter, InvalidParameter, ValidationErrorDetail,
    DetailedValidationError, ResourceLocked, DependencyError, RateLimited,
    CircuitBreakerOpen, AuthenticationError, TokenExpired, InvalidToken,
    InsufficientPermissions, MiddlewareError, RouteNotFound, HandlerError,
    ConfigurationError, create_http_exception,
)


class TestFrameworkException:
    def test_error_id_is_valid_uuid(self):
        exc = FrameworkException()
        uuid.UUID(exc.error_id)

    def test_two_instances_have_different_error_ids(self):
        exc1 = FrameworkException()
        exc2 = FrameworkException()
        assert exc1.error_id != exc2.error_id

    def test_timestamp_is_nonempty_string(self):
        exc = FrameworkException()
        assert isinstance(exc.timestamp, str)
        assert len(exc.timestamp) > 0

    def test_to_dict_has_exact_keys(self):
        exc = FrameworkException()
        assert set(exc.to_dict().keys()) == {"error_id", "timestamp", "status", "error", "message", "details"}

    def test_to_dict_error_key_is_class_name(self):
        exc = FrameworkException()
        assert exc.to_dict()["error"] == "FrameworkException"

    def test_details_defaults_to_empty_dict(self):
        exc = FrameworkException()
        assert exc.details == {}


class TestHTTPException:
    def test_404_default_message(self):
        exc = HTTPException(404)
        assert exc.message == "Not Found"

    def test_429_default_message(self):
        exc = HTTPException(429)
        assert exc.message == "Too Many Requests"

    def test_unmapped_status_default_message(self):
        exc = HTTPException(999)
        assert exc.message == "Error"

    def test_custom_message_overrides_default(self):
        exc = HTTPException(404, "Custom")
        assert exc.message == "Custom"


class TestConcreteSubclassStatusCodes:
    def test_bad_request_status(self):
        assert BadRequest().status == 400

    def test_unauthorized_status(self):
        assert Unauthorized().status == 401

    def test_forbidden_status(self):
        assert Forbidden().status == 403

    def test_not_found_status(self):
        assert NotFound().status == 404

    def test_method_not_allowed_status(self):
        assert MethodNotAllowed().status == 405

    def test_too_many_requests_status(self):
        assert TooManyRequests().status == 429

    def test_internal_server_error_status(self):
        assert InternalServerError().status == 500

    def test_service_unavailable_status(self):
        assert ServiceUnavailable().status == 503

    def test_gateway_timeout_status(self):
        assert GatewayTimeout().status == 504


class TestSpecializedExceptions:
    def test_rate_limited_with_retry_after(self):
        exc = RateLimited(retry_after=60)
        assert exc.details["retry_after"] == 60

    def test_rate_limited_without_retry_after(self):
        exc = RateLimited()
        assert "retry_after" not in exc.details

    def test_rate_limited_retry_after_zero_not_in_details(self):
        exc = RateLimited(retry_after=0)
        assert "retry_after" not in exc.details

    def test_circuit_breaker_service_in_details(self):
        exc = CircuitBreakerOpen("payments")
        assert exc.details["service"] == "payments"

    def test_circuit_breaker_status(self):
        exc = CircuitBreakerOpen("payments")
        assert exc.status == 503

    def test_circuit_breaker_message_contains_service(self):
        exc = CircuitBreakerOpen("payments")
        assert "payments" in exc.message

    def test_insufficient_permissions_with_permissions(self):
        exc = InsufficientPermissions(["admin", "write"])
        assert exc.details["required_permissions"] == ["admin", "write"]

    def test_insufficient_permissions_without_args(self):
        exc = InsufficientPermissions()
        assert "required_permissions" not in exc.details


class TestDetailedValidationError:
    def test_validation_errors_in_details(self):
        errors = [
            ValidationErrorDetail(field="email", value="bad", message="Invalid email", code="invalid"),
            ValidationErrorDetail(field="age", value=-1, message="Must be positive", code="min"),
        ]
        exc = DetailedValidationError(errors)
        assert "validation_errors" in exc.details
        assert len(exc.details["validation_errors"]) == 2

    def test_each_item_has_required_keys(self):
        errors = [
            ValidationErrorDetail(field="email", value="bad", message="Invalid email", code="invalid"),
        ]
        exc = DetailedValidationError(errors)
        item = exc.details["validation_errors"][0]
        assert set(item.keys()) >= {"field", "value", "message", "code"}


class TestInheritanceChain:
    def test_rate_limited_is_too_many_requests(self):
        assert isinstance(RateLimited(), TooManyRequests)

    def test_rate_limited_is_http_exception(self):
        assert isinstance(RateLimited(), HTTPException)

    def test_validation_error_is_unprocessable_entity(self):
        assert isinstance(ValidationError(), UnprocessableEntity)

    def test_authentication_error_is_unauthorized(self):
        assert isinstance(AuthenticationError(), Unauthorized)

    def test_route_not_found_is_not_found(self):
        assert isinstance(RouteNotFound("GET", "/x"), NotFound)

    def test_handler_error_is_framework_exception(self):
        assert isinstance(HandlerError("h", ValueError()), FrameworkException)

    def test_middleware_error_is_not_http_exception(self):
        assert not isinstance(MiddlewareError("m", ValueError()), HTTPException)


class TestFrameworkSpecificExceptions:
    def test_middleware_error_middleware_in_details(self):
        exc = MiddlewareError("auth", ValueError("x"))
        assert exc.details["middleware"] == "auth"

    def test_middleware_error_original_error_in_details(self):
        exc = MiddlewareError("auth", ValueError("x"))
        assert exc.details["original_error"] == "x"

    def test_handler_error_handler_in_details(self):
        exc = HandlerError("my_handler", RuntimeError("boom"))
        assert exc.details["handler"] == "my_handler"

    def test_route_not_found_details(self):
        exc = RouteNotFound("GET", "/foo")
        assert exc.details == {"method": "GET", "path": "/foo"}

    def test_configuration_error_config_key_in_details(self):
        exc = ConfigurationError("db_url")
        assert exc.details["config_key"] == "db_url"


class TestCreateHttpExceptionFactory:
    def test_404_returns_not_found(self):
        exc = create_http_exception(404)
        assert isinstance(exc, NotFound)

    def test_999_returns_plain_http_exception(self):
        exc = create_http_exception(999)
        assert type(exc) is HTTPException
        assert exc.status == 999

    def test_custom_message_threads_through(self):
        exc = create_http_exception(400, "custom")
        assert exc.message == "custom"

    def test_503_returns_service_unavailable(self):
        exc = create_http_exception(503)
        assert isinstance(exc, ServiceUnavailable)
