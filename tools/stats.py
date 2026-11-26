#!/usr/bin/env python3
"""Laufzeit- und Token-Statistik je Agent, je Bewerbung und gesamt.

Aufruf aus der Repository-Wurzel (macOS/Linux: python3, Windows: py -3):

    python3 tools/stats.py <uid>    → {app}/work/stats.json + {app}/output/statistik.md
    python3 tools/stats.py --all    → registry/stats.csv + registry/statistik.md

Quellen:
  - Laufzeit, Agent, Modell: `orca orchestration worker-show` je Dispatch-ID aus
    {app}/meta.json → process.steps.*.dispatch_ids (ohne Orca: Zeitstempel der Sitzung)
  - Tokens: Sitzungsdateien der Agenten. Ein Worker wird über die Orca-Präambel
    seiner ersten Nachricht ("Your task ID is: <task>") eindeutig zugeordnet.
      Claude Code: $CLAUDE_CONFIG_DIR bzw. ~/.claude/projects/*/*.jsonl
      Codex:       $CODEX_HOME bzw. ~/.codex/sessions/**/rollout-*.jsonl
  - Coordinator: Claude-Sitzung, deren Befehle Worker mit Specs dieser UID
    starten. Gezählt werden nur Nachrichten im Zeitraum der Bewerbung; führt ein
    Coordinator mehrere Bewerbungen gleichzeitig, ist die Zuordnung angenähert.

Token-Felder (normalisiert über alle Anbieter):
  input        neue Eingabe-Tokens (ohne Cache)
  cache_write  in den Cache geschriebene Eingabe-Tokens
  cache_read   aus dem Cache gelesene Eingabe-Tokens
  output       Ausgabe-Tokens (inkl. Reasoning/Thinking)
  total        Summe aller vier

Exit-Code immer 0; Probleme stehen in "warnings".
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, app_dir, emit, read_json, write_text_atomic  # noqa: E402

STEP_ORDER = ["analyst", "matching", "researcher", "writer", "humanizer", "reviewer", "mail_writer"]
STEP_LABEL = {"analyst": "Analyst", "matching": "Matching", "researcher": "Researcher",
              "writer": "Writer", "humanizer": "Humanizer", "reviewer": "Reviewer",
              "mail_writer": "Mail Writer", "coordinator": "Coordinator"}
TOKEN_KEYS = ["input", "cache_write", "cache_read", "output", "total"]
PREAMBLE = re.compile(r"Your task ID is: (task_[0-9a-f]+)")


# --------------------------------------------------------------------------
# Zeit
# --------------------------------------------------------------------------

def parse_ts(value) -> dt.datetime | None:
    """ISO mit Z/Offset, 'YYYY-MM-DD HH:MM:SS' (Orca, UTC) oder Millisekunden."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return dt.datetime.fromtimestamp(value / (1000 if value > 1e11 else 1), dt.timezone.utc)
    s = str(value).strip().replace(" ", "T")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def fmt_duration(seconds) -> str:
    if seconds is None:
        return "–"
    seconds = int(round(seconds))
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def fmt_int(n) -> str:
    return "–" if n is None else f"{int(n):,}".replace(",", ".")


# --------------------------------------------------------------------------
# Orca
# --------------------------------------------------------------------------

