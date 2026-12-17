from __future__ import annotations

import json
import os
from functools import lru_cache

_PATH = os.path.join(os.path.dirname(__file__), "agents.json")


@lru_cache(maxsize=1)
def agent_catalog() -> list[dict]:
    with open(os.environ.get("AGENTS_FILE", _PATH), encoding="utf-8") as fh:
        return json.load(fh)["agents"]


def agent_ids() -> list[str]:
    return [a["id"] for a in agent_catalog()]


def get_agent(agent: str) -> dict | None:
    return next((a for a in agent_catalog() if a["id"] == agent), None)


def install_hint(agent: str, slug: str) -> str:
    a = get_agent(agent)
    if a is None:
        return f"Save the {slug} folder (SKILL.md plus its files) where your app loads Agent Skills."
    return a["install"].replace("{slug}", slug)
