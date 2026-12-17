"""Build the read-only GitHub Pages demo into a folder (default: _site).

    python scripts/build_pages.py [--out _site]

Pages can only serve static files, so this script runs the real marketplace service in memory with
the sample data, asks it every question the web app asks as each demo persona, and saves the answers.
src/web/demo.js then answers the web app from those files. Permissions shown in the demo therefore
come from the same code that runs in Azure. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
os.environ.update({"AUTH_MODE": "dev", "STORE": "memory", "SEED_SAMPLE_DATA": "true"})
os.environ.setdefault("ORG_NAME", "Contoso")
os.environ.setdefault("PRODUCT_NAME", "Skills Marketplace")

from app.agents import agent_ids  # noqa: E402
from app.api import Api  # noqa: E402
from app.auth import Authenticator  # noqa: E402
from app.catalog import MarketplaceService  # noqa: E402
from app.config import load_settings  # noqa: E402
from app.seed import dev_personas, seed_if_empty  # noqa: E402
from app.store import create_store  # noqa: E402

BASE = "https://your-marketplace.example.com"
BANNER = ("Read-only demo on GitHub Pages: sample data and demo personas (avatar menu, top right). "
          "Deploy to Azure for the full app with sign-in, contributions, reviews and the MCP server.")


def fresh_api() -> Api:
    """A new in-memory marketplace with only the sample data, so one persona never sees another's clicks."""
    settings = load_settings()
    store = create_store(settings)
    seed_if_empty(store, settings)
    return Api(MarketplaceService(store, settings), settings, Authenticator(settings))


def build(out: str) -> dict:
    api = fresh_api()
    web = os.path.join(ROOT, "src", "web")

    if os.path.isdir(out):
        shutil.rmtree(out)
    shutil.copytree(web, out)
    open(os.path.join(out, ".nojekyll"), "w").close()
    with open(os.path.join(out, "index.html"), encoding="utf-8") as fh:
        html = fh.read()
    html = html.replace('<script src="md.js"></script>', '<script src="demo.js"></script>\n  <script src="md.js"></script>')
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    os.makedirs(os.path.join(out, "demo", "zips"), exist_ok=True)

    def call(method, path, upn=None, query=None, body=None):
        nonlocal api
        raw = json.dumps(body).encode() if body is not None else b""
        # Lower-case key: the API reads headers as a case-insensitive mapping.
        r = api.handle(method, path, query or {}, raw, {"x-dev-user": upn} if upn else {}, BASE)
        if r.content_type and "json" not in r.content_type:
            return r.status, r.payload()
        return r.status, json.loads(r.payload() or b"null")

    _, config = call("GET", "/api/config")
    config.update({"demo": True, "demoBanner": BANNER, "mcpUrl": f"{BASE}/mcp"})
    stats = {"personas": 0, "responses": 0, "zips": 0}
    zips_done: set[str] = set()

    for i, persona in enumerate(dev_personas()):
        upn = persona["upn"]
        api = fresh_api()
        bundle: dict[str, dict] = {}
        installs: list[str] = []

        def save(key, method, path, query=None, body=None):
            status, data = call(method, path, upn, query, body)
            bundle[key] = {"status": status, "body": data}
            return status, data

        for p in ["/api/me/access", "/api/home", "/api/categories", "/api/marketplaces", "/api/authors",
                  "/api/reviews", "/api/contributions/mine"]:
            save(f"GET {p}", "GET", p)
        save("GET /api/audit?limit=200", "GET", "/api/audit", {"limit": "200"})
        status, skills = save("GET /api/skills", "GET", "/api/skills", {"limit": "1000"})
        for s in (skills or {}).get("results", []):
            slug = s["slug"]
            st, detail = save(f"GET /api/skills/{slug}", "GET", f"/api/skills/{slug}")
            for f in (detail or {}).get("files", []):
                save(f"GET /api/skills/{slug}/files/{f['path']}", "GET", f"/api/skills/{slug}/files/{f['path']}")
            save(f"GET /api/skills/{slug}/grants", "GET", f"/api/skills/{slug}/grants")
            installs.append(slug)
            if slug not in zips_done:
                st, data = call("GET", f"/api/skills/{slug}/download", upn)
                if st == 200:
                    with open(os.path.join(out, "demo", "zips", f"{slug}.zip"), "wb") as fh:
                        fh.write(data)
                    zips_done.add(slug)
        for m in (bundle["GET /api/marketplaces"]["body"] or {}).get("marketplaces", []):
            save(f"GET /api/marketplaces/{m['id']}/grants", "GET", f"/api/marketplaces/{m['id']}/grants")
        mine = bundle["GET /api/contributions/mine"]["body"] or {}
        for c in mine.get("submissions", mine.get("contributions", [])) if isinstance(mine, dict) else []:
            if c.get("id"):
                save(f"GET /api/contributions/{c['id']}", "GET", f"/api/contributions/{c['id']}")

        # Install answers last: each one counts an install, which must not change the snapshots above.
        for slug in installs:
            for agent in agent_ids():
                save(f"POST /api/skills/{slug}/install {agent}", "POST", f"/api/skills/{slug}/install", body={"agent": agent})

        with open(os.path.join(out, "demo", f"persona-{i}.json"), "w", encoding="utf-8") as fh:
            json.dump(bundle, fh, separators=(",", ":"))
        config.setdefault("demoBundles", {})[upn] = f"demo/persona-{i}.json"
        stats["personas"] += 1
        stats["responses"] += len(bundle)

    with open(os.path.join(out, "demo", "config.json"), "w", encoding="utf-8") as fh:
        json.dump(config, fh, indent=1)
    stats["zips"] = len(zips_done)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=os.path.join(ROOT, "_site"))
    args = parser.parse_args()
    stats = build(os.path.abspath(args.out))
    print(f"Built GitHub Pages demo in {args.out}: {stats['personas']} personas, "
          f"{stats['responses']} saved responses, {stats['zips']} skill packages.")


if __name__ == "__main__":
    main()
