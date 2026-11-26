#!/usr/bin/env python3
"""Übersicht registry/applications.csv aus allen applications/*/meta.json erzeugen.

Ersetzt den jq-Befehl aus STORAGE.md für Systeme ohne jq; Spalten wie
registry/index.jq. Aufruf: python3 tools/index.py   (Windows: py -3 tools/index.py)
Exit-Code immer 0, Ergebnis als JSON.
"""
from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, emit, read_json, write_text_atomic  # noqa: E402

COLUMNS = [
    ("uid", lambda m: m.get("uid")),
    ("created", lambda m: m.get("created")),
    ("updated", lambda m: m.get("updated")),
    ("state", lambda m: m.get("state")),
    ("type", lambda m: m.get("application_type")),
    ("company", lambda m: g(m, "company", "name")),
    ("website", lambda m: g(m, "company", "website")),
    ("intermediary", lambda m: g(m, "company", "intermediary")),
    ("position", lambda m: g(m, "position", "title")),
    ("reference", lambda m: g(m, "position", "reference_number")),
    ("language", lambda m: m.get("language")),
    ("channel", lambda m: g(m, "channel", "method")),
    ("deadline", lambda m: g(m, "channel", "deadline")),
    ("source", lambda m: g(m, "input", "source")),
    ("input_sha256", lambda m: g(m, "input", "sha256")),
    ("recommendation", lambda m: g(m, "result", "recommendation")),
    ("fit_score", lambda m: g(m, "result", "fit_score")),
    ("fit_band", lambda m: g(m, "result", "fit_band")),
    ("score_must_percent", lambda m: g(m, "result", "score_must_percent")),
    ("research_status", lambda m: g(m, "result", "research_status")),
    ("red_flags_high", lambda m: g(m, "result", "red_flags_high")),
    ("review_rounds", lambda m: len(g(m, "process", "review_rounds") or [])),
    ("review_approved", lambda m: g(m, "result", "review_approved")),
    ("letter_format", lambda m: g(m, "result", "letter", "format")),
    ("letter_pages", lambda m: g(m, "result", "letter", "pages")),
    ("pdf", lambda m: g(m, "result", "pdf")),
    ("cv", lambda m: g(m, "result", "cv", "path")),
    ("agent_minutes", lambda m: int(g(m, "result", "stats", "agent_seconds") // 60)
        if g(m, "result", "stats", "agent_seconds") else None),
    ("tokens_all", lambda m: g(m, "result", "stats", "tokens_all")),
    ("submitted_at", lambda m: g(m, "submission", "submitted_at")),
    ("outcome_note", lambda m: g(m, "outcome", "note")),
    ("path", lambda m: f"applications/{m.get('uid')}"),
]


def g(d, *keys):
    for k in keys:
        if not isinstance(d, dict):
            return None
        d = d.get(k)
    return d


def cell(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    return v


def main() -> dict:
    metas = [m for m in (read_json(p) for p in sorted((ROOT / "applications").glob("*/meta.json"))) if m]
    metas.sort(key=lambda m: m.get("created") or "")
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_NONNUMERIC, lineterminator="\n")
    w.writerow([c for c, _ in COLUMNS])
    for m in metas:
        w.writerow([cell(f(m)) for _, f in COLUMNS])
    write_text_atomic(ROOT / "registry/applications.csv", buf.getvalue())
    return {"ok": True, "applications": len(metas), "file": "registry/applications.csv"}


if __name__ == "__main__":
    try:
        result = main()
    except Exception as exc:
        result = {"ok": False, "errors": [f"{type(exc).__name__}: {exc}"]}
    emit(result)
    sys.exit(0)
