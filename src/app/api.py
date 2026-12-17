"""REST API used by the web app. Framework-agnostic: FastAPI (production) and the stdlib
preview server both call ``Api.handle``, so there is exactly one routing table."""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from urllib.parse import unquote

from . import __version__
from .auth import Authenticator
from .catalog import MarketplaceService
from .config import Settings
from .errors import BadRequest, MarketplaceError

log = logging.getLogger(__name__)
MAX_BODY = 3_000_000


@dataclass
class Response:
    status: int = 200
    body: object = None
    raw: bytes | None = None
    content_type: str = "application/json"
    headers: dict = field(default_factory=dict)

    def payload(self) -> bytes:
        if self.raw is not None:
            return self.raw
        return json.dumps(self.body, ensure_ascii=False).encode("utf-8")


def _b(v):
    if v is None or v == "":
        return None
    return str(v).lower() in {"1", "true", "yes"}


class Api:
    def __init__(self, service: MarketplaceService, settings: Settings, authenticator: Authenticator):
        self.svc = service
        self.settings = settings
        self.auth = authenticator
        R = self._route
        self.routes = []
        R("GET", r"/api/config", self.config, public=True)
        R("GET", r"/api/health", lambda c: {"status": "ok", "version": __version__}, public=True)
        R("GET", r"/api/me/access", lambda c: self.svc.get_my_access(c.p))
        R("GET", r"/api/home", lambda c: self.svc.home(c.p))
        R("GET", r"/api/categories", lambda c: self.svc.list_categories(c.p))
        R("GET", r"/api/skills", self.skills)
        R("GET", r"/api/skills/(?P<ref>[^/]+)", lambda c: self.svc.get_skill(c.p, c.arg("ref")))
        R("PATCH", r"/api/skills/(?P<ref>[^/]+)", lambda c: self.svc.update_skill(
            c.p, c.arg("ref"), featured=c.body.get("featured"), certified=c.body.get("certified"),
            status=c.body.get("status"), visibility=c.body.get("visibility")))
        R("GET", r"/api/skills/(?P<ref>[^/]+)/files/(?P<path>.+)",
          lambda c: self.svc.get_skill_content(c.p, c.arg("ref"), c.arg("path")))
        R("GET", r"/api/skills/(?P<ref>[^/]+)/download", self.download)
        R("POST", r"/api/skills/(?P<ref>[^/]+)/install",
          lambda c: self.svc.install_skill(c.p, c.arg("ref"), c.body.get("agent", "")))
        R("POST", r"/api/skills/(?P<ref>[^/]+)/like",
          lambda c: self.svc.like_skill(c.p, c.arg("ref"), bool(c.body.get("liked", True))))
        R("GET", r"/api/skills/(?P<ref>[^/]+)/grants",
          lambda c: self.svc.list_grants(c.p, "skill", c.arg("ref")))
        R("POST", r"/api/skills/(?P<ref>[^/]+)/grants", lambda c: self._add_grant(c, "skill"))
        R("GET", r"/api/marketplaces", lambda c: self.svc.list_marketplaces(c.p))
        R("POST", r"/api/marketplaces", lambda c: self.svc.create_marketplace(
            c.p, c.body.get("id", ""), c.body.get("name", ""), c.body.get("description", ""),
            c.body.get("visibility", "restricted"), c.body.get("contribution", "members")))
        R("PATCH", r"/api/marketplaces/(?P<mp>[^/]+)", lambda c: self.svc.update_marketplace(
            c.p, c.arg("mp"), **{k: c.body.get(k) for k in ("name", "description", "visibility", "contribution", "archived")}))
        R("GET", r"/api/marketplaces/(?P<mp>[^/]+)/grants",
          lambda c: self.svc.list_grants(c.p, "marketplace", c.arg("mp")))
        R("POST", r"/api/marketplaces/(?P<mp>[^/]+)/grants", lambda c: self._add_grant(c, "marketplace"))
        R("DELETE", r"/api/grants/(?P<id>[^/]+)", lambda c: self.svc.remove_grant(c.p, c.arg("id")))
        R("POST", r"/api/contributions/validate", lambda c: self.svc.validate_contribution(
            c.p, c.body.get("marketplace", ""), c.body.get("files") or {}, c.body.get("metadata")))
        R("POST", r"/api/contributions", lambda c: self.svc.contribute_skill(
            c.p, c.body.get("marketplace", ""), c.body.get("files") or {}, c.body.get("metadata"),
            c.body.get("notes", "")))
        R("GET", r"/api/contributions/mine", lambda c: self.svc.get_contribution_status(c.p))
        R("GET", r"/api/contributions/(?P<id>[^/]+)", lambda c: self.svc.get_contribution_status(c.p, c.arg("id")))
        R("POST", r"/api/contributions/(?P<id>[^/]+)/withdraw", lambda c: self.svc.withdraw_submission(c.p, c.arg("id")))
        R("GET", r"/api/reviews", lambda c: self.svc.review_queue(c.p))
        R("POST", r"/api/reviews/(?P<id>[^/]+)", lambda c: self.svc.review_submission(
            c.p, c.arg("id"), c.body.get("decision", ""), c.body.get("comment", "")))
        R("GET", r"/api/authors", lambda c: self.svc.authors(c.p))
        R("GET", r"/api/activity", lambda c: self.svc.activity(c.p, int(c.query.get("limit", 20))))
        R("GET", r"/api/audit", lambda c: self.svc.audit_log(c.p, int(c.query.get("limit", 200))))

    def _route(self, method, pattern, handler, public=False):
        self.routes.append((method, re.compile(f"^{pattern}$"), handler, public))

    # ---- handlers that need more than one line --------------------------------
    def config(self, c):
        s = self.settings
        out = {"productName": s.product_name, "orgName": s.org_name, "brandColor": s.brand_color,
               "logoUrl": s.logo_url, "authMode": s.auth_mode, "tenantId": s.tenant_id,
               "clientId": s.client_id, "scope": s.api_scope, "authority": s.authority,
               "mcpUrl": f"{c.base_url}/mcp", "version": __version__}
        if s.auth_mode == "dev":
            from .seed import dev_personas
            out["devPersonas"] = [{k: p[k] for k in ("upn", "name", "about")} for p in dev_personas()]
        return out

    def skills(self, c):
        q = c.query
        if q.get("q"):
            return self.svc.search_skills(c.p, q["q"], agent=q.get("agent"), marketplace=q.get("marketplace"),
                                          category=q.get("category"), limit=int(q.get("limit", 50)))
        return self.svc.list_skills(c.p, category=q.get("category"), agent=q.get("agent"),
                                    marketplace=q.get("marketplace"), tag=q.get("tag"),
                                    certified=_b(q.get("certified")), author=q.get("author"),
                                    sort=q.get("sort", "popular"), limit=int(q.get("limit", 60)),
                                    offset=int(q.get("offset", 0)))

    def download(self, c):
        name, data = self.svc.download(c.p, c.arg("ref"))
        return Response(raw=data, content_type="application/zip",
                        headers={"Content-Disposition": f'attachment; filename="{name}"'})

    def _add_grant(self, c, scope):
        b = c.body
        scope_id = c.arg("ref") if scope == "skill" else c.arg("mp")
        return self.svc.add_grant(c.p, scope, scope_id, b.get("principalType", ""), b.get("role", "audience"),
                                  principal_name=b.get("principalName", ""), principal_id=b.get("principalId", ""),
                                  expires_at=b.get("expiresAt"))

    # ---- dispatch ------------------------------------------------------------
    def handle(self, method: str, path: str, query: dict, body: bytes, headers, base_url: str) -> Response:
        try:
            for m, rx, handler, public in self.routes:
                match = rx.match(path)
                if not match or m != method:
                    continue
                if len(body or b"") > MAX_BODY:
                    raise BadRequest("Request body is too large.")
                ctx = _Ctx(match, query, body, base_url)
                if not public:
                    ctx.p = self.svc.resolve_principal(self.auth.from_headers(headers))
                result = handler(ctx)
                return result if isinstance(result, Response) else Response(body=result)
            allowed = [m for m, rx, _, _ in self.routes if rx.match(path)]
            if allowed:
                return Response(405, {"error": "method_not_allowed", "message": f"Use {', '.join(allowed)}."})
            return Response(404, {"error": "not_found", "message": "No such endpoint."})
        except MarketplaceError as exc:
            headers_out = {}
            if exc.status == 401:
                headers_out["WWW-Authenticate"] = f'Bearer resource_metadata="{base_url}/.well-known/oauth-protected-resource"'
            return Response(exc.status, exc.to_dict(), headers=headers_out)
        except (ValueError, TypeError) as exc:
            return Response(400, {"error": "bad_request", "message": str(exc)[:300]})
        except Exception:
            log.exception("Unhandled error on %s %s", method, path)
            return Response(500, {"error": "server_error", "message": "Something went wrong. Try again."})


class _Ctx:
    def __init__(self, match, query, body, base_url):
        self._m = match
        self.query = query or {}
        self.base_url = base_url
        self.p = None
        self.body = {}
        if body:
            try:
                parsed = json.loads(body)
            except json.JSONDecodeError:
                raise BadRequest("Body must be JSON.") from None
            if not isinstance(parsed, dict):
                raise BadRequest("Body must be a JSON object.")
            self.body = parsed

    def arg(self, name):
        return unquote(self._m.group(name))


def protected_resource_metadata(settings: Settings, base_url: str) -> dict:
    """RFC 9728 document that tells MCP clients which authorization server and scope to use."""
    return {
        "resource": f"{base_url}/mcp",
        "authorization_servers": [f"https://login.microsoftonline.com/{settings.tenant_id}/v2.0"],
        "scopes_supported": [settings.api_scope] if settings.api_scope else [],
        "bearer_methods_supported": ["header"],
        "resource_name": settings.product_name,
    }
