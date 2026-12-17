"""Keyword ranking over name, tags, description, category and author.

Deliberately dependency-free. Swap in Azure AI Search later by replacing ``rank``.
"""
from __future__ import annotations

import re

STOPWORDS = {"a", "an", "and", "the", "of", "for", "to", "in", "on", "my", "me", "with", "by", "or", "is"}
WEIGHTS = {"Name": 3.0, "Tags": 2.0, "Description": 1.0, "Category": 1.0, "Author": 0.5}


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    out = []
    for w in words:
        if w in STOPWORDS or len(w) < 2:
            continue
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]  # light plural folding: "meetings" -> "meeting"
        out.append(w)
    return out


def _fields(skill: dict) -> dict[str, str]:
    return {
        "Name": f"{skill.get('name', '')} {skill.get('slug', '')}".lower(),
        "Tags": " ".join(skill.get("tags") or []).lower(),
        "Description": (skill.get("description") or "").lower(),
        "Category": (skill.get("category") or "").lower(),
        "Author": ((skill.get("author") or {}).get("name") or "").lower(),
    }


def rank(skills: list[dict], query: str) -> list[tuple[float, list[str], dict]]:
    terms = tokenize(query)
    if not terms:
        return []
    phrase = " ".join(terms)
    max_score = sum(WEIGHTS.values()) * len(terms) + 2.0
    results = []
    for s in skills:
        f = _fields(s)
        score, matched = 0.0, []
        for field_name, text in f.items():
            hits = sum(1 for t in terms if t in text)
            if hits:
                score += WEIGHTS[field_name] * hits
                matched.append(field_name)
        if phrase and phrase in re.sub(r"[^a-z0-9]+", " ", f["Name"]):
            score += 2.0
        if score > 0:
            results.append((round(score / max_score, 2), matched, s))
    results.sort(key=lambda r: (-r[0], -(r[2].get("installs") or 0), r[2].get("name", "")))
    return results
