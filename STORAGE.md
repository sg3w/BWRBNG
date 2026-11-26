# Storage-Routen

Verbindliche Ablage für alle Agenten. Jede Bewerbung hat eine **UID** und einen
eigenen Ordner. Mehrere Bewerbungen laufen parallel, ohne sich zu berühren:
Jeder Worker schreibt nur in den Ordner seiner UID, und die einzige globale
Datei (`registry/`) wird aus den einzelnen `meta.json` neu erzeugt, aber nie
von Hand fortgeschrieben.

## UID

Format: `YYYYMMDD-xxxxxx` – Anlagedatum plus 6 zufällige Hex-Zeichen,
z. B. `20261125-3f9a1c`. Sortierbar, kollisionsarm, ohne Firmennamen (Ordner
bleiben stabil, auch wenn Firmenname oder Stelle später korrigiert werden).

Erzeugen:

```sh
# macOS / Linux
printf '%s-%s\n' "$(date +%Y%m%d)" "$(openssl rand -hex 3)"
```
```powershell
# Windows PowerShell
"{0}-{1}" -f (Get-Date -Format yyyyMMdd), ([guid]::NewGuid().ToString('N').Substring(0,6))
```

Ohne `openssl` (macOS/Linux): `uuidgen | tr A-F a-f | cut -c1-6` für die sechs
Zeichen. Steht nichts davon zur Verfügung, wählt der Coordinator die sechs
Hex-Zeichen selbst zufällig (0–9, a–f).

Existiert `applications/<uid>/` bereits, neue UID erzeugen. Eine UID wird nie
wiederverwendet, auch nicht nach dem Abbruch einer Bewerbung.

## Routen

`{app}` = `applications/<uid>`

| Route                                  | Inhalt                                              | Schreibt          |
| -------------------------------------- | --------------------------------------------------- | ----------------- |
| `{app}/meta.json`                      | Stammdaten, Prozess- und Lebenszyklus-Status (`schemas/meta.schema.json`) | Coordinator |
| `{app}/input/job.md`                   | Originalanzeige, unverändert                        | Coordinator       |
| `{app}/input/company.md`               | Unternehmensinfos (Initiativbewerbung)              | Coordinator       |
| `{app}/input/notes.md`                 | Vorgaben des Benutzers für diese Bewerbung          | Coordinator       |
| `{app}/input/source/`                  | Rohdaten der Quelle (HTML, PDF der Anzeige)         | Coordinator       |
| `{app}/work/specs/`                    | Aufträge an die Worker                              | Coordinator       |
| `{app}/work/analysis.json`             | Stellenanalyse                                      | Analyst           |
| `{app}/work/matching.json`             | Profilabgleich                                      | Matching          |
| `{app}/work/research.json`             | Unternehmensrecherche mit Quellen                   | Researcher        |
| `{app}/work/draft.md`                  | Inhaltlicher Entwurf des Anschreibens               | Writer            |
| `{app}/work/review.json`               | Review der aktuellen Runde                          | Reviewer          |
| `{app}/work/reviews/review-<n>.json`   | archivierte Reviews                                 | Coordinator       |
| `{app}/output/application.md`          | Anschreiben (Text, sprachlich überarbeitet)         | Humanizer         |
| `{app}/output/email.md`                | Begleit-E-Mail                                      | Mail Writer       |
| `{app}/output/anschreiben.pdf`         | Anschreiben als PDF                                 | Coordinator (`tools/render.py`) |
| `{app}/output/anschreiben.md`          | Anschreiben als Markdown, **nur** wenn keine PDF möglich | Coordinator (`tools/render.py`) |
| `applications/_lebenslauf/Lebenslauf_<Name>.pdf` / `.md` | **zentraler Lebenslauf**, nur auf Wunsch neu erzeugt (nicht versioniert) | Coordinator (`tools/render.py cv --central`) |
| `{app}/output/lebenslauf.pdf` / `.md`  | Kopie des zentralen Lebenslaufs für diese Bewerbung | Coordinator (`tools/render.py cv <uid>`) |
| `{app}/output/statistik.md`            | Laufzeit und Tokens je Agent und gesamt             | Coordinator (`tools/stats.py`) |
| `{app}/work/stats.json`                | Rohdaten der Statistik                              | Coordinator (`tools/stats.py`) |
| `{app}/work/render-letter.json`, `render-cv.json` | Ergebnis des letzten Renderings (Seiten, Engine) | Coordinator (`tools/render.py`) |
| `registry/applications.csv`            | Index aller Bewerbungen – **abgeleitet**            | Coordinator (jq)  |
| `registry/applications.sqlite`         | optionale SQL-Sicht – **abgeleitet**, nicht versioniert | Coordinator   |
| `registry/stats.csv`, `registry/statistik.md` | Statistik über alle Bewerbungen – **abgeleitet** | Coordinator (`tools/stats.py --all`) |
| `tools/`                               | Werkzeuge: `render.py`, `stats.py` (Python-Standardbibliothek) | – |
| `tools/index.py`                       | Übersicht ohne jq erzeugen (optional, Python)       | – |
| `layout/markdown/`                     | Vorlagen für Anschreiben, Lebenslauf und Statistik als Markdown (Fallback ohne PDF) | Benutzer |
| `profile/sources/`                     | Original-Unterlagen (Lebenslauf-PDF usw.) für den Profil-Assistenten, nie versioniert | Profil-Assistent |
| `registry/index.jq`                    | Filter, der den Index erzeugt                       | – (Konfiguration) |
| `profile/`                             | Bewerberprofil, für Läufe schreibgeschützt          | Benutzer          |
| `profile/contact.yaml`                 | Absenderdaten für Briefkopf und Signatur            | Benutzer          |
| `profile/writing-samples/`             | optionale eigene Texte als Stilvorlage (Humanizer)  | Benutzer          |
| `profile/attachments/`                 | feste Anlagen (Zeugnisse, Zertifikate, …)           | Benutzer          |
| `config/pdf.yaml`                      | PDF-Engine, Vorlagen, Schrift, Ablage in Drive      | Benutzer          |
| `layout/typst/letter.typ`              | PDF-Vorlage Typst                                   | Benutzer          |
| `layout/typst/cv.typ`                  | Lebenslauf-PDF aus `cv.md` und `contact.yaml`       | Benutzer          |
| `layout/latex/letter.latex`, `letter.lua` | PDF-Vorlage LaTeX (pandoc + KOMA scrlttr2)       | Benutzer          |
| `layout/google-docs/README.md`         | Platzhalter-Spezifikation der Google-Docs-Vorlage   | Benutzer          |

