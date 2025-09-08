from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, Callable, Awaitable, Optional
import json


@dataclass
class Request:
    method: str
    path: str
    http_version: str
    headers: Dict[str,str]
    body: bytes
    params: Dict[str,str] = field(default_factory=dict)

@dataclass
class Response:
    status: int = 200
    headers: Dict[str,str] = field(default_factory=lambda: {"content-type":"text/plain; charset=utf-8"})
    body: bytes = b""

    def __init__(self, status: int = 200, body=None, headers: dict = None):
        self.status = status
        self.headers = headers or {}

        if isinstance(body, dict):
            self.body = json.dumps(body).encode("utf-8")
            self.headers.setdefault("Content-Type", "application/json")
        elif isinstance(body, str):
            self.body = body.encode("utf-8")
            self.headers.setdefault("Content-Type", "text/plain")
        elif body is None:
            self.body = b""
        else:  # already bytes
            self.body = body

    def to_bytes(self):
        self.headers["Content-Length"] = str(len(self.body))

        headers = "".join(f"{k}: {v}\r\n" for k, v in self.headers.items())
        status_text = self._status_text(self.status)

        return (
            f"HTTP/1.1 {self.status} {status_text}\r\n{headers}\r\n".encode("utf-8")
            + self.body
        )
    
    @staticmethod
    def _status_text(code: int) -> str:
        mapping = {
            200: "OK",
            201: "Created",
            204: "No Content",
            400: "Bad Request",
            401: "Unauthorized",
            403: "Forbidden",
            404: "Not Found",
            405: "Method Not Allowed",
            500: "Internal Server Error",
        }
        return mapping.get(code, "Unknown")

STATUS_REASONS = {
    200: "OK",
    201: "Created",
    400: "Bad Request",
    404: "Not Found",
    500: "Internal Server Error",
}

Handler = Callable[[Request], Awaitable[Response]]
MiddlewareCallable = Callable[[Request, Handler], Awaitable[Response]]