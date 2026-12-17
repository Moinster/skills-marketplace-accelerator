"""Turn an incoming request into a Principal.

Production (AUTH_MODE=entra): validate an Entra ID v2 access token issued for this app
(audience api://<client-id>, scope access_as_user). The same token works for the web app
(signed in with PKCE in the browser) and for MCP clients.

Local (AUTH_MODE=dev): trust the X-Dev-User header to pick a sample persona. load_settings()
refuses dev mode on Azure.
"""
from __future__ import annotations

import json
import logging
import urllib.request

from .config import Settings
from .errors import Unauthorized
from .principal import Principal

log = logging.getLogger(__name__)
REQUIRED_SCOPE = "access_as_user"
ADMIN_APP_ROLE = "Marketplace.Admin"


class EntraValidator:
    def __init__(self, settings: Settings):
        import jwt  # PyJWT[crypto]
        self._jwt = jwt
        self.settings = settings
        self.issuer = f"https://login.microsoftonline.com/{settings.tenant_id}/v2.0"
        self.audiences = [settings.client_id, f"api://{settings.client_id}"]
        self._jwks = jwt.PyJWKClient(
            f"https://login.microsoftonline.com/{settings.tenant_id}/discovery/v2.0/keys",
            cache_keys=True, lifespan=3600)

    def principal(self, token: str) -> Principal:
        jwt = self._jwt
        try:
            key = self._jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(token, key, algorithms=["RS256"], audience=self.audiences,
                                issuer=self.issuer, options={"require": ["exp", "iat", "aud", "iss"]},
                                leeway=60)
        except jwt.PyJWTError as exc:
            raise Unauthorized(f"Access token rejected: {exc.__class__.__name__}.") from None
        scopes = set((claims.get("scp") or "").split())
        if REQUIRED_SCOPE not in scopes or not claims.get("oid"):
            raise Unauthorized("A delegated user token with the access_as_user scope is required.")
        return principal_from_claims(claims, self.settings)


def principal_from_claims(claims: dict, settings: Settings) -> Principal:
    upn = (claims.get("preferred_username") or claims.get("upn") or claims.get("email") or "").lower()
    roles = set(claims.get("roles") or [])
    groups = claims.get("groups")
    overage = "groups" in (claims.get("_claim_names") or {}) or claims.get("hasgroups") in (True, "true")
    if overage:
        source, group_set = "overage", frozenset()
    elif isinstance(groups, list):
        source, group_set = "token", frozenset(g.lower() for g in groups)
    else:
        # No groups claim configured: membership can only come from Graph.
        source, group_set = ("overage" if settings.graph_group_lookup else "unavailable"), frozenset()
    return Principal(
        oid=claims["oid"], upn=upn, name=claims.get("name") or upn, tenant_id=claims.get("tid", ""),
        groups=group_set, group_source=source,
        is_admin=ADMIN_APP_ROLE in roles or (bool(upn) and upn in settings.initial_admins),
        identity_source="token")


class GraphGroupResolver:
    """checkMemberGroups via the app's managed identity (needs GroupMember.Read.All, see docs/permissions.md)."""

    def __init__(self):
        from azure.identity import DefaultAzureCredential
        self._cred = DefaultAzureCredential()

    def __call__(self, oid: str, group_ids: list[str]) -> set[str]:
        token = self._cred.get_token("https://graph.microsoft.com/.default").token
        found: set[str] = set()
        for i in range(0, len(group_ids), 20):  # Graph accepts up to 20 ids per call
            body = json.dumps({"groupIds": group_ids[i:i + 20]}).encode()
            req = urllib.request.Request(
                f"https://graph.microsoft.com/v1.0/users/{oid}/checkMemberGroups", data=body, method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                found.update(g.lower() for g in json.load(resp).get("value", []))
        return found


class Authenticator:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._validator = EntraValidator(settings) if settings.auth_mode == "entra" else None

    def from_headers(self, headers) -> Principal:
        """``headers`` is any case-insensitive mapping (Starlette Headers, http.client message)."""
        if self.settings.auth_mode == "dev":
            from .seed import dev_principal
            upn = headers.get("x-dev-user") or self.settings.dev_default_user
            p = dev_principal(upn)
            if not p:
                raise Unauthorized(f"Unknown dev persona '{upn}'.")
            return p
        auth = headers.get("authorization") or ""
        if not auth.lower().startswith("bearer "):
            raise Unauthorized("Sign in required: send an Entra ID bearer token.")
        return self._validator.principal(auth[7:].strip())
