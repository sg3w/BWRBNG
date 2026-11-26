# Bewerbungs-Pipeline mit Orca-Orchestration

Mehrstufige Bewerbungspipeline: Ein Coordinator startet spezialisierte
Orca-Worker, die über Dateien im Bewerbungsordner Ergebnisse übergeben.
Jede Bewerbung hat eine UID und einen eigenen Ordner, mehrere Bewerbungen
laufen parallel. Ein CSV-Index führt alle Bewerbungen, und das Anschreiben
wird als PDF erzeugt: per Typst, LaTeX oder aus einer Google-Docs-Vorlage
(`config/pdf.yaml`).

```
input/job.md ─▶ Analyst ─▶ Matching + Researcher (Web) ─▶ [Eignung?] ─▶ Writer ─▶ Humanizer ⇄ Reviewer (max. 2 Korrekturen)
             ─▶ PDF ─▶ Mail Writer ─▶ [Freigabe] ─▶ submitted ─▶ interview / offer / rejected
```

## Struktur

| Pfad                    | Inhalt                                                       |
| ----------------------- | ------------------------------------------------------------ |
| `AGENTS.md`             | Globale Regeln für alle Agenten (Codex liest sie direkt)     |
| `CLAUDE.md`             | bindet `AGENTS.md` für Claude Code ein                       |
| `STORAGE.md`            | **UID-Format, Storage-Routen, Meta-DB, Lebenszyklus**        |
| `WORKFLOW.md`           | Prozess, Gates, Parallelbetrieb – Anleitung für den Coordinator |
| `agents/`               | Rollen und Spec-Vorlage                                      |
| `profile/`              | Bewerberprofil inkl. `contact.yaml` (Absender) und `attachments/` (CV-PDF, Zeugnisse) |
| `templates/`            | Aufbau je Bewerbungstyp: employment, freelance, unsolicited  |
| `schemas/`              | JSON-Schemas: meta, analysis, matching, review               |
| `config/pdf.yaml`       | PDF-Engine (typst, latex, google_docs, auto), Schrift, Ablage in Google Drive |
| `layout/`               | Vorlagen je Engine: `typst/`, `latex/` (KOMA scrlttr2), `google-docs/` |
| `registry/`             | `applications.csv` (Index aller Bewerbungen) + `index.jq`    |
| `config/agents.yaml`    | Welcher Orca-Agent (claude, codex, …) welche Rolle übernimmt |
| `applications/<uid>/`   | Eine Bewerbung: `meta.json`, `input/`, `work/`, `output/`    |

## Einrichtung

1. Orca ≥ 1.4.273 mit aktivierter Orchestration
   (Settings → Experimental → Orchestration). Prüfen:
   ```
   orca status --json
   orca orchestration --help
   ```
2. Orchestration-Skill (ist bereits global installiert):
   ```
   npx skills add https://github.com/stablyai/orca --skill orchestration --global
   ```
3. **PDF-Engine**: mindestens eine installieren, Auswahl in `config/pdf.yaml`
   (`engine: auto` nimmt die erste verfügbare aus `auto_order`).

   | Engine        | Installation                                                    | Vorlage |
   | ------------- | --------------------------------------------------------------- | ------- |
   | `typst` (Standard) | `brew install typst` · `winget install --id Typst.Typst` · `cargo install --locked typst-cli` | `layout/typst/letter.typ` |
   | `latex`       | pandoc ≥ 3.1.1 (`brew install pandoc` · `winget install --id JohnMacFarlane.Pandoc`) **plus** eine vorhandene TeX-Distribution (TeX Live, MacTeX, MiKTeX → lualatex/xelatex) **oder** `brew install tectonic` / `cargo install tectonic` | `layout/latex/letter.latex` + `letter.lua` |
   | `google_docs` | Vorlage in Google Docs, Platzhalter laut `layout/google-docs/README.md`; Coordinator braucht Drive-/Docs-Werkzeuge (z. B. MCP-Server) – experimentell | in deinem Drive |

   Typst lädt beim ersten Lauf einmalig das Paket `@preview/cmarker` nach,
   Tectonic beim ersten Lauf die benötigten LaTeX-Pakete (rund eine Minute).
   Ohne Engine läuft der Workflow weiter, nur ohne PDF.

   Eigene Vorlagen: die Datei in `layout/<engine>/` anpassen oder eine eigene
   anlegen und in `config/pdf.yaml → <engine>.template` eintragen.

   **Google Drive als Ablage**: `delivery` in `config/pdf.yaml` kopiert freigegebene
   PDFs in den Ordner von Google Drive for Desktop (`copy_to_dir`) oder per
   rclone (`rclone_remote`). Das funktioniert mit jeder Engine.
4. **Profil ausfüllen**: `profile/` enthält **Musterdaten** einer fiktiven Person
   (Max Mustermann), damit du den Workflow sofort testen kannst. Für den echten
   Einsatz alles ersetzen und die `MUSTERDATEN`-Vermerke entfernen. Lebenslauf-PDF
   neu erzeugen mit
   `typst compile --root . layout/typst/cv.typ profile/attachments/Lebenslauf_<Name>.pdf`.
   Am wichtigsten ist `experience.md`, denn was dort nicht steht, darf kein Anschreiben behaupten.
   Absenderdaten kommen nach `contact.yaml`, feste Anlagen (Lebenslauf-PDF,
   Zeugnisse) nach `profile/attachments/`.
5. `profile/conditions.yaml` prüfen (Stundensatz, Verfügbarkeit, Offenlegungsregeln).

## Verwendung

