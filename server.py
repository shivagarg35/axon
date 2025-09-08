import socket
import asyncio
import signal
import os
from framework.router import Router
from framework.types import Request, Response
from framework.middleware.middleware import AppMiddleware
from urllib.parse import urlparse, parse_qs


HOST = os.environ.get('APP_HOST', '127.0.0.1')
PORT = int(os.environ.get('APP_PORT', '8082'))
LOG_FILE = os.environ.get('APP_LOG_FILE', '') or None  # Optional for compatibility

SHUTDOWN_TIMEOUT = 5  # seconds

class SimpleHTTPServer:
    def __init__(self, host, port, router: Router, middleware: AppMiddleware):
        self.host = host
        self.port = port
        self.router = router
        self.middleware = middleware

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.setblocking(False)

        self._shutdown = asyncio.Event()
        self._is_shutting_down = False
        self.active_tasks = set()
        self.accept_tasks = set()  # track all accept tasks

    async def start(self):
        self.sock.bind((self.host, self.port))
        self.sock.listen(100)
        loop = asyncio.get_running_loop()

        # Register shutdown signals
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, lambda s=sig: asyncio.create_task(self.shutdown(s)))

        # Event-driven accept
        loop.add_reader(
            self.sock.fileno(),
            lambda: self._schedule_accept(loop)
        )

        await self._shutdown.wait()

    def _schedule_accept(self, loop):
        """Schedule an accept task and track it."""
        task = asyncio.create_task(self._accept(loop))
        self.accept_tasks.add(task)
        task.add_done_callback(self.accept_tasks.discard)

    async def _accept(self, loop):
        try:
            client, addr = await loop.sock_accept(self.sock)
            task = asyncio.create_task(self.handle_client(client, addr))
            self.active_tasks.add(task)
            task.add_done_callback(self.active_tasks.discard)
        except asyncio.CancelledError:
            pass
        except OSError as e:
            if not self._is_shutting_down:
                print(f"[LOG] Socket accept failed: {e}", flush=True)

    async def handle_client(self, client, addr):
        loop = asyncio.get_running_loop()
        try:
            data = await loop.sock_recv(client, 4096)
            if not data:
                return

            try:
                headers_part, body = data.split(b"\r\n\r\n", 1)
            except ValueError:
                await loop.sock_sendall(
                    client,
                    b"HTTP/1.1 400 Bad Request\r\nContent-Length: 11\r\n\r\nBad Request"
                )
                return

            lines = headers_part.decode("latin1").split("\r\n")
            method, path, httpv = lines[0].split()
            headers = {line.split(":", 1)[0].strip(): line.split(":", 1)[1].strip()
                       for line in lines[1:] if ":" in line}
            
            parsed_url = urlparse(path)
            req_path = parsed_url.path
            query_params = {k: v[0] if len(v)==1 else v for k, v in parse_qs(parsed_url.query).items()}

            req = Request(
                method=method,
                path=req_path,
                http_version=httpv,
                headers=headers,
                body=body,
                # query=query_params 
            )

            final_handler = lambda r: self.router.handle(r)
            handler = self.middleware.build(final_handler)
            resp = await handler(req)
            await loop.sock_sendall(client, resp.to_bytes())

        except Exception as e:
            await loop.sock_sendall(
                client,
                b"HTTP/1.1 500 Internal Server Error\r\nContent-Length: 21\r\n\r\nInternal Server Error"
            )
        finally:
            client.close()

    async def shutdown(self, sig):
        if self._is_shutting_down:
            return
        self._is_shutting_down = True

        loop = asyncio.get_running_loop()
        loop.remove_reader(self.sock.fileno())
        self.sock.close()

        self._shutdown.set()

        # Cancel and wait for accept tasks with timeout
        if self.accept_tasks:
            for task in self.accept_tasks:
                task.cancel()
            try:
                await asyncio.wait_for(
                    asyncio.gather(*self.accept_tasks, return_exceptions=True),
                    timeout=SHUTDOWN_TIMEOUT
                )
            except asyncio.TimeoutError:
                print("[LOG] Timeout reached waiting for accept tasks.", flush=True)

        # Wait for active client tasks with timeout
        if self.active_tasks:
            try:
                await asyncio.wait_for(
                    asyncio.gather(*self.active_tasks, return_exceptions=True),
                    timeout=SHUTDOWN_TIMEOUT
                )
            except asyncio.TimeoutError:
                print("[LOG] Timeout reached waiting for active client tasks.", flush=True)

        print("[LOG] Server stopped gracefully.", flush=True)
