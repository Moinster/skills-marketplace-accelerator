"""Load sample marketplaces and skills on first start (and dev personas in AUTH_MODE=dev)."""
from __future__ import annotations

import json
import os
import uuid

from . import skill_package
from .catalog import now_iso
from .config import Settings
from .principal import Principal
from .store import Store

SAMPLES_DIR = os.environ.get("SAMPLES_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "samples"))
if not os.path.isdir(SAMPLES_DIR):
    SAMPLES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "samples"))


def _seed_file() -> dict:
    with open(os.path.join(SAMPLES_DIR, "seed.json"), encoding="utf-8") as fh:
        return json.load(fh)


def read_package(folder: str) -> dict[str, str]:
    files = {}
    for root, _, names in os.walk(folder):
        for n in names:
            full = os.path.join(root, n)
            rel = os.path.relpath(full, folder).replace(os.sep, "/")
            with open(full, encoding="utf-8") as fh:
                files[rel] = fh.read()
    return files


def dev_personas() -> list[dict]:
    data = _seed_file()["dev"]
    groups = data["groups"]
    return [{**p, "groups": [groups.get(g, g) for g in p.get("groups", [])]} for p in data["personas"]]


def dev_principal(upn: str) -> Principal | None:
    for p in dev_personas():
        if p["upn"].lower() == (upn or "").lower():
            return Principal(oid=p["oid"], upn=p["upn"], name=p["name"], groups=frozenset(p["groups"]),
                             group_source="token", is_admin=bool(p.get("admin")), identity_source="dev")
    return None


def seed_if_empty(store: Store, settings: Settings) -> bool:
    if not settings.seed_sample_data or store.count("marketplaces") > 0:
        return False
    data = _seed_file()
    ts = now_iso()
    for mp in data["marketplaces"]:
        store.put("marketplaces", {**mp, "name": mp["name"].replace("{org}", settings.org_name),
                                   "createdAt": ts, "archived": False})
    slug_to_id = {}
    for entry in data["skills"]:
        files = read_package(os.path.join(SAMPLES_DIR, "skills", entry["slug"]))
        report = skill_package.validate_package(files)
        if not report.ok:
            raise RuntimeError(f"Sample skill {entry['slug']} is invalid: {report.errors}")
        m = report.meta
        sid = str(uuid.uuid4())
        slug_to_id[entry["slug"]] = sid
        store.put("skills", {
            "id": sid, "slug": m["slug"], "name": m["name"], "marketplace": entry["marketplace"],
            "version": m["version"], "description": m["description"], "category": m["category"],
            "tags": m["tags"], "agents": m["agents"], "roles": m["roles"], "icon": m["icon"],
            "license": m["license"], "files": files, "status": "published",
            "visibility": entry.get("visibility", "inherit"), "featured": entry.get("featured", False),
            "certified": entry.get("certified", False), "installs": entry.get("installs", 0),
            "likes": entry.get("likes", 0), "author": data["author"], "createdAt": ts, "updatedAt": ts,
            "history": [{"version": m["version"], "at": ts, "submissionId": None, "approvedBy": None}],
        })
        store.put("events", {"id": str(uuid.uuid4()), "type": "skill_published", "at": ts,
                             "actor": data["author"], "skillId": sid, "marketplace": entry["marketplace"]})
    if settings.auth_mode == "dev":
        groups = data["dev"]["groups"]
        for g in data["dev"]["grants"]:
            g = dict(g)
            if g["scope"] == "skill":
                g["marketplace"] = next(e["marketplace"] for e in data["skills"] if e["slug"] == g["scopeId"])
                g["scopeId"] = slug_to_id[g["scopeId"]]
            else:
                g["marketplace"] = g["scopeId"]
            if g["principalType"] == "group":
                g["principalId"] = groups.get(g["principalId"], g["principalId"])
            g.setdefault("principalId", "")
            store.put("grants", {"id": str(uuid.uuid4()), "grantedAt": ts, "grantedBy": data["author"],
                                 "expiresAt": g.pop("expiresAt", None), **g})
    return True
