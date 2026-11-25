"""A recording local fixture server for the X28 real-browser tests -- not a test module.

`conftest.serve_dir` serves static files; X28 needs the SERVER's own record of every request with
the form values it carried (the ground truth for (b)), and a little server state (a tour overlay
that is open until a Skip arrives, which a return and a reload show again). Pages are strings or
callables `(site, form) -> html`; a tuple `(303, location)` is a redirect. Loopback only; `stop()`
shuts the listener down and joins its thread, so a test never leaks a port.
"""

from __future__ import annotations

import http.server
import threading
from collections.abc import Callable
from typing import Any
from urllib.parse import parse_qs, urlsplit

Route = str | tuple[int, str] | Callable[["DepthSite", dict[str, str]], str]


class DepthSite:
    def __init__(self, routes: dict[str, Route]) -> None:
        self.routes = routes  # "/path" (GET) or "POST /path"
        self.log: list[tuple[str, str, dict[str, str], str]] = []  # method, path, form, host
        self.state: dict[str, Any] = {}
        self._server: http.server.ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.url = ""

    def start(self) -> str:
        self._server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _handler(self))
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self.url

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=10)

    def hits(self, path: str, method: str = "GET") -> list[dict[str, str]]:
        """The form (or query) values of every request the server received for `path`."""
        return [form for m, p, form, _host in self.log if m == method and p == path]

    def order(self) -> list[str]:
        return [f"{m} {p}" for m, p, _f, _h in self.log]


def _handler(site: DepthSite) -> type[http.server.BaseHTTPRequestHandler]:
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:  # keep pytest output clean
            pass

        def _serve(self, method: str, body: bytes) -> None:
            parts = urlsplit(self.path)
            form = {k: v[0] for k, v in parse_qs(body.decode() or parts.query).items()}
            site.log.append((method, parts.path, form, self.headers.get("Host", "")))
            key = parts.path if method == "GET" else f"{method} {parts.path}"
            route = site.routes.get(key)
            if route is None:
                self.send_response(404)
                self.end_headers()
            elif isinstance(route, tuple):
                self.send_response(route[0])
                self.send_header("Location", route[1])
                self.end_headers()
            else:
                html = route(site, form) if callable(route) else route
                data = html.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        def do_GET(self) -> None:
            self._serve("GET", b"")

        def do_POST(self) -> None:
            self._serve("POST", self.rfile.read(int(self.headers.get("Content-Length", 0))))

    return Handler
