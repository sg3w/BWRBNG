#!/usr/bin/env python3
"""Anschreiben und Lebenslauf ausgeben – als PDF oder, falls keine PDF-Engine
verfügbar ist bzw. alle scheitern, als Markdown. Es gibt IMMER ein Ergebnis.

Aufruf aus der Repository-Wurzel (macOS/Linux: python3, Windows: py -3):

    python3 tools/render.py letter <uid>     Anschreiben → {app}/output/anschreiben.pdf|md
    python3 tools/render.py cv <uid>         zentralen Lebenslauf → {app}/output/lebenslauf.pdf|md kopieren
                                             (fehlt er, wird er einmalig erzeugt)
    python3 tools/render.py cv <uid> --regenerate   zentralen Lebenslauf neu erzeugen und kopieren
    python3 tools/render.py cv --central     nur den zentralen Lebenslauf erzeugen
                                             → applications/_lebenslauf/Lebenslauf_<Name>.pdf|md

Ausgabe: JSON auf stdout (auch in {app}/work/render-<art>.json). Exit-Code ist
immer 0; Erfolg und Probleme stehen in "ok", "format", "errors".

Seitenprüfung (nur Anschreiben):
  - Typst: exakte Messung über Metadaten in layout/typst/letter.typ
  - LaTeX: Seitenzahl aus der PDF
  - Markdown: Schätzung über config/pdf.yaml → one_page.max_words
  "fits_one_page": false → "shorten_percent" sagt, um wie viel der Text
  ungefähr kürzer werden muss.

Einstellungen: config/pdf.yaml.
"""
from __future__ import annotations

import datetime as dt
import math
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, app_dir, emit, load_yaml, read_json, write_text_atomic  # noqa: E402

TIMEOUT = 600  # Sekunden je Engine-Lauf (tectonic lädt beim ersten Mal Pakete)

MONTHS_DE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
             "August", "September", "Oktober", "November", "Dezember"]


# --------------------------------------------------------------------------
# Hilfen
# --------------------------------------------------------------------------

def slug(text: str) -> str:
    text = (text or "").replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    text = text.replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")


def run(cmd: list[str]) -> tuple[bool, str]:
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                           timeout=TIMEOUT, encoding="utf-8", errors="replace")
        msg = (p.stderr or "") + (p.stdout or "")
        return p.returncode == 0, msg.strip()[-2000:]
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"{type(e).__name__}: {e}"


