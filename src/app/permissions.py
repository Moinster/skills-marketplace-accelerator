"""Access rules. Pure functions over documents, so every decision is unit-testable.

Model
-----
* A **marketplace** is ``public`` (every signed-in user in the tenant) or ``restricted``
  (only people holding a grant on it).
* A **grant** gives one principal - an individual user (by object id or UPN) or an Entra
  security group (by object id) - one role on one scope:
    - scope ``marketplace``: role ``audience`` (discover/install), ``reviewer`` (also approve
      submissions) or ``admin`` (also manage grants and settings).
    - scope ``skill``: role ``audience`` on a single skill whose visibility is ``restricted``.
      This is how a skill is shared with named individuals only.
  Grants may carry ``expiresAt`` (ISO-8601) for time-bound access.
* Global admins (Entra app role ``Marketplace.Admin``) are admins of every marketplace.
* Authors always see their own skills and submissions.

Every check fails closed: an unreadable group list simply means group grants do not match.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from .principal import Principal

MARKETPLACE_ROLES = ("audience", "reviewer", "admin")
SKILL_ROLES = ("audience",)
ROLE_RANK = {"audience": 1, "reviewer": 2, "admin": 3}
VISIBILITIES = ("public", "restricted")
CONTRIBUTION_MODES = ("open", "members", "admins")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _expired(grant: dict, now: datetime) -> bool:
    exp = grant.get("expiresAt")
    if not exp:
        return False
    try:
        when = datetime.fromisoformat(exp.replace("Z", "+00:00"))
    except ValueError:
        return True  # unreadable expiry -> treat as expired (fail closed)
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when <= now


def grant_matches(grant: dict, p: Principal, now: datetime | None = None) -> bool:
    if _expired(grant, now or _now()):
        return False
    ptype = grant.get("principalType")
    pid = (grant.get("principalId") or "").lower()
    if ptype == "user":
        if pid and pid == p.oid.lower():
            return True
        pname = (grant.get("principalName") or "").lower()
        return bool(pname) and pname == p.upn.lower()
    if ptype == "group":
        return bool(pid) and pid in {g.lower() for g in p.groups}
    return False


class AccessEvaluator:
    """Answers "can this person do X" for one request. Build once per call."""

    def __init__(self, principal: Principal, marketplaces: Iterable[dict], grants: Iterable[dict],
                 now: datetime | None = None):
        self.p = principal
        self.now = now or _now()
        self.marketplaces = {m["id"]: m for m in marketplaces}
        self._mp_roles: dict[str, set[str]] = {}
        self._skill_grants: set[str] = set()
        for g in grants:
            if not grant_matches(g, principal, self.now):
                continue
            if g.get("scope") == "marketplace" and g.get("role") in MARKETPLACE_ROLES:
                self._mp_roles.setdefault(g["scopeId"], set()).add(g["role"])
            elif g.get("scope") == "skill" and g.get("role") in SKILL_ROLES:
                self._skill_grants.add(g["scopeId"])

    # ---- marketplace level -------------------------------------------------
    def roles(self, mp_id: str) -> list[str]:
        """Explicit roles held on a marketplace (global admin is reported separately)."""
        return sorted(self._mp_roles.get(mp_id, set()), key=lambda r: ROLE_RANK[r])

    def top_role(self, mp_id: str) -> str | None:
        if self.p.is_admin:
            return "admin"
        roles = self._mp_roles.get(mp_id, set())
        return max(roles, key=lambda r: ROLE_RANK[r]) if roles else None

    def can_see_marketplace(self, mp_id: str) -> bool:
        mp = self.marketplaces.get(mp_id)
        if not mp or mp.get("archived"):
            return self.p.is_admin and bool(mp)
        if mp.get("visibility", "public") == "public":
            return True
        return self.p.is_admin or bool(self._mp_roles.get(mp_id))

    def can_review(self, mp_id: str) -> bool:
        return self.p.is_admin or bool(self._mp_roles.get(mp_id, set()) & {"reviewer", "admin"})

    def can_manage(self, mp_id: str) -> bool:
        return self.p.is_admin or "admin" in self._mp_roles.get(mp_id, set())

    def can_contribute(self, mp_id: str) -> bool:
        mp = self.marketplaces.get(mp_id)
        if not mp or mp.get("archived"):
            return False
        if self.can_manage(mp_id):
            return True
        mode = mp.get("contribution", "open")
        if mode == "open":
            return self.can_see_marketplace(mp_id)
        if mode == "members":
            return bool(self._mp_roles.get(mp_id))
        return False

    # ---- skill level -------------------------------------------------------
    def is_author(self, doc: dict) -> bool:
        a = doc.get("author") or {}
        return (bool(a.get("oid")) and a.get("oid", "").lower() == self.p.oid.lower()) or \
               (bool(a.get("upn")) and a.get("upn", "").lower() == self.p.upn.lower())

    def can_see_skill(self, skill: dict) -> bool:
        mp_id = skill.get("marketplace")
        if self.can_review(mp_id) or self.is_author(skill):
            return mp_id in self.marketplaces
        if skill.get("status", "published") != "published":
            return False
        if not self.can_see_marketplace(mp_id):
            return False
        if skill.get("visibility", "inherit") == "restricted":
            return skill["id"] in self._skill_grants
        return True

    def can_edit_skill(self, skill: dict) -> bool:
        return self.can_review(skill.get("marketplace")) or self.is_author(skill)

    def can_share_skill(self, skill: dict) -> bool:
        """Manage the per-person list for a restricted skill."""
        return self.can_manage(skill.get("marketplace")) or self.is_author(skill)
