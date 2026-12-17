"""Marketplace service: every operation the web app, REST API and MCP server expose.

All methods take the calling Principal and enforce access through AccessEvaluator. Items the
caller may not see raise NotFound - the same error as "does not exist" - so nothing leaks.
"""
from __future__ import annotations

import re
import uuid
from collections import Counter
from datetime import datetime, timezone

from . import skill_package
from .agents import agent_catalog, agent_ids, get_agent, install_hint
from .config import Settings
from .errors import BadRequest, Conflict, Forbidden, NotFound
from .permissions import (CONTRIBUTION_MODES, MARKETPLACE_ROLES, SKILL_ROLES, VISIBILITIES,
                          AccessEvaluator)
from .principal import Principal
from .search import rank
from .store import Store

GUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PUBLIC_EVENT_TYPES = {"skill_published", "skill_updated", "first_submission"}
SORTS = {"popular", "newest", "likes", "name"}
OVERRIDABLE_META = {"name", "category", "tags", "agents", "roles", "icon"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _clip(text: str, n: int = 280) -> str:
    text = text or ""
    return text if len(text) <= n else text[: n - 1].rstrip() + "\u2026"


class MarketplaceService:
    def __init__(self, store: Store, settings: Settings, group_resolver=None):
        self.store = store
        self.settings = settings
        self.group_resolver = group_resolver  # callable(oid, [group ids]) -> set of member group ids

    # ------------------------------------------------------------------ helpers
    def resolve_principal(self, p: Principal) -> Principal:
        """Complete group membership when the token could not carry it (group overage)."""
        if p.group_source != "overage":
            return p
        wanted = sorted({(g.get("principalId") or "").lower() for g in self.store.all("grants")
                         if g.get("principalType") == "group" and g.get("principalId")})
        if not wanted:
            return p.with_groups(set(), "not-needed")
        if not self.group_resolver:
            return p.with_groups(set(), "unavailable")
        try:
            return p.with_groups(self.group_resolver(p.oid, wanted), "directory")
        except Exception:  # fail closed: group grants just will not match
            return p.with_groups(set(), "unavailable")

    def evaluator(self, p: Principal) -> AccessEvaluator:
        return AccessEvaluator(p, self.store.all("marketplaces"), self.store.all("grants"))

    def _visible_skills(self, ev: AccessEvaluator, include_unpublished: bool = False) -> list[dict]:
        out = []
        for s in self.store.all("skills"):
            if not ev.can_see_skill(s):
                continue
            if s.get("status", "published") != "published" and not include_unpublished:
                continue
            out.append(s)
        return out

    def _find_skill(self, ev: AccessEvaluator, ref: str) -> dict:
        ref = (ref or "").strip()
        if not ref:
            raise BadRequest("A skill id or slug is required.")
        skill = self.store.get("skills", ref)
        if not skill:
            matches = [s for s in self.store.all("skills") if s.get("slug") == ref.lower()]
            skill = matches[0] if matches else None
        if not skill or not ev.can_see_skill(skill):
            raise NotFound("Skill not found or not accessible.")
        return skill

    def _mp(self, ev: AccessEvaluator, mp_id: str) -> dict:
        mp = ev.marketplaces.get((mp_id or "").strip().lower())
        if not mp or not ev.can_see_marketplace(mp["id"]):
            raise NotFound("Marketplace not found or not accessible.")
        return mp

    def _liked(self, p: Principal) -> set[str]:
        return {l["skillId"] for l in self.store.query("likes", oid=p.oid)}

    def _effective_visibility(self, ev: AccessEvaluator, s: dict) -> str:
        mp = ev.marketplaces.get(s.get("marketplace"), {})
        if s.get("visibility") == "restricted":
            return "individuals"
        return "restricted" if mp.get("visibility") == "restricted" else "public"

    def _summary(self, ev: AccessEvaluator, s: dict, liked: set[str] | None = None) -> dict:
        mp = ev.marketplaces.get(s.get("marketplace"), {})
        return {
            "id": s["id"], "slug": s["slug"], "name": s.get("name") or s["slug"],
            "version": s.get("version", "1.0.0"), "description": _clip(s.get("description", "")),
            "category": s.get("category", "General"), "tags": s.get("tags", []),
            "agents": s.get("agents", []), "icon": s.get("icon", ""),
            "marketplace": mp.get("name", s.get("marketplace")), "marketplaceSlug": s.get("marketplace"),
            "author": (s.get("author") or {}).get("name", ""),
            "installs": s.get("installs", 0), "likes": s.get("likes", 0),
            "likedByMe": bool(liked and s["id"] in liked),
            "featured": bool(s.get("featured")), "certified": bool(s.get("certified")),
            "status": s.get("status", "published"),
            "visibility": self._effective_visibility(ev, s),
            "yourRole": ev.top_role(s.get("marketplace")) or ("author" if ev.is_author(s) else "audience"),
            "updatedAt": s.get("updatedAt"),
        }

    def _event(self, etype: str, actor: Principal | None, **details) -> None:
        self.store.put("events", {"id": str(uuid.uuid4()), "type": etype, "at": now_iso(),
                                  "actor": actor.ref() if actor else None, **details})

    # ------------------------------------------------------------------ access
    def get_my_access(self, p: Principal) -> dict:
        ev = self.evaluator(p)
        visible = self._visible_skills(ev)
        per_mp = Counter(s["marketplace"] for s in visible)
        restricted, public = [], []
        for mp in sorted(ev.marketplaces.values(), key=lambda m: m["name"].lower()):
            if not ev.can_see_marketplace(mp["id"]) or mp.get("archived"):
                continue
            entry = {"name": mp["name"], "slug": mp["id"], "skills": per_mp.get(mp["id"], 0)}
            if mp.get("visibility") == "restricted":
                roles = ev.roles(mp["id"]) or (["admin"] if p.is_admin else [])
                restricted.append({**entry, "roles": roles, "canReview": ev.can_review(mp["id"]),
                                   "canManage": ev.can_manage(mp["id"])})
            else:
                public.append({**entry, "roles": ev.roles(mp["id"]), "canReview": ev.can_review(mp["id"])})
        return {
            "user": {"name": p.name, "upn": p.upn},
            "skillsAdmin": p.is_admin,
            "identity": p.identity_source,
            "restrictedMarketplaces": restricted,
            "publicMarketplaces": public,
            "individualSkillGrants": len(ev._skill_grants),
            "groupMembership": p.group_source,
        }

    # ------------------------------------------------------------------ discovery
    def list_categories(self, p: Principal) -> dict:
        ev = self.evaluator(p)
        skills = self._visible_skills(ev)
        cats = Counter(s.get("category", "General") for s in skills)
        agents = Counter(a for s in skills for a in s.get("agents", []))
        tags = Counter(t for s in skills for t in s.get("tags", []))
        per_mp = Counter(s["marketplace"] for s in skills)
        mps = []
        for mp in ev.marketplaces.values():
            if ev.can_see_marketplace(mp["id"]) and not mp.get("archived"):
                item = {"name": mp["name"], "count": per_mp.get(mp["id"], 0), "slug": mp["id"],
                        "visibility": mp.get("visibility", "public")}
                if mp.get("visibility") == "restricted":
                    item["yourRoles"] = ev.roles(mp["id"]) or (["admin"] if p.is_admin else [])
                mps.append(item)
        mps.sort(key=lambda m: -m["count"])
        return {
            "totalSkills": len(skills),
            "categories": [{"name": n, "count": c} for n, c in cats.most_common()],
            "agents": [{"name": n, "count": c} for n, c in agents.most_common()],
            "marketplaces": mps,
            "popularTags": [{"name": n, "count": c} for n, c in tags.most_common(30)],
            "supportedAgents": agent_catalog(),
        }

    def _filter(self, skills, category=None, agent=None, marketplace=None, tag=None, certified=None,
                author=None):
        def keep(s):
            if category and s.get("category", "").lower() != category.lower():
                return False
            if agent and agent not in s.get("agents", []):
                return False
            if marketplace and s.get("marketplace") != marketplace.lower():
                return False
            if tag and tag.lower() not in [t.lower() for t in s.get("tags", [])]:
                return False
            if certified and not s.get("certified"):
                return False
            if author and author.lower() not in ((s.get("author") or {}).get("name", "").lower()):
                return False
            return True
        return [s for s in skills if keep(s)]

    def list_skills(self, p: Principal, category=None, agent=None, marketplace=None, tag=None,
                    certified=None, author=None, sort="popular", limit=50, offset=0) -> dict:
        ev = self.evaluator(p)
        skills = self._filter(self._visible_skills(ev), category, agent, marketplace, tag, certified, author)
        sort = sort if sort in SORTS else "popular"
        keyfn = {
            "popular": lambda s: (-(s.get("installs") or 0), s.get("name", "")),
            "likes": lambda s: (-(s.get("likes") or 0), s.get("name", "")),
            "name": lambda s: (s.get("name") or s["slug"]).lower(),
        }.get(sort)
        if sort == "newest":
            skills.sort(key=lambda s: s.get("updatedAt") or "", reverse=True)
        else:
            skills.sort(key=keyfn)
        limit = max(1, min(int(limit or 50), 200))
        offset = max(0, int(offset or 0))
        liked = self._liked(p)
        page = skills[offset: offset + limit]
        return {"total": len(skills), "count": len(page), "offset": offset, "sort": sort,
                "results": [self._summary(ev, s, liked) for s in page]}

    def search_skills(self, p: Principal, query: str, agent=None, marketplace=None, category=None,
                      limit=10) -> dict:
        if not (query or "").strip():
            raise BadRequest("A search query is required.")
        ev = self.evaluator(p)
        skills = self._filter(self._visible_skills(ev), category, agent, marketplace)
        liked = self._liked(p)
        ranked = rank(skills, query)[: max(1, min(int(limit or 10), 50))]
        return {"query": query, "ranking": "keyword", "count": len(ranked),
                "results": [{"relevance": score, "matchedOn": matched, **self._summary(ev, s, liked)}
                            for score, matched, s in ranked],
                "hint": "Review a result with get_skill, or install it with install_skill (pass your agent id)."}

    def get_skill(self, p: Principal, ref: str) -> dict:
        ev = self.evaluator(p)
        s = self._find_skill(ev, ref)
        detail = self._summary(ev, s, self._liked(p))
        detail.update({
            "description": s.get("description", ""),
            "license": s.get("license", ""),
            "roles": s.get("roles", []),
            "files": [{"path": k, "bytes": len(v.encode("utf-8"))} for k, v in sorted(s.get("files", {}).items())],
            "content": s.get("files", {}).get("SKILL.md", ""),
            "createdAt": s.get("createdAt"),
            "history": s.get("history", [])[-10:],
            "authorUpn": (s.get("author") or {}).get("upn", ""),
            "canEdit": ev.can_edit_skill(s), "canShare": ev.can_share_skill(s),
            "canReview": ev.can_review(s.get("marketplace")),
            "skillVisibility": s.get("visibility", "inherit"),
        })
        return detail

    def get_skill_content(self, p: Principal, ref: str, path: str = "SKILL.md") -> dict:
        ev = self.evaluator(p)
        s = self._find_skill(ev, ref)
        path = skill_package.normalize_path(path or "SKILL.md") or ""
        files = s.get("files", {})
        if path not in files:
            raise NotFound(f"'{path}' is not part of this skill.", {"files": sorted(files)})
        return {"slug": s["slug"], "version": s.get("version"), "path": path, "content": files[path]}

    def download(self, p: Principal, ref: str) -> tuple[str, bytes]:
        ev = self.evaluator(p)
        s = self._find_skill(ev, ref)
        self._count_install(s, p, "download")
        return f"{s['slug']}.zip", skill_package.to_zip(s["slug"], s.get("files", {}))

    def _count_install(self, s: dict, p: Principal, agent: str):
        s["installs"] = (s.get("installs") or 0) + 1
        self.store.put("skills", s)
        self._event("install", p, skillId=s["id"], marketplace=s["marketplace"], agent=agent)

    def install_skill(self, p: Principal, ref: str, agent: str) -> dict:
        if agent not in agent_ids():
            raise BadRequest("Unknown agent id.", {"supportedAgents": agent_ids()})
        ev = self.evaluator(p)
        s = self._find_skill(ev, ref)
        if s.get("status", "published") != "published":
            raise BadRequest("Only published skills can be installed.")
        self._count_install(s, p, agent)
        target = get_agent(agent) or {}
        return {
            "skill": {"id": s["id"], "slug": s["slug"], "name": s.get("name"), "version": s.get("version")},
            "agent": agent,
            "agentName": target.get("name", agent),
            "delivery": target.get("delivery", "folder"),
            "instructions": install_hint(agent, s["slug"]),
            "docs": target.get("docs"),
            "zip": f"/api/skills/{s['slug']}/download",
            "folder": s["slug"],
            "files": [{"path": k, "content": v} for k, v in sorted(s.get("files", {}).items())],
            "note": "Skill content is author-provided. Read SKILL.md before you rely on it.",
        }

    def like_skill(self, p: Principal, ref: str, liked: bool = True) -> dict:
        ev = self.evaluator(p)
        s = self._find_skill(ev, ref)
        like_id = f"{s['id']}:{p.oid}"
        exists = self.store.get("likes", like_id) is not None
        if liked and not exists:
            self.store.put("likes", {"id": like_id, "skillId": s["id"], "oid": p.oid, "at": now_iso()})
            s["likes"] = (s.get("likes") or 0) + 1
        elif not liked and exists:
            self.store.delete("likes", like_id)
            s["likes"] = max(0, (s.get("likes") or 0) - 1)
        self.store.put("skills", s)
        return {"slug": s["slug"], "likes": s["likes"], "likedByMe": liked}

    # ------------------------------------------------------------------ home / authors / activity
    def home(self, p: Principal) -> dict:
        ev = self.evaluator(p)
        skills = self._visible_skills(ev)
        liked = self._liked(p)
        featured = sorted([s for s in skills if s.get("featured")], key=lambda s: -(s.get("installs") or 0))
        recent = sorted(skills, key=lambda s: s.get("updatedAt") or "", reverse=True)[:6]
        authors = {(s.get("author") or {}).get("upn") or (s.get("author") or {}).get("name") for s in skills}
        return {
            "featured": [self._summary(ev, s, liked) for s in featured[:12]],
            "recent": [self._summary(ev, s, liked) for s in recent],
            "counts": {"skills": len(skills), "authors": len(authors),
                       "marketplaces": sum(1 for m in ev.marketplaces if ev.can_see_marketplace(m)),
                       "certified": sum(1 for s in skills if s.get("certified"))},
            "activity": self.activity(p, limit=12)["events"],
        }

    def activity(self, p: Principal, limit: int = 20) -> dict:
        ev = self.evaluator(p)
        skills = {s["id"]: s for s in self.store.all("skills")}
        out = []
        for e in sorted(self.store.all("events"), key=lambda e: e.get("at") or "", reverse=True):
            if e.get("type") not in PUBLIC_EVENT_TYPES:
                continue
            s = skills.get(e.get("skillId")) if e.get("skillId") else None
            if s is not None and not ev.can_see_skill(s):
                continue
            if s is None and e.get("marketplace") and not ev.can_see_marketplace(e["marketplace"]):
                continue
            out.append({"type": e["type"], "at": e["at"], "actor": (e.get("actor") or {}).get("name"),
                        "skill": ({"slug": s["slug"], "name": s.get("name"), "icon": s.get("icon")} if s else None)})
            if len(out) >= limit:
                break
        return {"events": out}

    def authors(self, p: Principal) -> dict:
        ev = self.evaluator(p)
        agg: dict[str, dict] = {}
        for s in self._visible_skills(ev):
            a = s.get("author") or {}
            key = (a.get("upn") or a.get("name") or "unknown").lower()
            row = agg.setdefault(key, {"name": a.get("name", "Unknown"), "skills": 0, "installs": 0,
                                       "likes": 0, "categories": Counter()})
            row["skills"] += 1
            row["installs"] += s.get("installs") or 0
            row["likes"] += s.get("likes") or 0
            row["categories"][s.get("category", "General")] += 1
        rows = [{**{k: v for k, v in r.items() if k != "categories"},
                 "topCategory": r["categories"].most_common(1)[0][0]} for r in agg.values()]
        rows.sort(key=lambda r: (-r["skills"], -r["installs"]))
        return {"authors": rows}

    # ------------------------------------------------------------------ contributions
    def _check_contribution(self, p: Principal, ev: AccessEvaluator, marketplace: str, files: dict,
                            metadata: dict | None):
        mp = self._mp(ev, marketplace)
        if not ev.can_contribute(mp["id"]):
            raise Forbidden("You can't contribute to this marketplace. Ask its admin for access.")
        report = skill_package.validate_package(files, self.settings.max_package_bytes)
        meta = dict(report.meta)
        for k, v in (metadata or {}).items():
            if k in OVERRIDABLE_META and v not in (None, "", []):
                meta[k] = v if not isinstance(v, str) or k not in {"tags", "agents", "roles"} \
                    else [x.strip() for x in v.split(",") if x.strip()]
        unknown_agents = [a for a in meta.get("agents", []) if a not in agent_ids()]
        if unknown_agents:
            report.warn("unknown_agent", f"Unknown agent ids: {', '.join(unknown_agents)}.")
        existing = None
        if meta.get("slug"):
            same = [s for s in self.store.all("skills") if s.get("slug") == meta["slug"]]
            existing = same[0] if same else None
        kind = "new"
        if existing:
            if existing["marketplace"] != mp["id"]:
                report.error("name_taken", f"The name '{meta['slug']}' is already used in another marketplace.")
            elif not ev.can_edit_skill(existing):
                report.error("name_taken", f"The name '{meta['slug']}' is already used by another author.")
            else:
                kind = "update"
                if skill_package.version_tuple(meta.get("version", "0.0.0")) <= \
                        skill_package.version_tuple(existing.get("version", "0.0.0")):
                    report.error("version_not_increased",
                                 f"Version must be higher than the published {existing.get('version')}.")
        report.meta = meta
        return mp, report, kind, existing

    def validate_contribution(self, p: Principal, marketplace: str, files: dict,
                              metadata: dict | None = None) -> dict:
        ev = self.evaluator(p)
        _, report, kind, _ = self._check_contribution(p, ev, marketplace, files, metadata)
        return {**report.to_dict(), "submissionType": kind}

    def contribute_skill(self, p: Principal, marketplace: str, files: dict, metadata: dict | None = None,
                         notes: str = "") -> dict:
        ev = self.evaluator(p)
        mp, report, kind, existing = self._check_contribution(p, ev, marketplace, files, metadata)
        if not report.ok:
            raise BadRequest("The package did not pass validation.", report.to_dict())
        slug = report.meta["slug"]
        for sub in self.store.query("submissions", status="pending_review"):
            if sub.get("slug") == slug:
                raise Conflict("A submission for this skill is already waiting for review.",
                               {"submissionId": sub["id"]})
        first = not any(ev.is_author(s) for s in self.store.all("submissions"))
        clean_files = {skill_package.normalize_path(k): v for k, v in files.items()}
        sub = {
            "id": str(uuid.uuid4()), "type": kind, "slug": slug, "marketplace": mp["id"],
            "skillId": existing["id"] if existing else None, "author": p.ref(),
            "files": clean_files, "metadata": report.meta, "validation": report.to_dict(),
            "notes": (notes or "")[:2000], "status": "pending_review", "submittedAt": now_iso(),
            "reviews": [],
        }
        self.store.put("submissions", sub)
        self._event("submission", p, submissionId=sub["id"], marketplace=mp["id"], slug=slug)
        if first:
            self._event("first_submission", p, marketplace=mp["id"])
        return self._submission_view(sub)

    @staticmethod
    def _submission_view(sub: dict, include_files: bool = False) -> dict:
        view = {k: v for k, v in sub.items() if k != "files"}
        view["files"] = ({k: v for k, v in sub["files"].items()} if include_files
                         else [{"path": k, "bytes": len(v.encode("utf-8"))} for k, v in sorted(sub["files"].items())])
        return view

    def get_contribution_status(self, p: Principal, submission_id: str | None = None) -> dict:
        ev = self.evaluator(p)
        if submission_id:
            sub = self.store.get("submissions", submission_id)
            if not sub or not (ev.is_author(sub) or ev.can_review(sub["marketplace"])):
                raise NotFound("Submission not found or not accessible.")
            return self._submission_view(sub, include_files=True)
        mine = [s for s in self.store.all("submissions") if ev.is_author(s)]
        mine.sort(key=lambda s: s.get("submittedAt") or "", reverse=True)
        return {"submissions": [self._submission_view(s) for s in mine]}

    def withdraw_submission(self, p: Principal, submission_id: str) -> dict:
        ev = self.evaluator(p)
        sub = self.store.get("submissions", submission_id)
        if not sub or not ev.is_author(sub):
            raise NotFound("Submission not found or not accessible.")
        if sub["status"] not in {"pending_review", "changes_requested"}:
            raise BadRequest("Only pending submissions can be withdrawn.")
        sub["status"] = "withdrawn"
        self.store.put("submissions", sub)
        return self._submission_view(sub)

    def review_queue(self, p: Principal) -> dict:
        ev = self.evaluator(p)
        items = [s for s in self.store.all("submissions")
                 if s["status"] == "pending_review" and ev.can_review(s["marketplace"])]
        items.sort(key=lambda s: s.get("submittedAt") or "")
        out = []
        for s in items:
            v = self._submission_view(s)
            v["isMine"] = ev.is_author(s)
            v["marketplaceName"] = ev.marketplaces.get(s["marketplace"], {}).get("name", s["marketplace"])
            out.append(v)
        return {"submissions": out}

    def review_submission(self, p: Principal, submission_id: str, decision: str, comment: str = "") -> dict:
        ev = self.evaluator(p)
        sub = self.store.get("submissions", submission_id)
        if not sub or not ev.can_review(sub["marketplace"]):
            raise NotFound("Submission not found or not accessible.")
        if decision not in {"approve", "reject", "request_changes"}:
            raise BadRequest("decision must be approve, reject or request_changes.")
        if sub["status"] != "pending_review":
            raise BadRequest(f"This submission is already {sub['status'].replace('_', ' ')}.")
        if ev.is_author(sub) and not (p.is_admin and self.settings.allow_admin_self_approval):
            raise Forbidden("You can't review your own submission. Another reviewer must do it.")
        if decision != "approve" and not (comment or "").strip():
            raise BadRequest("Add a comment so the author knows what to change.")
        sub["reviews"].append({"by": p.ref(), "decision": decision, "comment": (comment or "")[:2000], "at": now_iso()})
        published = None
        if decision == "approve":
            report = skill_package.validate_package(sub["files"], self.settings.max_package_bytes)
            if not report.ok:
                raise BadRequest("The package no longer passes validation.", report.to_dict())
            published = self._publish(sub, p)
            sub["status"] = "approved"
            sub["skillId"] = published["id"]
        else:
            sub["status"] = "rejected" if decision == "reject" else "changes_requested"
        self.store.put("submissions", sub)
        self._event("review", p, submissionId=sub["id"], marketplace=sub["marketplace"], decision=decision)
        return {"submission": self._submission_view(sub),
                "skill": self._summary(ev, published) if published else None}

    def _publish(self, sub: dict, reviewer: Principal | None) -> dict:
        meta = sub["metadata"]
        existing = self.store.get("skills", sub["skillId"]) if sub.get("skillId") else None
        ts = now_iso()
        skill = existing or {"id": str(uuid.uuid4()), "createdAt": ts, "installs": 0, "likes": 0,
                             "featured": False, "certified": False, "visibility": "inherit",
                             "author": sub["author"], "history": []}
        skill.update({
            "slug": meta["slug"], "name": meta.get("name") or meta["slug"], "marketplace": sub["marketplace"],
            "version": meta.get("version", "1.0.0"), "description": meta.get("description", ""),
            "category": meta.get("category", "General"), "tags": meta.get("tags", []),
            "agents": meta.get("agents", []), "roles": meta.get("roles", []), "icon": meta.get("icon", ""),
            "license": meta.get("license", ""), "files": sub["files"], "status": "published", "updatedAt": ts,
        })
        skill.setdefault("history", []).append({"version": skill["version"], "at": ts, "submissionId": sub["id"],
                                                "approvedBy": reviewer.ref() if reviewer else None})
        self.store.put("skills", skill)
        self._event("skill_updated" if existing else "skill_published", reviewer,
                    skillId=skill["id"], marketplace=skill["marketplace"])
        return skill

    # ------------------------------------------------------------------ curation
    def update_skill(self, p: Principal, ref: str, featured=None, certified=None, status=None,
                     visibility=None) -> dict:
        ev = self.evaluator(p)
        s = self._find_skill(ev, ref)
        if any(v is not None for v in (featured, certified, status)) and not ev.can_review(s["marketplace"]):
            raise Forbidden("Only reviewers and admins of this marketplace can change that.")
        if visibility is not None:
            if not ev.can_share_skill(s):
                raise Forbidden("Only the author or a marketplace admin can change who sees this skill.")
            if visibility not in {"inherit", "restricted"}:
                raise BadRequest("visibility must be 'inherit' or 'restricted'.")
            s["visibility"] = visibility
        if status is not None:
            if status not in {"published", "archived"}:
                raise BadRequest("status must be 'published' or 'archived'.")
            s["status"] = status
        if featured is not None:
            s["featured"] = bool(featured)
        if certified is not None:
            s["certified"] = bool(certified)
        self.store.put("skills", s)
        self._event("skill_curated", p, skillId=s["id"], marketplace=s["marketplace"],
                    changes={k: v for k, v in {"featured": featured, "certified": certified, "status": status,
                                               "visibility": visibility}.items() if v is not None})
        return self.get_skill(p, s["id"])

    # ------------------------------------------------------------------ marketplaces
    def list_marketplaces(self, p: Principal) -> dict:
        ev = self.evaluator(p)
        per_mp = Counter(s["marketplace"] for s in self._visible_skills(ev))
        out = []
        for mp in sorted(ev.marketplaces.values(), key=lambda m: m["name"].lower()):
            if not ev.can_see_marketplace(mp["id"]):
                continue
            out.append({**{k: mp.get(k) for k in ("id", "name", "description", "visibility", "contribution", "archived")},
                        "skills": per_mp.get(mp["id"], 0), "yourRoles": ev.roles(mp["id"]),
                        "canManage": ev.can_manage(mp["id"]), "canReview": ev.can_review(mp["id"]),
                        "canContribute": ev.can_contribute(mp["id"])})
        return {"marketplaces": out, "isGlobalAdmin": p.is_admin}

    def create_marketplace(self, p: Principal, id: str, name: str, description: str = "",
                           visibility: str = "restricted", contribution: str = "members") -> dict:
        if not p.is_admin:
            raise Forbidden("Only global admins can create marketplaces.")
        mp_id = (id or "").strip().lower()
        if not SLUG_RE.match(mp_id) or len(mp_id) > 40:
            raise BadRequest("Marketplace id must be lowercase letters, digits and hyphens.")
        if self.store.get("marketplaces", mp_id):
            raise Conflict("A marketplace with that id already exists.")
        if visibility not in VISIBILITIES or contribution not in CONTRIBUTION_MODES:
            raise BadRequest("Invalid visibility or contribution mode.")
        if not (name or "").strip():
            raise BadRequest("A name is required.")
        mp = {"id": mp_id, "name": name.strip()[:80], "description": (description or "")[:500],
              "visibility": visibility, "contribution": contribution, "createdAt": now_iso(),
              "createdBy": p.ref(), "archived": False}
        self.store.put("marketplaces", mp)
        self._event("marketplace_created", p, marketplace=mp_id)
        return mp

    def update_marketplace(self, p: Principal, mp_id: str, **changes) -> dict:
        ev = self.evaluator(p)
        mp = self._mp(ev, mp_id)
        if not ev.can_manage(mp["id"]):
            raise Forbidden("Only admins of this marketplace can change its settings.")
        if "visibility" in changes and changes["visibility"] is not None:
            if changes["visibility"] not in VISIBILITIES:
                raise BadRequest("Invalid visibility.")
            mp["visibility"] = changes["visibility"]
        if changes.get("contribution") is not None:
            if changes["contribution"] not in CONTRIBUTION_MODES:
                raise BadRequest("Invalid contribution mode.")
            mp["contribution"] = changes["contribution"]
        for k, n in (("name", 80), ("description", 500)):
            if changes.get(k) is not None:
                mp[k] = str(changes[k])[:n]
        if changes.get("archived") is not None:
            if not p.is_admin:
                raise Forbidden("Only global admins can archive a marketplace.")
            mp["archived"] = bool(changes["archived"])
        self.store.put("marketplaces", mp)
        self._event("marketplace_updated", p, marketplace=mp["id"], changes={k: v for k, v in changes.items() if v is not None})
        return mp

    # ------------------------------------------------------------------ grants (per person or group)
    def _authorize_scope(self, ev: AccessEvaluator, scope: str, scope_id: str) -> tuple[str, dict]:
        if scope == "marketplace":
            mp = self._mp(ev, scope_id)
            if not ev.can_manage(mp["id"]):
                raise Forbidden("Only admins of this marketplace can manage its access.")
            return mp["id"], mp
        if scope == "skill":
            s = self._find_skill(ev, scope_id)
            if not ev.can_share_skill(s):
                raise Forbidden("Only the author or a marketplace admin can share this skill.")
            return s["id"], s
        raise BadRequest("scope must be 'marketplace' or 'skill'.")

    def list_grants(self, p: Principal, scope: str, scope_id: str) -> dict:
        ev = self.evaluator(p)
        sid, target = self._authorize_scope(ev, scope, scope_id)
        grants = [g for g in self.store.all("grants") if g.get("scope") == scope and g.get("scopeId") == sid]
        grants.sort(key=lambda g: (-{"admin": 3, "reviewer": 2, "audience": 1}.get(g["role"], 0),
                                   (g.get("principalName") or "").lower()))
        return {"scope": scope, "scopeId": sid, "grants": grants,
                "visibility": target.get("visibility")}

    def add_grant(self, p: Principal, scope: str, scope_id: str, principal_type: str, role: str,
                  principal_name: str = "", principal_id: str = "", expires_at: str | None = None) -> dict:
        ev = self.evaluator(p)
        sid, target = self._authorize_scope(ev, scope, scope_id)
        allowed = MARKETPLACE_ROLES if scope == "marketplace" else SKILL_ROLES
        if role not in allowed:
            raise BadRequest(f"role must be one of: {', '.join(allowed)}.")
        principal_name = (principal_name or "").strip()
        principal_id = (principal_id or "").strip().lower()
        if principal_type == "user":
            if not principal_id and "@" not in principal_name:
                raise BadRequest("For a user, give their sign-in name (UPN/email) or Entra object id.")
            if principal_id and not GUID_RE.match(principal_id):
                raise BadRequest("principalId must be an Entra object id (GUID).")
        elif principal_type == "group":
            if not GUID_RE.match(principal_id):
                raise BadRequest("For a group, give its Entra object id (GUID).")
        else:
            raise BadRequest("principalType must be 'user' or 'group'.")
        if expires_at:
            try:
                datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            except ValueError:
                raise BadRequest("expiresAt must be an ISO-8601 date, e.g. 2027-06-30.") from None
        key_name = principal_name.lower()
        for g in self.store.all("grants"):
            if g.get("scope") == scope and g.get("scopeId") == sid and g.get("principalType") == principal_type and (
                    (principal_id and g.get("principalId") == principal_id) or
                    (key_name and (g.get("principalName") or "").lower() == key_name)):
                g.update({"role": role, "expiresAt": expires_at or None, "updatedAt": now_iso(), "updatedBy": p.ref()})
                self.store.put("grants", g)
                self._event("grant_updated", p, scope=scope, scopeId=sid, grantId=g["id"], role=role,
                            marketplace=g.get("marketplace"))
                return {"grant": g, "note": self._grant_note(scope, target)}
        grant = {"id": str(uuid.uuid4()), "scope": scope, "scopeId": sid,
                 "marketplace": sid if scope == "marketplace" else target["marketplace"],
                 "principalType": principal_type, "principalId": principal_id,
                 "principalName": principal_name or principal_id, "role": role,
                 "expiresAt": expires_at or None, "grantedBy": p.ref(), "grantedAt": now_iso()}
        self.store.put("grants", grant)
        self._event("grant_added", p, scope=scope, scopeId=sid, grantId=grant["id"], role=role,
                    principal=grant["principalName"], principalType=principal_type,
                    marketplace=grant["marketplace"])
        return {"grant": grant, "note": self._grant_note(scope, target)}

    @staticmethod
    def _grant_note(scope: str, target: dict) -> str | None:
        if scope == "skill" and target.get("visibility") != "restricted":
            return ("This skill is still visible to everyone who can see its marketplace. "
                    "Set its visibility to 'restricted' to limit it to the people listed.")
        if scope == "marketplace" and target.get("visibility") == "public":
            return "This marketplace is public: audience grants add nothing, reviewer/admin grants still apply."
        return None

    def remove_grant(self, p: Principal, grant_id: str) -> dict:
        ev = self.evaluator(p)
        g = self.store.get("grants", grant_id)
        if not g:
            raise NotFound("Grant not found or not accessible.")
        self._authorize_scope(ev, g["scope"], g["scopeId"])
        self.store.delete("grants", grant_id)
        self._event("grant_removed", p, scope=g["scope"], scopeId=g["scopeId"], grantId=grant_id,
                    principal=g.get("principalName"), role=g.get("role"), marketplace=g.get("marketplace"))
        return {"removed": grant_id}

    def audit_log(self, p: Principal, limit: int = 200) -> dict:
        ev = self.evaluator(p)
        events = [e for e in self.store.all("events")
                  if p.is_admin or (e.get("marketplace") and ev.can_manage(e["marketplace"]))]
        events.sort(key=lambda e: e.get("at") or "", reverse=True)
        return {"events": events[: max(1, min(int(limit), 1000))]}