def pdf_page_count(path: Path) -> int | None:
    """Seitenzahl aus dem Seitenbaum der PDF (ohne Bibliothek). None, wenn nicht lesbar."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    import zlib

    chunks = [data]
    # Objekt-Streams (PDF 1.5+, z. B. tectonic/xdvipdfmx) sind komprimiert: entpacken
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        try:
            chunks.append(zlib.decompress(m.group(1)))
        except zlib.error:
            pass
    counts = []
    for c in chunks:
        counts += [int(x) for x in re.findall(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", c)]
        counts += [int(x) for x in re.findall(rb"/Count\s+(\d+)[^>]*?/Type\s*/Pages\b", c)]
    if counts:
        return max(counts)
    pages = sum(len(re.findall(rb"/Type\s*/Page\b(?!s)", c)) for c in chunks)
    return pages or None


def strip_comments(md: str) -> str:
    return re.sub(r"<!--.*?-->", "", md, flags=re.S)


def split_letter(md: str) -> tuple[str | None, str]:
    """application.md → (Betreff, Text ab Anrede)."""
    lines = strip_comments(md).replace("\r", "").split("\n")
    subject = None
    for i, l in enumerate(lines):
        if l.strip().startswith("Betreff:"):
            subject = l.strip()[len("Betreff:"):].strip()
            del lines[i]
            break
    return subject, "\n".join(lines).strip()


def count_words(text: str) -> int:
    return len(re.findall(r"\w[\w\-–.,%€]*", text))


def date_text(lang: str) -> str:
    d = dt.date.today()
    if lang == "de":
        return f"{d.day}. {MONTHS_DE[d.month - 1]} {d.year}"
    return d.strftime("%-d %B %Y") if sys.platform != "win32" else d.strftime("%d %B %Y").lstrip("0")


def postal_address(research: dict | None) -> dict | None:
    pa = ((research or {}).get("identity") or {}).get("postal_address")
    return pa if pa and pa.get("confidence") in ("high", "medium") else None


def recipient_lines(analysis: dict, research: dict | None = None) -> list[str]:
    """Anschrift: 1. aus der Anzeige, 2. aus research.json (high/medium), 3. nur Ort."""
    c, p = analysis.get("company") or {}, analysis.get("contact") or {}
    pa = None if c.get("address") else postal_address(research)
    out = []
    org = (pa or {}).get("name") or c.get("intermediary") or c.get("name")
    if org:
        out.append(org)
    if pa and pa.get("department"):
        out.append(pa["department"])
    if p.get("name"):
        out.append(f"{p['salutation']} {p['name']}" if p.get("salutation") else p["name"])
    if c.get("address"):
        out += [l for l in c["address"].split("\n") if l.strip()]
    elif pa:
        out += [pa["street"], f"{pa['postal_code']} {pa['city']}"]
        if pa.get("country") not in (None, "DE", "Deutschland"):
            out.append(pa["country"].upper())
    elif c.get("location"):
        out.append(c["location"])
    return out


# --------------------------------------------------------------------------
# Engines
# --------------------------------------------------------------------------

def engine_order(cfg: dict) -> list[str]:
    e = cfg.get("engine", "auto")
    if e == "none":
        return []
    if e == "auto":
        return list(cfg.get("auto_order") or ["typst", "latex"])
    return [e]


def latex_engine(cfg: dict) -> str | None:
    lc = cfg.get("latex") or {}
    wanted = lc.get("pdf_engine", "auto")
    order = lc.get("pdf_engine_order") or ["lualatex", "xelatex", "tectonic"]
    for e in ([wanted] if wanted != "auto" else order):
        if shutil.which(e):
            return e
    return None


def typst_measure(uid: str, template: str) -> dict | None:
    """Messpunkte aus letter.typ lesen (typst eval ab 0.14, sonst typst query)."""
    import json
    extra = ["--input", "research=1"] if (app_dir(uid) / "work/research.json").exists() else []
    for cmd in (
        ["typst", "eval", "query(<letter-end>).first().value", "--in", template,
         "--root", ".", "--input", f"uid={uid}", *extra, "--format", "json"],
        ["typst", "query", "--root", ".", "--input", f"uid={uid}", *extra, template,
         "<letter-end>", "--field", "value", "--one"],
    ):
        ok, out = run(cmd)
        if ok:
            m = re.search(r"\{.*\}", out, re.S)
            if m:
                try:
                    end = json.loads(m.group(0))
                except ValueError:
                    continue
                start = None
                ok2, out2 = run([c.replace("<letter-end>", "<letter-body-start>") for c in cmd])
                m2 = re.search(r"\{.*\}", out2, re.S) if ok2 else None
                if m2:
                    try:
                        start = json.loads(m2.group(0))
                    except ValueError:
                        pass
                return {"end": end, "start": start}
    return None


def render_typst(kind: str, uid: str | None, out: Path, cfg: dict) -> tuple[bool, str]:
    tc = cfg.get("typst") or {}
    template = tc.get("template" if kind == "letter" else "cv_template") or \
        ("layout/typst/letter.typ" if kind == "letter" else "layout/typst/cv.typ")
    cmd = ["typst", "compile", "--root", "."]
    if uid:
        cmd += ["--input", f"uid={uid}"]
        if (app_dir(uid) / "work/research.json").exists():
            cmd += ["--input", "research=1"]
    if tc.get("font_path"):
        cmd += ["--font-path", tc["font_path"]]
    cmd += [template, str(out.relative_to(ROOT))]
    return run(cmd)


def render_latex(kind: str, uid: str | None, out: Path, cfg: dict) -> tuple[bool, str]:
    lc = cfg.get("latex") or {}
    eng = latex_engine(cfg)
    rel = str(out.relative_to(ROOT))
    if kind == "letter":
        cmd = ["pandoc", f"applications/{uid}/output/application.md",
               "--from", "markdown+hard_line_breaks",
               "--metadata-file", "profile/contact.yaml", "-M", f"uid={uid}",
               "-V", f"fontsize={lc.get('font_size') or '11pt'}",
               "--lua-filter", lc.get("filter") or "layout/latex/letter.lua",
               "--template", lc.get("template") or "layout/latex/letter.latex",
               f"--pdf-engine={eng}", "-o", rel]
        if not (cfg.get("typography") or {}).get("justify", True):
            cmd += ["-V", "raggedright=true"]
    else:
        me = load_yaml(ROOT / "profile/contact.yaml") or {}
        cmd = ["pandoc", "profile/cv.md", "--from", "markdown",
               "-M", f"title=Lebenslauf {me.get('name', '')}", "-V", "lang=de-DE",
               "-V", "geometry:margin=2cm", "-V", f"fontsize={lc.get('font_size') or '11pt'}",
               f"--pdf-engine={eng}", "-o", rel]
    if lc.get("font"):
        cmd += ["-V", f"mainfont={lc['font']}" if kind == "cv" else f"font={lc['font']}"]
    return run(cmd)


def available(engine: str, cfg: dict) -> tuple[bool, str]:
    if engine == "typst":
        return (bool(shutil.which("typst")), "typst nicht im PATH")
    if engine == "latex":
        if not shutil.which("pandoc"):
            return False, "pandoc nicht im PATH"
        return (latex_engine(cfg) is not None, "keine LaTeX-Engine (lualatex/xelatex/tectonic) im PATH")
    if engine == "google_docs":
        return False, "needs_agent: Google Docs wird vom Coordinator mit Drive-Werkzeugen erzeugt"
    return False, f"unbekannte Engine {engine}"


# --------------------------------------------------------------------------
# Markdown-Fallback
# --------------------------------------------------------------------------

def fill(template: str, values: dict) -> str:
    """{{platzhalter}} ersetzen; Zeilen mit leerem Platzhalter allein entfallen."""
    out = []
    for line in template.split("\n"):
        keys = re.findall(r"\{\{(\w+)\}\}", line)
        if keys and all(not values.get(k) for k in keys) and re.fullmatch(r"[\s*_#]*(\{\{\w+\}\}[\s*_]*)+", line):
            continue
        out.append(re.sub(r"\{\{(\w+)\}\}", lambda m: str(values.get(m.group(1)) or ""), line))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"


def md_template(name: str) -> str:
    return (ROOT / "layout/markdown" / name).read_text(encoding="utf-8")


def markdown_letter(uid: str, reason: str) -> str:
    app = app_dir(uid)
    me = load_yaml(ROOT / "profile/contact.yaml") or {}
    analysis = read_json(app / "work/analysis.json", {}) or {}
    subject, body = split_letter((app / "output/application.md").read_text(encoding="utf-8"))
    lang = analysis.get("language") or "de"
    sender = " · ".join(x for x in [me.get("name"), me.get("street"),
                                     f"{me.get('postal_code', '')} {me.get('city', '')}".strip(),
                                     me.get("phone"), me.get("email")] if x)
    body_md = re.sub(r"(?<=\S)\n(?=\S)", "  \n", body)  # einzelne Umbrüche erhalten
    return fill(md_template("letter.md"), {
        "reason": reason, "sender_line": sender,
        "recipient_lines": "  \n".join(recipient_lines(analysis, read_json(app / "work/research.json"))),
        "city": me.get("city", ""), "date": date_text(lang),
        "subject": subject, "body": body_md})


def markdown_cv(reason: str) -> str:
    me = load_yaml(ROOT / "profile/contact.yaml") or {}
    cv = strip_comments((ROOT / "profile/cv.md").read_text(encoding="utf-8"))
    cv = re.sub(r"(?m)^# .*$\n?", "", cv, count=1).strip()
    contact = " · ".join(x for x in [me.get("street"), f"{me.get('postal_code', '')} {me.get('city', '')}".strip(),
                                      me.get("phone"), me.get("email"), me.get("website")] if x)
    return fill(md_template("cv.md"), {
        "reason": reason, "name": me.get("name"), "headline": me.get("headline"),
        "contact_line": contact, "cv_body": cv})


# --------------------------------------------------------------------------
# Ablauf
# --------------------------------------------------------------------------

def produce(kind: str, uid: str | None, stem: str, cfg: dict, res: dict) -> None:
    """Engines der Reihe nach versuchen, sonst Markdown. Schreibt Ergebnis in res."""
    pdf = ROOT / f"{stem}.pdf"
    md = ROOT / f"{stem}.md"
    pdf.parent.mkdir(parents=True, exist_ok=True)

    reasons = []
    for engine in engine_order(cfg):
        ok_av, why = available(engine, cfg)
        if not ok_av:
            res["attempts"].append({"engine": engine, "ok": False, "reason": why})
            reasons.append(f"{engine}: {why}")
            continue
        renderer = render_typst if engine == "typst" else render_latex
        ok, msg = renderer(kind, uid, pdf, cfg)
        ok = ok and pdf.exists() and pdf.stat().st_size > 0
        res["attempts"].append({"engine": engine, "ok": ok, "reason": None if ok else msg})
        if ok:
            res.update(ok=True, format="pdf", engine=engine, path=str(pdf.relative_to(ROOT)))
            if md.exists():
                md.unlink()  # veraltete Markdown-Fassung entfernen
            break
        reasons.append(f"{engine}: Fehler")
        if cfg.get("engine", "auto") != "auto":
            break  # fest eingestellte Engine: kein stiller Wechsel, aber Markdown-Fallback

    if res["format"] is None:
        reason = "; ".join(reasons) or "engine: none"
        text = markdown_letter(uid, reason) if kind == "letter" else markdown_cv(reason)
        write_text_atomic(md, text)
        res.update(ok=True, format="md", engine="markdown", path=str(md.relative_to(ROOT)))
        if pdf.exists():  # PDF aus einem früheren Lauf passt nicht mehr zum aktuellen Text
            pdf.unlink()
            res["errors"].append(f"Veraltete {pdf.name} entfernt.")
        res["errors"].append(f"Keine PDF erzeugt ({reason}); Markdown-Fassung geschrieben.")



def copy_central_cv(central_stem: str, uid: str, cfg: dict, res: dict) -> None:
    """Zentralen Lebenslauf in den Bewerbungsordner kopieren."""
    outputs = cfg.get("outputs") or {}
    target = ROOT / (outputs.get("cv") or "applications/{uid}/output/lebenslauf").format(uid=uid)
    srcs = [p for p in (ROOT / f"{central_stem}.pdf", ROOT / f"{central_stem}.md") if p.exists()]
    if not srcs:
        res["ok"] = False
        res["errors"].append("Zentraler Lebenslauf fehlt und konnte nicht erzeugt werden")
        return
    src = max(srcs, key=lambda p: p.stat().st_mtime)
    ext = src.suffix
    target.parent.mkdir(parents=True, exist_ok=True)
    for old in (target.with_suffix(".pdf"), target.with_suffix(".md")):
        if old.exists() and old.suffix != ext:
            old.unlink()
    shutil.copy2(src, target.with_suffix(ext))
    res.update(ok=True, format=ext.lstrip("."), path=str(target.with_suffix(ext).relative_to(ROOT)),
               central_path=str(src.relative_to(ROOT)))
    # veraltet, wenn das Profil nach dem zentralen Lebenslauf geändert wurde
    newest_profile = max((ROOT / f).stat().st_mtime for f in ("profile/cv.md", "profile/contact.yaml")
                         if (ROOT / f).exists())
    res["central_stale"] = newest_profile > src.stat().st_mtime
    if res["central_stale"]:
        res["errors"].append("Profil wurde nach dem zentralen Lebenslauf geändert – "
                             "neu erzeugen mit: render.py cv <uid> --regenerate")


def main(argv: list[str]) -> dict:
    res: dict = {"ok": False, "kind": None, "uid": None, "format": None, "engine": None,
                 "path": None, "pages": None, "fits_one_page": None, "words": None,
                 "free_mm": None, "shorten_percent": None, "attempts": [], "errors": []}
    usage = "Aufruf: render.py letter <uid> | cv <uid> [--regenerate] | cv --central"
    if len(argv) not in (2, 3) or argv[0] not in ("letter", "cv") or \
            (len(argv) == 3 and (argv[0] != "cv" or argv[2] != "--regenerate")):
        res["errors"].append(usage)
        return res
    kind, target = argv[0], argv[1]
    regenerate = len(argv) == 3
    res["kind"] = kind
    cfg = load_yaml(ROOT / "config/pdf.yaml") or {}
    outputs = cfg.get("outputs") or {}
    me = load_yaml(ROOT / "profile/contact.yaml") or {}

    uid = None
    if target not in ("--central", "--profile"):
        uid = target
        try:
            app = app_dir(uid)
        except ValueError as e:
            res["errors"].append(str(e))
            return res
        res["uid"] = uid

    if kind == "cv":
        # Der Lebenslauf liegt zentral und wird nur auf Wunsch (oder wenn er fehlt) erzeugt.
        central = (outputs.get("cv_central") or "applications/_lebenslauf/Lebenslauf_{name_slug}") \
            .format(name_slug=slug(me.get("name", "Bewerber")))
        exists = any((ROOT / f"{central}{e}").exists() for e in (".pdf", ".md"))
        res["central_generated"] = False
        if uid is None or regenerate or not exists:
            produce("cv", None, central, cfg, res)
            res["central_generated"] = True
            if not exists and uid:
                res["errors"].append("Zentraler Lebenslauf fehlte und wurde einmalig erzeugt.")
        if uid:
            copy_central_cv(central, uid, cfg, res)
        if uid:
            import json
            write_text_atomic(app_dir(uid) / "work/render-cv.json", json.dumps(res, ensure_ascii=False, indent=2) + "\n")
        return res

    if not (app / "output/application.md").exists():
        res["errors"].append(f"{app}/output/application.md fehlt – noch kein Anschreiben vorhanden")
        return res
    stem = (outputs.get("letter") or "applications/{uid}/output/anschreiben").format(uid=uid)
    produce("letter", uid, stem, cfg, res)
    pdf = ROOT / f"{stem}.pdf"

    # ---- Ein-Seiten-Prüfung (nur Anschreiben) ----
    if kind == "letter":
        one = cfg.get("one_page") or {}
        _, body = split_letter((app_dir(uid) / "output/application.md").read_text(encoding="utf-8"))
        res["words"] = count_words(body)
        max_words = int(one.get("max_words") or 330)
        measured = None
        if res["engine"] == "typst":
            measured = typst_measure(uid, (cfg.get("typst") or {}).get("template") or "layout/typst/letter.typ")
        if measured:
            e = measured["end"]
            bottom = e["page_height_mm"] - e["margin_bottom_mm"]
            res["pages"] = e["page"]
            if e["page"] == 1:
                res["free_mm"] = round(bottom - e["y_mm"], 1)
                res["fits_one_page"] = True
                res["shorten_percent"] = 0
            else:
                start_y = (measured.get("start") or {}).get("y_mm") or 120.0
                first_capacity = bottom - start_y
                page_capacity = bottom - e["margin_top_mm"]
                overflow = (e["page"] - 2) * page_capacity + (e["y_mm"] - e["margin_top_mm"])
                res["fits_one_page"] = False
                res["shorten_percent"] = math.ceil(100 * overflow / (first_capacity + overflow)) + 3
        elif res["format"] == "pdf":
            res["pages"] = pdf_page_count(pdf)
            if res["pages"] is not None:
                res["fits_one_page"] = res["pages"] == 1
        if res["fits_one_page"] is None or (res["format"] == "md"):
            res["fits_one_page"] = res["words"] <= max_words
        if res["fits_one_page"] is False and not res["shorten_percent"]:
            # ohne exakte Messung: Wortschätzung, bei mehrseitiger PDF mindestens 15 %
            floor = 15 if (res["pages"] or 0) > 1 else 10
            res["shorten_percent"] = max(floor, math.ceil(100 * (res["words"] - max_words) / max(res["words"], 1)) + 3)

    if uid:
        import json
        write_text_atomic(app_dir(uid) / f"work/render-{kind}.json", json.dumps(res, ensure_ascii=False, indent=2) + "\n")
    return res


if __name__ == "__main__":
    try:
        result = main(sys.argv[1:])
    except Exception as exc:  # niemals abbrechen: Fehler als Ergebnis melden
        result = {"ok": False, "errors": [f"{type(exc).__name__}: {exc}"]}
    emit(result)
    sys.exit(0)
