"""Production entry point: uvicorn app.main:app"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response as FastResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers

from .api import Api, protected_resource_metadata
from .auth import Authenticator, GraphGroupResolver
from .catalog import MarketplaceService
from .config import load_settings
from .errors import MarketplaceError
from .mcp_server import build_mcp, current_principal
from .seed import seed_if_empty
from .store import create_store

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
log = logging.getLogger("marketplace")

if os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor
        configure_azure_monitor()
    except Exception:  # telemetry must never stop the app
        log.warning("Application Insights could not be configured", exc_info=True)

settings = load_settings()
store = create_store(settings)
if seed_if_empty(store, settings):
    log.info("Loaded sample marketplaces and skills")
service = MarketplaceService(store, settings, GraphGroupResolver() if settings.graph_group_lookup else None)
authenticator = Authenticator(settings)
api = Api(service, settings, authenticator)
mcp = build_mcp(service, settings)
mcp_app = mcp.streamable_http_app()
WEB_DIR = os.environ.get("WEB_DIR") or os.path.join(os.path.dirname(__file__), "..", "web")

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; "
       "connect-src 'self' https://login.microsoftonline.com; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")


def base_url(headers: Headers, scope) -> str:
    if settings.public_base_url:
        return settings.public_base_url
    proto = headers.get("x-forwarded-proto") or scope.get("scheme", "http")
    host = headers.get("x-forwarded-host") or headers.get("host") or "localhost"
    return f"{proto.split(',')[0].strip()}://{host.split(',')[0].strip()}"


class McpAuthMiddleware:
    """Validates the bearer token on /mcp before any MCP message is processed."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/mcp"):
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        try:
            principal = await run_in_threadpool(
                lambda: service.resolve_principal(authenticator.from_headers(headers)))
        except MarketplaceError as exc:
            meta = f"{base_url(headers, scope)}/.well-known/oauth-protected-resource"
            resp = JSONResponse(exc.to_dict(), status_code=401,
                                headers={"WWW-Authenticate": f'Bearer resource_metadata="{meta}"'})
            return await resp(scope, receive, send)
        scope.setdefault("state", {})["principal"] = principal
        token = current_principal.set(principal)
        try:
            await self.app(scope, receive, send)
        finally:
            current_principal.reset(token)


class SecurityHeadersMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                h = list(message.get("headers", []))
                h += [(b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"strict-origin-when-cross-origin")]
                if not scope["path"].startswith(("/api", "/mcp")):
                    h.append((b"content-security-policy", CSP.encode()))
                message["headers"] = h
            await send(message)
        await self.app(scope, receive, send_wrapper)


@asynccontextmanager
async def lifespan(_app):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title=settings.product_name, lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(McpAuthMiddleware)
app.add_middleware(SecurityHeadersMiddleware)


@app.get("/healthz", include_in_schema=False)
async def healthz():
    return {"status": "ok"}


@app.get("/.well-known/oauth-protected-resource", include_in_schema=False)
@app.get("/.well-known/oauth-protected-resource/mcp", include_in_schema=False)
async def prm(request: Request):
    return protected_resource_metadata(settings, base_url(request.headers, request.scope))


@app.api_route("/api/{rest:path}", methods=["GET", "POST", "PATCH", "DELETE"], include_in_schema=False)
async def rest(request: Request):
    body = await request.body()
    resp = await run_in_threadpool(api.handle, request.method, request.url.path, dict(request.query_params),
                                   body, request.headers, base_url(request.headers, request.scope))
    headers = {"Cache-Control": "no-store", **resp.headers}
    return FastResponse(resp.payload(), status_code=resp.status, media_type=resp.content_type, headers=headers)


app.router.routes.extend(mcp_app.routes)  # POST/GET /mcp
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
