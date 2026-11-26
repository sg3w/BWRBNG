"""Gemeinsame Hilfsfunktionen für tools/render.py und tools/stats.py.

Nur Python-Standardbibliothek (3.9+), damit die Werkzeuge auf macOS, Linux und
Windows ohne Installation laufen. YAML wird mit PyYAML gelesen, falls
vorhanden, sonst mit einem kleinen Parser für die hier verwendete Teilmenge
(Mappings, Listen, Inline-Listen, Block-Skalare | und >-, Kommentare).
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def app_dir(uid: str) -> Path:
    if not re.fullmatch(r"[0-9]{8}-[0-9a-f]{6}", uid or ""):
        raise ValueError(f"Ungültige UID: {uid!r}")
    return ROOT / "applications" / uid


def read_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_text_atomic(path: Path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def emit(result: dict) -> None:
    """Ergebnis als JSON ausgeben. Die Werkzeuge beenden sich immer mit 0;
    ob etwas schiefging, steht in result["ok"] / result["errors"]."""
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


# --------------------------------------------------------------------------
# YAML
# --------------------------------------------------------------------------

def load_yaml(path: Path):
    text = Path(path).read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        return yaml.safe_load(text)
    except ImportError:
        return _MiniYaml(text).parse()


def _strip_comment(line: str) -> str:
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _scalar(v: str):
    v = v.strip()
    if v == "" or v in ("~", "null", "Null", "NULL"):
        return None
    if v[0] in "\"'" and v[-1] == v[0] and len(v) >= 2:
        s = v[1:-1]
        return s.replace('\\"', '"').replace("\\n", "\n") if v[0] == '"' else s.replace("''", "'")
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [_scalar(x) for x in _split_flow(inner)] if inner else []
    if v in ("true", "True", "yes"):
        return True
    if v in ("false", "False", "no"):
        return False
    if re.fullmatch(r"[-+]?\d+", v):
        return int(v)
    if re.fullmatch(r"[-+]?\d*\.\d+", v):
        return float(v)
    return v


def _split_flow(s: str):
    parts, cur, quote = [], [], None
    for ch in s:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            cur.append(ch)
        elif ch == ",":
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return [p.strip() for p in parts]


class _MiniYaml:
    def __init__(self, text: str):
        self.raw = text.splitlines()
        self.i = 0

    def parse(self):
        return self._block(0)

    def _peek(self):
        while self.i < len(self.raw):
            line = self.raw[self.i]
            body = _strip_comment(line)
            if body.strip():
                return len(line) - len(line.lstrip(" ")), body.strip()
            self.i += 1
        return None

    def _block(self, indent):
        nxt = self._peek()
        if nxt is None or nxt[0] < indent:
            return None
        if nxt[1].startswith("- ") or nxt[1] == "-":
            return self._seq(nxt[0])
        return self._map(nxt[0])

    def _block_scalar(self, style, parent_indent):
        lines = []
        self.i += 1
        block_indent = None
        while self.i < len(self.raw):
            line = self.raw[self.i]
            if line.strip() == "":
                lines.append("")
                self.i += 1
                continue
            ind = len(line) - len(line.lstrip(" "))
            if ind <= parent_indent:
                break
            block_indent = ind if block_indent is None else block_indent
            lines.append(line[block_indent:])
            self.i += 1
        while lines and lines[-1] == "":
            lines.pop()
        if style.startswith(">"):
            text = " ".join(l.strip() for l in lines if l.strip())
        else:
            text = "\n".join(lines) + "\n"
        return text.rstrip("\n") if style.endswith("-") else text

    def _value(self, rest, indent):
        if rest in ("|", "|-", ">", ">-"):
            return self._block_scalar(rest, indent)
        self.i += 1
        if rest == "":
            return self._block(indent + 1)
        return _scalar(rest)

    def _map(self, indent):
        result = {}
        while True:
            nxt = self._peek()
            if nxt is None or nxt[0] != indent or nxt[1].startswith("- "):
                return result
            key, _, rest = nxt[1].partition(":")
            result[_scalar(key)] = self._value(rest.strip(), indent)

    def _seq(self, indent):
        result = []
        while True:
            nxt = self._peek()
            if nxt is None or nxt[0] != indent or not nxt[1].startswith("-"):
                return result
            item = nxt[1][1:].strip()
            if re.match(r"^[^\"'\[][^:]*:(\s|$)", item):
                # "- key: value" → Mapping, weitere Schlüssel eingerückt
                self.raw[self.i] = " " * (indent + 2) + item
                result.append(self._map(indent + 2))
            else:
                result.append(self._value(item, indent))