**Öffentliches Repository:** `applications/`, `registry/` (bis auf `README.md`
und `index.jq`) und `profile/sources/` stehen in `.gitignore`. `profile/` wird
nur mit **Demodaten** versioniert. Nach dem Ausfüllen mit echten Daten setzt
der Profil-Assistent `profile/` auf `.gitignore` und nimmt die Dateien aus der
Versionsverwaltung (`agents/profile-setup.md`, Abschnitt 6).

Alle Pfade sind relativ zur Repository-Wurzel. Worker legen keine Dateien
außerhalb der Routen ihrer UID an.

## Meta-DB

Die Meta-Datenbank besteht aus zwei Ebenen:

1. **`{app}/meta.json`**: Quelle der Wahrheit je Bewerbung. Nur der
   Coordinator dieser Bewerbung schreibt sie. Deshalb gibt es auch bei
   parallelen Bewerbungen keine Schreibkonflikte.
2. **`registry/applications.csv`**: eine Zeile pro Bewerbung, vollständig aus
   allen `meta.json` erzeugt. Lässt sich in Numbers/Excel öffnen und per Git
   öffnen. Sie wird nie einzeln geändert, sondern immer komplett neu erzeugt,
   mit dem ersten verfügbaren Weg (Details: `WORKFLOW.md`, „Index aktualisieren“):
   `python3 tools/index.py` · jq mit `registry/index.jq` · vom Coordinator selbst
   geschrieben (Spalten wie in `registry/index.jq`).

Das Neuerzeugen ist idempotent und ersetzt die Datei atomar. Laufen zwei
Coordinatoren gleichzeitig, schreibt jeder den vollständigen Stand.

Optional als SQL-Sicht für Auswertungen (sqlite3 ist auf macOS und den meisten Linux-Systemen vorinstalliert):

```sh
sqlite3 registry/applications.sqlite "DROP TABLE IF EXISTS applications" \
  ".import --csv registry/applications.csv applications"
sqlite3 -header -column registry/applications.sqlite \
  "SELECT state, count(*) FROM applications GROUP BY state"
```

## Lebenszyklus (`meta.json → state`)

```
in_progress ─▶ needs_user ─▶ in_progress            (Gate: Rückfrage an Benutzer)
in_progress ─▶ manual_review_required                (Review nach 3 Runden nicht bestanden)
in_progress ─▶ ready_for_approval ─▶ approved ─▶ submitted ─▶ interview ─▶ offer | rejected
                                                           └─▶ rejected | no_response
jederzeit   ─▶ aborted | withdrawn
```

`submitted` und alle späteren Zustände setzt der Coordinator nur auf Anweisung
des Benutzers, z. B. „Bewerbung 20261125-3f9a1c ist am 26.11. per Mail raus“.
