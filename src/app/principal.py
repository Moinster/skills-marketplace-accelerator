"""The signed-in caller, resolved from an Entra ID access token (or a dev persona locally)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Principal:
    oid: str
    upn: str
    name: str
    tenant_id: str = ""
    groups: frozenset[str] = field(default_factory=frozenset)
    # How group membership was read: "token" (groups claim), "directory" (Microsoft Graph),
    # "overage" (token had too many groups and Graph lookup has not run yet) or "unavailable".
    group_source: str = "token"
    is_admin: bool = False            # global admin of every marketplace (Entra app role Marketplace.Admin)
    identity_source: str = "token"    # "token" or "dev"

    def with_groups(self, groups: set[str] | frozenset[str], source: str) -> "Principal":
        return Principal(self.oid, self.upn, self.name, self.tenant_id, frozenset(groups), source,
                         self.is_admin, self.identity_source)

    def ref(self) -> dict:
        return {"oid": self.oid, "upn": self.upn, "name": self.name}
