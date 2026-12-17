"""Zero-dependency preview: python -m app.devserver  (web app + REST API, no MCP endpoint).

Uses the same Api routing table as production. Intended for a quick local look with the
sample personas (AUTH_MODE=dev). For MCP, run uvicorn app.main:app instead.
"""
from __future__ import annotations

import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

os.environ.setdefault("AUTH_MODE", "dev")
os.environ.setdefault("STORE", "memory")

from .api import Api, protected_resource_metadata  # noqa: E402
from .auth import Authenticator  # noqa: E402
from .catalog import MarketplaceService  # noqa: E402
from .config import load_settings  # noqa: E402
from .seed import seed_if_empty  # noqa: E402
from .store import create_store  # noqa: E402

STATIC_TYPES = {
    ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".json": "application/json",
    ".png": "image/png", ".ico": "image/x-icon",
}
WEB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "web"))


def build():
    settings = load_settings()
    store = create_store(settings)
    seed_if_empty(store, settings)
    return Api(MarketplaceService(store, settings), settings, Authenticator(settings)), settings


API, SETTINGS = build()


class Handler(BaseHTTPRequestHandler):
    server_version = "SkillsMarketplacePreview"

    def _base(self):
        return f"http://{self.headers.get('host', 'localhost')}"

    def _send(self, status, payload: bytes, ctype: str, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(payload)

    def _api(self, method):
        parts = urlsplit(self.path)
        length = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(length) if length else b""
        r = API.handle(method, parts.path, dict(parse_qsl(parts.query)), body, self.headers, self._base())
        self._send(r.status, r.payload(), r.content_type, r.headers)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path.startswith("/api/"):
            return self._api("GET")
        if path.startswith("/.well-known/oauth-protected-resource"):
            import json
            return self._send(200, json.dumps(protected_resource_metadata(SETTINGS, self._base())).encode(), "application/json")
        if path.startswith("/mcp"):
            return self._send(501, b'{"error":"use uvicorn app.main:app for the MCP endpoint"}', "application/json")
        rel = path.lstrip("/") or "index.html"
        full = os.path.abspath(os.path.join(WEB_DIR, rel))
        if not full.startswith(WEB_DIR) or not os.path.isfile(full):
            full = os.path.join(WEB_DIR, "index.html")
        with open(full, "rb") as fh:
            data = fh.read()
        ext = os.path.splitext(full)[1].lower()
        # Fixed types: on Windows, mimetypes reads the registry and can return text/plain for .js/.css.
        ctype = STATIC_TYPES.get(ext) or mimetypes.guess_type(full)[0] or "application/octet-stream"
        self._send(200, data, ctype)

    def do_POST(self):
        self._api("POST")

    def do_PATCH(self):
        self._api("PATCH")

    def do_DELETE(self):
        self._api("DELETE")

    def log_message(self, fmt, *args):
        if os.environ.get("QUIET") != "1":
            super().log_message(fmt, *args)


def main():
    port = int(os.environ.get("PORT", "8000"))
    print(f"Preview running at http://localhost:{port}  (dev personas, in-memory data)")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
