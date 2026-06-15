from __future__ import annotations
import json
import pytest
from framework.types import Request, Response
from conftest import make_request


# ---------------------------------------------------------------------------
# Response – body serialization
# ---------------------------------------------------------------------------

def test_response_dict_body_produces_json_bytes():
    r = Response(200, {"key": "value"})
    assert r.body == json.dumps({"key": "value"}).encode("utf-8")


def test_response_dict_body_sets_content_type_json():
    r = Response(200, {"key": "value"})
    assert r.headers["Content-Type"] == "application/json"


def test_response_str_body_produces_utf8_bytes():
    r = Response(200, "hello")
    assert r.body == b"hello"


def test_response_str_body_sets_content_type_text_plain():
    r = Response(200, "hello")
    assert r.headers["Content-Type"] == "text/plain"


def test_response_bytes_body_passed_through_unchanged():
    raw = b"\x00\x01\x02"
    r = Response(200, raw)
    assert r.body is raw


def test_response_bytes_body_does_not_auto_set_content_type():
    r = Response(200, b"raw")
    assert "Content-Type" not in r.headers


def test_response_none_body_is_empty_bytes():
    r = Response(200, None)
    assert r.body == b""


def test_response_caller_content_type_not_overwritten_for_dict():
    r = Response(200, {"a": 1}, headers={"Content-Type": "text/custom"})
    assert r.headers["Content-Type"] == "text/custom"


def test_response_caller_content_type_not_overwritten_for_str():
    r = Response(200, "hello", headers={"Content-Type": "text/custom"})
    assert r.headers["Content-Type"] == "text/custom"


def test_response_empty_dict_headers_stays_empty_for_bytes_body():
    r = Response(200, b"data", headers={})
    assert r.headers == {}


def test_response_empty_dict_headers_only_gets_content_type_for_dict_body():
    r = Response(200, {"x": 1}, headers={})
    assert r.headers == {"Content-Type": "application/json"}


# ---------------------------------------------------------------------------
# Response – to_bytes()
# ---------------------------------------------------------------------------

def test_to_bytes_content_length_equals_body_length():
    r = Response(200, "hello")
    r.to_bytes()
    assert r.headers["Content-Length"] == str(len(b"hello"))


def test_to_bytes_status_line_format():
    r = Response(200, "ok")
    raw = r.to_bytes().decode("utf-8")
    assert raw.startswith("HTTP/1.1 200 OK\r\n")


def test_to_bytes_headers_and_body_separated_by_double_crlf():
    r = Response(200, "ok")
    raw = r.to_bytes()
    assert b"\r\n\r\n" in raw
    _, body_part = raw.split(b"\r\n\r\n", 1)
    assert body_part == b"ok"


def test_to_bytes_idempotent_content_length():
    r = Response(200, "hello")
    r.to_bytes()
    r.to_bytes()
    assert r.headers["Content-Length"] == str(len(b"hello"))


def test_to_bytes_mutates_headers_adding_content_length():
    r = Response(200, "hello")
    assert "Content-Length" not in r.headers
    r.to_bytes()
    assert "Content-Length" in r.headers


# ---------------------------------------------------------------------------
# Response – _status_text()
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("code,expected", [
    (200, "OK"),
    (201, "Created"),
    (204, "No Content"),
    (400, "Bad Request"),
    (401, "Unauthorized"),
    (403, "Forbidden"),
    (404, "Not Found"),
    (405, "Method Not Allowed"),
    (500, "Internal Server Error"),
])
def test_status_text_mapped_codes(code, expected):
    assert Response._status_text(code) == expected


@pytest.mark.parametrize("code", [503, 418])
def test_status_text_unmapped_code_returns_unknown(code):
    assert Response._status_text(code) == "Unknown"


# ---------------------------------------------------------------------------
# Request
# ---------------------------------------------------------------------------

def test_request_fields_accessible_as_attributes():
    req = make_request(method="POST", path="/submit", body=b"data")
    assert req.method == "POST"
    assert req.path == "/submit"
    assert req.body == b"data"
    assert req.http_version == "HTTP/1.1"


def test_request_default_params_is_empty_dict():
    req = make_request()
    assert req.params == {}


def test_request_body_stored_as_bytes():
    req = make_request(body=b"\xff\xfe")
    assert isinstance(req.body, bytes)
    assert req.body == b"\xff\xfe"


def test_request_params_passed_through():
    req = make_request(params={"id": "42"})
    assert req.params == {"id": "42"}


def test_request_headers_passed_through():
    req = make_request(headers={"Authorization": "Bearer token"})
    assert req.headers["Authorization"] == "Bearer token"