def worker_show(dispatch_id: str) -> dict | None:
    orca = shutil.which("orca")
    if not orca:
        return None
    try:
        p = subprocess.run([orca, "orchestration", "worker-show", "--environment", "local",
                            "--dispatch", dispatch_id, "--json", "--full"],
                           capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace")
        data = json.loads(p.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    r = data.get("result") or {}
    d, w = r.get("dispatch") or {}, r.get("worker") or {}
    eff = ((w.get("startOptions") or {}).get("launch") or {}).get("effective") or {}
    return {"task_id": d.get("taskId") or d.get("task_id"),
            "status": d.get("status"),
            "started": parse_ts(d.get("dispatchedAt") or d.get("createdAt")),
            "finished": parse_ts(d.get("completedAt")),
            "agent": eff.get("agent") or (w.get("startOptions") or {}).get("agent"),
            "model": eff.get("model")}


# --------------------------------------------------------------------------
# Sitzungsdateien
# --------------------------------------------------------------------------

def claude_files(since: dt.datetime | None):
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    return _recent(base.glob("*/*.jsonl"), since)


def codex_files(since: dt.datetime | None):
    base = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"
    return _recent(base.glob("**/rollout-*.jsonl"), since)


def _recent(paths, since):
    limit = (since - dt.timedelta(minutes=15)).timestamp() if since else 0
    out = []
    for p in paths:
        try:
            if p.stat().st_mtime >= limit:
                out.append(p)
        except OSError:
            pass
    return out


def first_user_text(path: Path, max_lines: int = 60) -> str:
    """Text der ersten Benutzer-Nachricht (Claude- und Codex-Format)."""
    try:
        with path.open(encoding="utf-8", errors="replace") as fh:
            for i, line in enumerate(fh):
                if i >= max_lines:
                    break
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if o.get("type") == "user":  # Claude
                    c = (o.get("message") or {}).get("content")
                    if isinstance(c, list):
                        c = " ".join(str(x.get("text") or x.get("content") or "") for x in c if isinstance(x, dict))
                    return str(c or "")
                pl = o.get("payload") or {}
                if o.get("type") == "response_item" and pl.get("role") == "user":  # Codex
                    texts = [x.get("text", "") for x in pl.get("content") or [] if isinstance(x, dict)]
                    t = " ".join(texts)
                    if "Your task ID is:" in t:
                        return t
                if o.get("type") == "event_msg" and pl.get("type") == "user_message":
                    return str(pl.get("message") or "")
    except OSError:
        pass
    return ""


class SessionIndex:
    """Ordnet Task-IDs ihren Sitzungsdateien zu (einmal pro Lauf eingelesen)."""

    def __init__(self, since):
        self.by_task: dict[str, list[tuple[str, Path]]] = {}
        self.claude_all = claude_files(since)
        for kind, files in (("claude", self.claude_all), ("codex", codex_files(since))):
            for f in files:
                m = PREAMBLE.search(first_user_text(f))
                if m:
                    self.by_task.setdefault(m.group(1), []).append((kind, f))


def empty_tokens():
    return {k: 0 for k in TOKEN_KEYS}


def claude_usage(files, window=None) -> tuple[dict, dict]:
    """Summe über eindeutige Nachrichten-IDs; optional nur im Zeitfenster."""
    seen, tok, extra = set(), empty_tokens(), {"web_requests": 0, "first": None, "last": None, "models": set()}
    for f in files:
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"assistant"' not in line or '"usage"' not in line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if o.get("type") != "assistant":
                    continue
                msg = o.get("message") or {}
                ts = parse_ts(o.get("timestamp"))
                if window and ts and not (window[0] <= ts <= window[1]):
                    continue
                # Werkzeugaufrufe WebSearch/WebFetch (stehen je Inhaltsblock in eigener Zeile)
                for block in msg.get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "tool_use" \
                            and block.get("name") in ("WebSearch", "WebFetch") and block.get("id") not in seen:
                        seen.add(block.get("id"))
                        extra["web_requests"] += 1
                mid = msg.get("id") or o.get("uuid")
                if mid in seen:
                    continue
                seen.add(mid)
                u = msg.get("usage") or {}
                tok["input"] += u.get("input_tokens") or 0
                tok["cache_write"] += u.get("cache_creation_input_tokens") or 0
                tok["cache_read"] += u.get("cache_read_input_tokens") or 0
                tok["output"] += u.get("output_tokens") or 0
                if msg.get("model"):
                    extra["models"].add(msg["model"])
                if ts:
                    extra["first"] = min(extra["first"] or ts, ts)
                    extra["last"] = max(extra["last"] or ts, ts)
    tok["total"] = tok["input"] + tok["cache_write"] + tok["cache_read"] + tok["output"]
    return tok, extra


def codex_usage(files) -> tuple[dict, dict]:
    tok, extra = empty_tokens(), {"web_requests": 0, "first": None, "last": None, "models": set()}
    for f in files:
        last = None
        try:
            with f.open(encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        o = json.loads(line)
                    except ValueError:
                        continue
                    ts = parse_ts(o.get("timestamp"))
                    if ts:
                        extra["first"] = min(extra["first"] or ts, ts)
                        extra["last"] = max(extra["last"] or ts, ts)
                    pl = o.get("payload") or {}
                    if pl.get("type") == "token_count" and (pl.get("info") or {}).get("total_token_usage"):
                        last = pl["info"]["total_token_usage"]
                    if o.get("type") == "turn_context" and pl.get("model"):
                        extra["models"].add(pl["model"])
                    if pl.get("type") in ("web_search_call", "web_search_end"):
                        extra["web_requests"] += 1
        except OSError:
            continue
        if last:
            cached = last.get("cached_input_tokens") or 0
            tok["input"] += max((last.get("input_tokens") or 0) - cached, 0)
            tok["cache_read"] += cached
            tok["cache_write"] += last.get("cache_write_input_tokens") or 0
            tok["output"] += last.get("output_tokens") or 0
    tok["total"] = tok["input"] + tok["cache_write"] + tok["cache_read"] + tok["output"]
    return tok, extra


def coordinator_files(uid: str, index: SessionIndex) -> list[Path]:
    worker_files = {f for lst in index.by_task.values() for _, f in lst}
    pat = re.compile(r"worker-start.{0,600}?applications/" + re.escape(uid) + r"/work/specs/")
    out = []
    for f in index.claude_all:
        if f in worker_files:
            continue
        try:
            with f.open(encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if '"tool_use"' in line and "worker-start" in line and pat.search(line):
                        out.append(f)
                        break
        except OSError:
            pass
    return out


# --------------------------------------------------------------------------
# Statistik je Bewerbung
# --------------------------------------------------------------------------

def app_stats(uid: str) -> dict:
    app = app_dir(uid)
    meta = read_json(app / "meta.json")
    res = {"schema_version": 1, "uid": uid, "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "company": None, "position": None, "rows": [], "by_role": {}, "coordinator": None,
           "totals": {}, "warnings": []}
    if not meta:
        res["warnings"].append(f"{app}/meta.json fehlt oder ist ungültig")
        return res
    res["company"] = (meta.get("company") or {}).get("name")
    res["position"] = (meta.get("position") or {}).get("title")
    created = parse_ts(meta.get("created"))
    index = SessionIndex(created)
    steps = (meta.get("process") or {}).get("steps") or {}

    for step in STEP_ORDER + [s for s in steps if s not in STEP_ORDER]:
        for n, did in enumerate((steps.get(step) or {}).get("dispatch_ids") or [], start=1):
            info = worker_show(did) or {}
            row = {"role": step, "round": n, "dispatch_id": did, "task_id": info.get("task_id"),
                   "agent": info.get("agent"), "model": info.get("model"), "status": info.get("status"),
                   "started": None, "finished": None, "seconds": None,
                   "tokens": None, "web_requests": None, "transcripts": []}
            files = index.by_task.get(info.get("task_id") or "", [])
            if files:
                kind = files[0][0]
                tok, extra = (claude_usage if kind == "claude" else codex_usage)([f for _, f in files])
                row["tokens"], row["web_requests"] = tok, extra["web_requests"]
                row["transcripts"] = [str(f) for _, f in files]
                row["agent"] = row["agent"] or kind
                if not row["model"] and extra["models"]:
                    row["model"] = sorted(extra["models"])[0]
                info.setdefault("started", None)
                start = info.get("started") or extra["first"]
                end = info.get("finished") or extra["last"]
            else:
                start, end = info.get("started"), info.get("finished")
                res["warnings"].append(f"{step} R{n} ({did}): keine Sitzungsdatei gefunden – Tokens unbekannt")
            if start and end:
                row["started"], row["finished"] = start.isoformat(), end.isoformat()
                row["seconds"] = round((end - start).total_seconds(), 1)
            res["rows"].append(row)

    # Coordinator (Zeitraum der Bewerbung)
    ends = [parse_ts(r["finished"]) for r in res["rows"] if r["finished"]]
    window_end = max(ends + [t for t in [parse_ts(meta.get("updated"))] if t], default=None)
    cfiles = coordinator_files(uid, index)
    if cfiles and created and window_end:
        tok, extra = claude_usage(cfiles, window=(created - dt.timedelta(minutes=5), window_end + dt.timedelta(minutes=5)))
        res["coordinator"] = {"role": "coordinator", "tokens": tok, "web_requests": extra["web_requests"],
                              "model": sorted(extra["models"])[0] if extra["models"] else None,
                              "seconds": round((extra["last"] - extra["first"]).total_seconds(), 1)
                              if extra["first"] and extra["last"] else None,
                              "transcripts": [str(f) for f in cfiles]}
    else:
        res["warnings"].append("Coordinator-Sitzung nicht gefunden – Coordinator-Tokens nicht enthalten")

    # Aggregation je Rolle
    for r in res["rows"]:
        agg = res["by_role"].setdefault(r["role"], {"runs": 0, "seconds": 0.0, "tokens": empty_tokens(), "web_requests": 0})
        agg["runs"] += 1
        agg["seconds"] += r["seconds"] or 0
        agg["web_requests"] += r["web_requests"] or 0
        for k in TOKEN_KEYS:
            agg["tokens"][k] += (r["tokens"] or {}).get(k, 0)

    workers_tok = empty_tokens()
    for agg in res["by_role"].values():
        for k in TOKEN_KEYS:
            workers_tok[k] += agg["tokens"][k]
    all_tok = dict(workers_tok)
    if res["coordinator"]:
        for k in TOKEN_KEYS:
            all_tok[k] += res["coordinator"]["tokens"][k]
    starts = [parse_ts(r["started"]) for r in res["rows"] if r["started"]]
    res["totals"] = {
        "worker_runs": len(res["rows"]),
        "agent_seconds": round(sum(r["seconds"] or 0 for r in res["rows"]), 1),
        "wall_seconds": round((max(ends) - min(starts)).total_seconds(), 1) if starts and ends else None,
        "lifecycle_seconds": round((window_end - created).total_seconds(), 1) if created and window_end else None,
        "tokens_workers": workers_tok,
        "tokens_coordinator": res["coordinator"]["tokens"] if res["coordinator"] else None,
        "tokens_all": all_tok,
        "web_requests": sum(r["web_requests"] or 0 for r in res["rows"]),
    }
    return res


def app_markdown(s: dict) -> str:
    t = s["totals"]
    out = io.StringIO()
    w = out.write
    w(f"# Statistik – Bewerbung {s['uid']}\n\n")
    w(f"{s.get('company') or '–'} · {s.get('position') or '–'}  \nErzeugt: {s['generated']} (tools/stats.py)\n\n")
    w("## Gesamt\n\n| Kennzahl | Wert |\n| --- | ---: |\n")
    w(f"| Worker-Läufe | {t.get('worker_runs', 0)} |\n")
    w(f"| Laufzeit aller Worker (Summe) | {fmt_duration(t.get('agent_seconds'))} |\n")
    w(f"| Durchlaufzeit erster Start → letzter Abschluss | {fmt_duration(t.get('wall_seconds'))} |\n")
    w(f"| Gesamtdauer inkl. Rückfragen (Anlage → letzte Änderung) | {fmt_duration(t.get('lifecycle_seconds'))} |\n")
    w(f"| Tokens Worker | {fmt_int((t.get('tokens_workers') or {}).get('total'))} |\n")
    w(f"| Tokens Coordinator | {fmt_int((t.get('tokens_coordinator') or {}).get('total'))} |\n")
    w(f"| **Tokens gesamt** | **{fmt_int((t.get('tokens_all') or {}).get('total'))}** |\n")
    w(f"| Web-Abrufe (Suche/Seiten) | {t.get('web_requests', 0)} |\n\n")

    w("## Je Agent\n\n| Agent | Läufe | Laufzeit | Eingabe | Cache-Schreiben | Cache-Lesen | Ausgabe | Tokens gesamt |\n")
    w("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n")
    roles = [r for r in STEP_ORDER if r in s["by_role"]] + [r for r in s["by_role"] if r not in STEP_ORDER]
    for role in roles:
        a = s["by_role"][role]
        tk = a["tokens"]
        w(f"| {STEP_LABEL.get(role, role)} | {a['runs']} | {fmt_duration(a['seconds'])} | {fmt_int(tk['input'])} | "
          f"{fmt_int(tk['cache_write'])} | {fmt_int(tk['cache_read'])} | {fmt_int(tk['output'])} | {fmt_int(tk['total'])} |\n")
    if s.get("coordinator"):
        c = s["coordinator"]["tokens"]
        w(f"| Coordinator¹ | – | {fmt_duration(s['coordinator'].get('seconds'))} | {fmt_int(c['input'])} | "
          f"{fmt_int(c['cache_write'])} | {fmt_int(c['cache_read'])} | {fmt_int(c['output'])} | {fmt_int(c['total'])} |\n")
    w("\n## Einzelne Läufe\n\n| Agent | Runde | Agent-CLI | Modell | Start (UTC) | Laufzeit | Ausgabe-Tokens | Tokens gesamt |\n")
    w("| --- | ---: | --- | --- | --- | ---: | ---: | ---: |\n")
    for r in s["rows"]:
        tk = r["tokens"] or {}
        start = (r["started"] or "–")[:19].replace("T", " ")
        w(f"| {STEP_LABEL.get(r['role'], r['role'])} | {r['round']} | {r['agent'] or '–'} | {r['model'] or '–'} | "
          f"{start} | {fmt_duration(r['seconds'])} | {fmt_int(tk.get('output'))} | {fmt_int(tk.get('total'))} |\n")
    w("\nEingabe = neue Eingabe-Tokens ohne Cache; Ausgabe enthält Reasoning/Thinking.  \n")
    if s.get("coordinator"):
        w("¹ Coordinator: Nachrichten seiner Sitzung im Zeitraum dieser Bewerbung. Laufen mehrere "
          "Bewerbungen gleichzeitig in einem Coordinator, ist die Zuordnung angenähert.\n")
    if s["warnings"]:
        w("\n## Hinweise\n\n" + "".join(f"- {x}\n" for x in s["warnings"]))
    return out.getvalue()


# --------------------------------------------------------------------------
# Gesamtübersicht
# --------------------------------------------------------------------------

def all_stats() -> dict:
    rows, by_role = [], {}
    for f in sorted((ROOT / "applications").glob("*/work/stats.json")):
        s = read_json(f)
        if not s:
            continue
        t = s.get("totals") or {}
        rows.append({"uid": s["uid"], "company": s.get("company"), "position": s.get("position"),
                     "worker_runs": t.get("worker_runs"), "agent_seconds": t.get("agent_seconds"),
                     "wall_seconds": t.get("wall_seconds"),
                     "tokens_workers": (t.get("tokens_workers") or {}).get("total"),
                     "tokens_coordinator": (t.get("tokens_coordinator") or {}).get("total"),
                     "tokens_all": (t.get("tokens_all") or {}).get("total")})
        for role, a in (s.get("by_role") or {}).items():
            g = by_role.setdefault(role, {"apps": 0, "runs": 0, "seconds": 0.0, "tokens": 0})
            g["apps"] += 1
            g["runs"] += a["runs"]
            g["seconds"] += a["seconds"]
            g["tokens"] += a["tokens"]["total"]

    buf = io.StringIO()
    cols = list(rows[0].keys()) if rows else ["uid"]
    wr = csv.DictWriter(buf, fieldnames=cols, quoting=csv.QUOTE_NONNUMERIC, lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
    write_text_atomic(ROOT / "registry/stats.csv", buf.getvalue())

    md = io.StringIO()
    w = md.write
    w("# Statistik – alle Bewerbungen\n\nErzeugt von tools/stats.py --all aus applications/*/work/stats.json\n\n")
    w("| UID | Firma | Worker-Läufe | Laufzeit Worker | Durchlauf | Tokens gesamt |\n| --- | --- | ---: | ---: | ---: | ---: |\n")
    for r in rows:
        w(f"| {r['uid']} | {r['company'] or '–'} | {r['worker_runs']} | {fmt_duration(r['agent_seconds'])} | "
          f"{fmt_duration(r['wall_seconds'])} | {fmt_int(r['tokens_all'])} |\n")
    tot_s = sum(r["agent_seconds"] or 0 for r in rows)
    tot_t = sum(r["tokens_all"] or 0 for r in rows)
    w(f"| **Summe** | {len(rows)} Bewerbungen | {sum(r['worker_runs'] or 0 for r in rows)} | **{fmt_duration(tot_s)}** | – | **{fmt_int(tot_t)}** |\n\n")
    w("## Durchschnitt je Agent (pro Bewerbung)\n\n| Agent | Läufe/Bewerbung | Laufzeit/Bewerbung | Tokens/Bewerbung |\n| --- | ---: | ---: | ---: |\n")
    for role in [r for r in STEP_ORDER if r in by_role] + [r for r in by_role if r not in STEP_ORDER]:
        g = by_role[role]
        n = g["apps"] or 1
        w(f"| {STEP_LABEL.get(role, role)} | {g['runs'] / n:.1f} | {fmt_duration(g['seconds'] / n)} | {fmt_int(g['tokens'] / n)} |\n")
    write_text_atomic(ROOT / "registry/statistik.md", md.getvalue())
    return {"ok": True, "applications": len(rows), "agent_seconds": tot_s, "tokens_all": tot_t,
            "files": ["registry/stats.csv", "registry/statistik.md"]}


def main(argv) -> dict:
    if argv == ["--all"]:
        return all_stats()
    if len(argv) != 1:
        return {"ok": False, "errors": ["Aufruf: stats.py <uid> | stats.py --all"]}
    uid = argv[0]
    s = app_stats(uid)
    app = app_dir(uid)
    write_text_atomic(app / "work/stats.json", json.dumps(s, ensure_ascii=False, indent=2, default=str) + "\n")
    write_text_atomic(app / "output/statistik.md", app_markdown(s))
    t = s["totals"]
    return {"ok": True, "uid": uid, "files": [f"applications/{uid}/work/stats.json", f"applications/{uid}/output/statistik.md"],
            "worker_runs": t.get("worker_runs"), "agent_seconds": t.get("agent_seconds"),
            "wall_seconds": t.get("wall_seconds"), "tokens_all": (t.get("tokens_all") or {}).get("total"),
            "warnings": s["warnings"]}


if __name__ == "__main__":
    try:
        result = main(sys.argv[1:])
    except Exception as exc:  # niemals abbrechen
        result = {"ok": False, "errors": [f"{type(exc).__name__}: {exc}"]}
    emit(result)
    sys.exit(0)
