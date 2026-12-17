"""A tiny YAML-subset parser used only when PyYAML is not installed.

It exists so the local preview (``python -m app.devserver``) runs on a clean Python install with
no packages. It understands the frontmatter shapes skills use: ``key: value`` pairs, nested
mappings by indentation, ``- item`` lists, ``[a, b]`` flow lists, quoted strings, and ``>``/``|``
block scalars. Production installs PyYAML (see requirements.txt) and never use this module.
"""
from __future__ import annotations

import re


class MiniYamlError(ValueError):
    pass


_KEY_RE = re.compile(r"^([A-Za-z0-9_.\-]+)\s*:(?:\s+(.*))?$")


def _strip_comment(value: str) -> str:
    if value[:1] in {'"', "'"}:
        return value
    return re.split(r"\s+#", value, maxsplit=1)[0].rstrip()


def _scalar(raw: str):
    value = _strip_comment(raw.strip())
    if value == "":
        return None
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        inner = value[1:-1]
        if value[0] == "'":
            return inner.replace("''", "'")
        return re.sub(r'\\(["\\nt])', lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), inner)
    if value.startswith("[") and value.endswith("]"):
        body = value[1:-1].strip()
        if not body:
            return []
        return [_scalar(part) for part in _split_flow(body)]
    if value.startswith("{"):
        raise MiniYamlError("Inline {} mappings are not supported without PyYAML.")
    low = value.lower()
    if low in {"true", "yes", "on"}:
        return True
    if low in {"false", "no", "off"}:
        return False
    if low in {"null", "~"}:
        return None
    if re.fullmatch(r"[-+]?\d+", value):
        return int(value)
    if re.fullmatch(r"[-+]?\d+\.\d+", value):
        return float(value)
    return value


def _split_flow(body: str) -> list[str]:
    parts, buf, quote = [], "", ""
    for ch in body:
        if quote:
            buf += ch
            if ch == quote:
                quote = ""
        elif ch in {'"', "'"}:
            quote, buf = ch, buf + ch
        elif ch == ",":
            parts.append(buf)
            buf = ""
        else:
            buf += ch
    parts.append(buf)
    return [p.strip() for p in parts if p.strip()]


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def safe_load(text: str):
    if "\t" in text:
        text = text.replace("\t", "    ")
    lines = [ln.rstrip("\r") for ln in text.split("\n")]
    pos, result = _parse_block(lines, 0, 0)
    for ln in lines[pos:]:
        if ln.strip() and not ln.strip().startswith("#"):
            raise MiniYamlError(f"Unexpected content: {ln.strip()[:60]}")
    return result


def _skip_blank(lines: list[str], pos: int) -> int:
    while pos < len(lines) and (not lines[pos].strip() or lines[pos].strip().startswith("#")):
        pos += 1
    return pos


def _parse_block(lines: list[str], pos: int, indent: int):
    pos = _skip_blank(lines, pos)
    if pos >= len(lines):
        return pos, None
    if lines[pos].strip().startswith("- ") or lines[pos].strip() == "-":
        return _parse_list(lines, pos, _indent(lines[pos]))
    return _parse_map(lines, pos, _indent(lines[pos]))


def _parse_list(lines: list[str], pos: int, indent: int):
    out = []
    while True:
        pos = _skip_blank(lines, pos)
        if pos >= len(lines) or _indent(lines[pos]) != indent:
            return pos, out
        stripped = lines[pos].strip()
        if not (stripped.startswith("- ") or stripped == "-"):
            return pos, out
        item = stripped[1:].strip()
        if _KEY_RE.match(item) and not item.startswith(("'", '"')):
            raise MiniYamlError("Lists of mappings are not supported without PyYAML.")
        if item:
            out.append(_scalar(item))
            pos += 1
        else:
            pos, child = _parse_block(lines, pos + 1, indent + 1)
            out.append(child)


def _parse_map(lines: list[str], pos: int, indent: int):
    out: dict = {}
    while True:
        pos = _skip_blank(lines, pos)
        if pos >= len(lines):
            return pos, out
        line = lines[pos]
        cur = _indent(line)
        if cur < indent:
            return pos, out
        if cur > indent:
            raise MiniYamlError(f"Unexpected indentation: {line.strip()[:60]}")
        match = _KEY_RE.match(line.strip())
        if not match:
            raise MiniYamlError(f"Expected 'key: value', got: {line.strip()[:60]}")
        key, raw = match.group(1), (match.group(2) or "").strip()
        pos += 1
        if raw[:1] in {">", "|"}:
            pos, out[key] = _block_scalar(lines, pos, indent, raw)
        elif _strip_comment(raw) == "":
            nxt = _skip_blank(lines, pos)
            if nxt < len(lines) and (_indent(lines[nxt]) > indent or
                                     (_indent(lines[nxt]) == indent and lines[nxt].strip().startswith("- "))):
                pos, out[key] = _parse_block(lines, nxt, indent + 1)
            else:
                out[key] = None
        else:
            out[key] = _scalar(raw)


def _block_scalar(lines: list[str], pos: int, indent: int, header: str):
    style, chomp = header[0], header[1:2]
    body: list[str] = []
    block_indent = None
    while pos < len(lines):
        line = lines[pos]
        if line.strip() == "":
            body.append("")
            pos += 1
            continue
        cur = _indent(line)
        if cur <= indent:
            break
        if block_indent is None:
            block_indent = cur
        body.append(line[block_indent:] if cur >= block_indent else line.strip())
        pos += 1
    while body and body[-1] == "":
        body.pop()
    if style == "|":
        text = "\n".join(body)
    else:
        paras, cur_para = [], []
        for ln in body:
            if ln == "":
                paras.append(" ".join(cur_para))
                cur_para = []
            else:
                cur_para.append(ln)
        paras.append(" ".join(cur_para))
        text = "\n".join(paras)
    if chomp != "-" and text:
        text += "\n"
    return pos, text
