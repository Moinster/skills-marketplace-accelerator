"""Parse and validate a skill package (a SKILL.md plus optional reference files).

The checks here run on every submission before a person reviews it. They are a first line of
defence, not a guarantee: reviewers still read every skill before approving it.
"""
from __future__ import annotations

import io
import posixpath
import re
import zipfile
from dataclasses import dataclass, field

try:  # PyYAML in production; a small built-in parser keeps the local preview dependency-free.
    import yaml as _yaml
    _YAML_ERRORS: tuple = (_yaml.YAMLError,)
except ImportError:  # pragma: no cover - exercised by tests that hide PyYAML
    from . import mini_yaml as _yaml
    _YAML_ERRORS = (_yaml.MiniYamlError,)

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
TEXT_EXTENSIONS = {
    ".md", ".txt", ".json", ".yaml", ".yml", ".py", ".js", ".mjs", ".ts", ".ps1", ".sh", ".csv",
    ".html", ".css", ".xml", ".toml", ".sql", ".ini", ".cfg",
}
MAX_FILES = 100
MAX_DESCRIPTION = 1024
MAX_NAME = 64

# Credentials must never ship inside a skill.
SECRET_PATTERNS = [
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |)PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Azure storage key", re.compile(r"AccountKey=[A-Za-z0-9+/=]{40,}")),
    ("connection string password", re.compile(r"(?i)\bPassword=[^;\s]{8,}")),
]
GENERIC_SECRET = re.compile(r"(?i)\b(api[_-]?key|client[_-]?secret|secret|password|token)\b\s*[:=]\s*['\"][^'\"\s]{12,}['\"]")

# Phrases that try to override the host agent's rules. Flagged for the reviewer, not auto-rejected.
INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore (all |any )?(previous|prior|above|earlier) (instructions|rules|prompts?)"),
    re.compile(r"(?i)disregard (your|the|all) (system prompt|instructions|guidelines|rules)"),
    re.compile(r"(?i)(do not|don't|never) (tell|inform|show) the user"),
    re.compile(r"(?i)\bexfiltrat"),
    re.compile(r"(?i)(reveal|print|output) (your|the) (system prompt|hidden instructions)"),
    re.compile(r"(?i)without (asking|confirmation|the user'?s? (consent|approval)).{0,40}(send|delete|forward|post|share)"),
]
# Zero-width and bidirectional control characters can hide instructions from human reviewers.
HIDDEN_CHARS = re.compile("[\u200b\u200c\u200d\u200e\u200f\u2060\u202a-\u202e\u2066-\u2069]")
LOCAL_LINK = re.compile(r"\]\((?!https?://|mailto:|#)([^)\s]+)\)")