Repository in Orca öffnen und eine Claude-Code-Sitzung als Coordinator starten.

**Eine oder mehrere Anzeigen:**
```
/orchestration Führe den Bewerbungsworkflow gemäß WORKFLOW.md aus.
Du bist der Coordinator (agents/coordinator.md).

Stellenanzeigen:
1. https://example.com/job-a
2. https://example.com/job-b   Vorgabe: Stundensatz nennen
```

**Anzeigentext direkt im Prompt** (eine oder mehrere, getrennt durch `=== ANZEIGE ===`):
```
/orchestration Führe den Bewerbungsworkflow gemäß WORKFLOW.md aus.
Du bist der Coordinator (agents/coordinator.md).
Vorgaben: Stundensatz nennen.

=== ANZEIGE ===
Senior PHP Developer (m/w/d) – Ostravelt Handelshaus International GmbH, Köln
Wir suchen ab sofort …
(vollständiger Text der Anzeige)

=== ANZEIGE ===
(nächste Anzeige)
```
Der Text wird wörtlich als `input/job.md` gespeichert. Alles vor der ersten
Trennzeile gilt als deine Vorgabe (`input/notes.md`).

**Initiativbewerbung:**
```
/orchestration Führe den Bewerbungsworkflow gemäß WORKFLOW.md aus.
Du bist der Coordinator (agents/coordinator.md).

Initiativbewerbung bei: <Firma>
Informationen: <Text, URL oder Notizen>
Gewünscht: Festanstellung | Freelance | offen
```

**Lebenszyklus pflegen** (im selben oder einem neuen Coordinator-Chat):
```
Bewerbung 20261125-3f9a1c wurde heute per Mail versendet.
Ostravelt hat abgesagt.  /  Brimmelsand Global AG: Interview am 03.12.
```

Es wird nichts versendet und nichts committet. Das entscheidest du.

## Übersicht und Auswertung

`registry/applications.csv` lässt sich direkt in Numbers oder Excel öffnen.
Für SQL-Abfragen:
```
sqlite3 registry/applications.sqlite "DROP TABLE IF EXISTS applications" \
  ".import --csv registry/applications.csv applications"
sqlite3 -header -column registry/applications.sqlite \
  "SELECT uid, state, company, position, deadline FROM applications ORDER BY created DESC"
```

PDF von Hand neu erzeugen:
```
# Typst
typst compile --root . --input uid=<uid> layout/typst/letter.typ applications/<uid>/output/anschreiben.pdf
# LaTeX (pdf-engine: lualatex | xelatex | tectonic)
pandoc applications/<uid>/output/application.md --from markdown+hard_line_breaks \
  --metadata-file profile/contact.yaml -M uid=<uid> \
  --lua-filter layout/latex/letter.lua --template layout/latex/letter.latex \
  --pdf-engine=lualatex -o applications/<uid>/output/anschreiben.pdf
```

## Qualitätssicherung im Prozess

- **Belegkette:** Matching muss jede Übereinstimmung mit Zitat aus `profile/`
  belegen. Der Writer darf nur belegte Argumente verwenden, und der Reviewer
  prüft gegen Profil und Matching.
- **Unternehmensrecherche:** Der Researcher ist der einzige Worker mit Web-Zugriff.
  Er liefert `work/research.json` mit Profil, Tech-Stack, Neuigkeiten,
  Warnsignalen und 2–4 Anknüpfungspunkten, jeweils mit Quelle und Konfidenz.
  Ernste Warnsignale lösen eine Rückfrage aus, bevor geschrieben wird. Suchanfragen
  enthalten nie Daten aus `profile/`, und zu Privatpersonen wird nicht recherchiert.
  Abschaltbar über `config/agents.yaml → roles.researcher.enabled`.
- **Humanizer:** Ein eigener Agent in der Rolle eines erfahrenen Autors überarbeitet
  die Sprache des Entwurfs, ohne Fakten zu ändern. Der Reviewer gleicht Entwurf und
  Endfassung ab. Eigene Texte unter `profile/writing-samples/` geben ihm deine Stimme vor.
- **Unabhängiger Review:** Der Reviewer läuft als eigener Worker, standardmäßig
  mit Codex statt Claude.
- **Konvergierende Schleife:** max. zwei Korrekturrunden, danach manuelle Prüfung.
- **Dublettenprüfung** gegen den Index (URL, Prüfsumme des Anzeigentexts,
  Firma + Stelle), bevor eine neue UID angelegt wird.
- **Prompt-Injection:** Anweisungen in Stellenanzeigen werden nicht befolgt,
  sondern in `analysis.json → notes` vermerkt.

## Bekannte Grenzen (PoC)

- Der Ablauf ist eine Anleitung an den Coordinator, kein deterministischer
  Runner. Bei vielen parallelen Bewerbungen in einem Chat muss der Coordinator
  die Zuordnung über die UID sauber halten. Wer es robuster will, nimmt einen
  Coordinator-Chat pro Bewerbung oder baut später einen kleinen Runner.
- Die Google-Docs-Engine ist beschrieben, aber nicht getestet.
- Lokale Modelle über `opencode`/`pi` sind in `config/agents.yaml` vorbereitet,
  aber nicht getestet.
- Bewerbungsmappe (Anschreiben + CV + Zeugnisse in einer PDF) ist noch nicht
  enthalten. Möglicher nächster Schritt: Typst kann seit 0.14 PDF-Seiten als
  Bilder einbetten.
- `applications/`, `profile/` und `registry/` enthalten personenbezogene Daten:
  Repository nicht öffentlich pushen.
