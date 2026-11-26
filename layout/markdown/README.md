# Markdown-Vorlagen (Fallback ohne PDF)

Ist keine PDF-Engine verfügbar, entsteht das Ergebnis als Markdown. Diese
Vorlagen nutzen `tools/render.py` (wenn Python installiert ist) und der
Coordinator, wenn er die Datei selbst schreibt. So sieht das Ergebnis in beiden
Fällen gleich aus.

## Platzhalter `letter.md` → `applications/<uid>/output/anschreiben.md`

| Platzhalter | Inhalt |
| --- | --- |
| `{{reason}}` | warum keine PDF entstand |
| `{{sender_line}}` | Name · Straße · PLZ Ort · Telefon · E-Mail aus `profile/contact.yaml` |
| `{{recipient_lines}}` | Firma bzw. Vermittler, Ansprechpartner, Anschrift aus `work/analysis.json`; Zeilen mit zwei Leerzeichen am Ende |
| `{{city}}`, `{{date}}` | Ort des Absenders, heutiges Datum in der Sprache der Anzeige („26. November 2026“) |
| `{{subject}}` | Text hinter `Betreff:` in `output/application.md` |
| `{{body}}` | `output/application.md` ohne Kopfkommentar und Betreffzeile; Grußformel und Name mit zwei Leerzeichen am Zeilenende |

## Platzhalter `cv.md` → `applications/<uid>/output/lebenslauf.md`

| Platzhalter | Inhalt |
| --- | --- |
| `{{reason}}` | warum keine PDF entstand |
| `{{name}}`, `{{headline}}` | aus `profile/contact.yaml` (Zeile mit `headline` weglassen, wenn leer) |
| `{{contact_line}}` | Straße · PLZ Ort · Telefon · E-Mail · Website |
| `{{cv_body}}` | `profile/cv.md` ohne Kommentare und ohne erste Überschrift |

## `statistik.md`

Vorlage für die Statistik ohne Python (nur Laufzeiten aus Orca).