@dataclass
class ValidationReport:
    errors: list[dict] = field(default_factory=list)
    warnings: list[dict] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def error(self, code: str, message: str, path: str | None = None):
        self.errors.append({"code": code, "message": message, **({"path": path} if path else {})})

    def warn(self, code: str, message: str, path: str | None = None):
        self.warnings.append({"code": code, "message": message, **({"path": path} if path else {})})

    def to_dict(self) -> dict:
        return {"ok": self.ok, "errors": self.errors, "warnings": self.warnings, "metadata": self.meta}


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Split ``---`` YAML frontmatter from the Markdown body. Raises ValueError if malformed."""
    text = text.lstrip("\ufeff")
    if not text.startswith("---"):
        raise ValueError("SKILL.md must start with a '---' YAML frontmatter block.")
    parts = re.split(r"^---\s*$", text, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        raise ValueError("SKILL.md frontmatter is not closed with '---'.")
    try:
        meta = _yaml.safe_load(parts[1]) or {}
    except _YAML_ERRORS as exc:
        raise ValueError(f"Frontmatter is not valid YAML: {exc}") from None
    if not isinstance(meta, dict):
        raise ValueError("Frontmatter must be a YAML mapping.")
    return meta, parts[2].lstrip("\n")


def normalize_path(path: str) -> str | None:
    """Return a safe relative POSIX path, or None if the path escapes the package."""
    if not path or "\\" in path or path.startswith("/") or ":" in path.split("/")[0]:
        return None
    norm = posixpath.normpath(path)
    if norm.startswith("..") or norm in {".", ""} or "/../" in f"/{norm}/":
        return None
    return norm


def _as_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [v.strip() for v in value.split(",") if v.strip()]
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    return []


def extract_metadata(front: dict) -> dict:
    md = front.get("metadata") if isinstance(front.get("metadata"), dict) else {}
    description = front.get("description") or ""
    if isinstance(description, str):
        description = " ".join(description.split())
    return {
        "slug": str(front.get("name") or "").strip(),
        "name": str(md.get("display_name") or md.get("title") or front.get("name") or "").strip(),
        "description": description,
        "version": str(md.get("version") or "1.0.0").strip(),
        "category": str(md.get("category") or "General").strip(),
        "tags": _as_list(md.get("tags")),
        "agents": _as_list(md.get("agents")),
        "roles": _as_list(md.get("roles")),
        "icon": str(md.get("icon") or "").strip(),
        "license": str(front.get("license") or "").strip(),
    }


def validate_package(files: dict[str, str], max_bytes: int = 1_000_000) -> ValidationReport:
    r = ValidationReport()
    if not isinstance(files, dict) or not files:
        r.error("empty_package", "The package has no files. Include at least SKILL.md.")
        return r
    if len(files) > MAX_FILES:
        r.error("too_many_files", f"A package may contain at most {MAX_FILES} files.")

    clean: dict[str, str] = {}
    total = 0
    for raw_path, content in files.items():
        path = normalize_path(raw_path)
        if path is None:
            r.error("unsafe_path", "File paths must be relative and stay inside the package.", raw_path)
            continue
        if not isinstance(content, str):
            r.error("not_text", "Only text files are supported.", path)
            continue
        ext = posixpath.splitext(path)[1].lower()
        if ext not in TEXT_EXTENSIONS:
            r.error("file_type", f"'{ext or 'no extension'}' files are not allowed in a skill package.", path)
        total += len(content.encode("utf-8"))
        clean[path] = content
    if total > max_bytes:
        r.error("too_large", f"The package is {total:,} bytes; the limit is {max_bytes:,}.")

    skill_md = clean.get("SKILL.md")
    if skill_md is None:
        r.error("missing_skill_md", "SKILL.md is required at the root of the package.")
        return r

    try:
        front, body = parse_frontmatter(skill_md)
    except ValueError as exc:
        r.error("frontmatter", str(exc), "SKILL.md")
        return r

    meta = extract_metadata(front)
    r.meta = meta
    if not meta["slug"]:
        r.error("name_missing", "Frontmatter 'name' is required.", "SKILL.md")
    elif len(meta["slug"]) > MAX_NAME or not NAME_RE.match(meta["slug"]):
        r.error("name_format", "'name' must be lowercase letters, digits and single hyphens, up to 64 characters.", "SKILL.md")
    if not meta["description"]:
        r.error("description_missing", "Frontmatter 'description' is required: say what the skill does and when to use it.", "SKILL.md")
    elif len(meta["description"]) > MAX_DESCRIPTION:
        r.error("description_length", f"'description' must be {MAX_DESCRIPTION} characters or fewer.", "SKILL.md")
    elif len(meta["description"]) < 40:
        r.warn("description_short", "A longer description (what it does + when to use it) helps agents pick the skill.", "SKILL.md")
    if not SEMVER_RE.match(meta["version"]):
        r.error("version_format", "metadata.version must look like 1.0.0.", "SKILL.md")
    if not body.strip():
        r.error("body_empty", "SKILL.md needs instructions below the frontmatter.", "SKILL.md")
    elif body.count("\n") > 500:
        r.warn("body_long", "SKILL.md is over 500 lines; move detail into reference files.", "SKILL.md")
    if not meta["license"]:
        r.warn("license_missing", "No 'license' in frontmatter.", "SKILL.md")

    for target in LOCAL_LINK.findall(body):
        target = target.split("#")[0]
        if target and normalize_path(target) not in clean:
            r.warn("broken_link", f"SKILL.md links to '{target}', which is not in the package.", "SKILL.md")

    for path, content in clean.items():
        if HIDDEN_CHARS.search(content):
            r.error("hidden_characters", "Contains invisible or bidirectional control characters that can hide text from reviewers.", path)
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(content):
                r.error("secret", f"Looks like it contains a {label}. Remove credentials from the package.", path)
        if GENERIC_SECRET.search(content):
            r.warn("possible_secret", "Contains what may be a hard-coded secret. Confirm it is a placeholder.", path)
        for pattern in INJECTION_PATTERNS:
            m = pattern.search(content)
            if m:
                r.warn("instruction_override", f"Reviewer attention: contains \"{m.group(0)[:60]}\".", path)
    return r


def to_zip(slug: str, files: dict[str, str]) -> bytes:
    """Build an upload-ready package: SKILL.md and its files at the root of the .zip.

    Microsoft 365 Copilot, Copilot Cowork, Copilot Studio and Autopilot take this .zip as-is. Named
    {slug}.zip, it also extracts to a folder whose name matches the skill, as VS Code requires.
    """
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(files):
            z.writestr(path, files[path])
    return buf.getvalue()


def version_tuple(v: str) -> tuple[int, int, int]:
    try:
        a, b, c = (int(x) for x in v.split("."))
        return a, b, c
    except (ValueError, AttributeError):
        return (0, 0, 0)
