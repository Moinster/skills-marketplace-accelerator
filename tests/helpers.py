import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
os.environ["SAMPLES_DIR"] = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "samples"))

from app.catalog import MarketplaceService  # noqa: E402
from app.config import Settings  # noqa: E402
from app.seed import dev_principal, seed_if_empty  # noqa: E402
from app.store import MemoryStore  # noqa: E402


def make_service(**overrides):
    settings = Settings(auth_mode="dev", store="memory", **overrides)
    store = MemoryStore()
    seed_if_empty(store, settings)
    return MarketplaceService(store, settings), store


def who(upn):
    return dev_principal(upn)


ADMIN = "admin@contoso.dev"
RILEY = "riley.reviewer@contoso.dev"
MARIA = "maria.finance@contoso.dev"
SAM = "sam.seller@contoso.dev"
JORDAN = "jordan.newhire@contoso.dev"


def skill_files(name="team-standup-notes", version="1.0.0", body="1. Collect updates.\n2. Summarize blockers.\n"):
    return {"SKILL.md": f"""---
name: {name}
description: Summarizes the daily standup into blockers, progress and asks. Use when the user says "standup notes".
license: MIT
metadata:
  version: {version}
  category: Productivity
  tags: [standup, meetings]
  agents: [copilot-cowork]
---

# Standup notes

{body}"""}
