# Bewerbungs-Assistent für Orca

Füge eine Stellenanzeige ein und erhalte ein individuelles, geprüftes
Anschreiben auf einer Seite, einen passenden Lebenslauf und auf Wunsch eine
Begleit-E-Mail. Mehrere KI-Agenten arbeiten dafür nacheinander: Sie analysieren
die Anzeige, gleichen sie mit deinem Profil ab, recherchieren die Firma,
schreiben, überarbeiten die Sprache und prüfen das Ergebnis unabhängig.

**Es wird nichts erfunden:** Jede Aussage im Anschreiben muss sich auf dein
Profil zurückführen lassen. **Es wird nichts verschickt:** Du entscheidest,
was rausgeht. **Sofort ausprobierbar:** Das Profil ist mit Demodaten einer
fiktiven Person (Max Mustermann) vorbelegt.

---

## Schnellstart – ohne Programmierkenntnisse

**1. Orca installieren** – [github.com/stablyai/orca](https://github.com/stablyai/orca).
Dabei einen KI-Agenten anmelden: Claude Code oder Codex. In Orca unter
*Settings → Experimental* die Option **Orchestration** einschalten.

**2. Dieses Projekt holen** – auf GitHub *Code → Download ZIP*, entpacken und
den Ordner in Orca öffnen (*Open Folder*). Wer Git nutzt, klont stattdessen.

**3. Profil einrichten** – zum Ausprobieren nichts tun: `profile/` enthält
**Demodaten** von Max Mustermann. Für dein eigenes Profil im Orca-Chat schreiben:

> Richte mein Profil ein.

Der Assistent fragt dich Schritt für Schritt, kann deinen vorhandenen
Lebenslauf (PDF, Word, Text) einlesen und ersetzt die Demodaten.

> 🔒 Sobald deine echten Daten eingetragen sind, setzt der Assistent `profile/`
> auf `.gitignore` und nimmt die Dateien aus der Versionsverwaltung. Sie bleiben
> auf deinem Rechner, werden aber nicht mehr committet oder gepusht.

**4. Bewerbung starten** – in Orca einen Chat mit Claude Code öffnen und die
Stellenanzeige einfügen:

```
/orchestration Führe den Bewerbungsworkflow gemäß WORKFLOW.md aus.
Du bist der Coordinator (agents/coordinator.md).
Vorgaben: Gehalt nicht nennen.

=== ANZEIGE ===
(kompletter Text der Stellenanzeige, einfach aus dem Browser kopiert)
```

Der Assistent arbeitet selbstständig und meldet sich nur, wenn er eine
Entscheidung von dir braucht, z. B. bei einem K.-o.-Kriterium in der Anzeige.
Kürzere Varianten und alle Details: [Start und Aufruf im Detail](#start-und-aufruf-im-detail).

**5. Ergebnis abholen** – im Ordner `applications/<Nummer>/output/`:
`anschreiben.pdf`, `lebenslauf.pdf`, ggf. `email.md` und `statistik.md`.
Durchsehen, bei Bedarf Änderungen im Chat anfordern („Der zweite Absatz soll
mehr auf Teamführung eingehen“), dann selbst versenden.

### Was du im Chat sagen kannst

| Du schreibst | Was passiert |
| --- | --- |
| „Neue Bewerbung“ + Anzeige (Text, Link oder Datei) | komplette Bewerbung |
| mehrere Anzeigen, jeweils mit `=== ANZEIGE ===` davor | mehrere Bewerbungen parallel |
| „Initiativbewerbung bei *Firma*“ + was du über die Firma weißt | Initiativbewerbung mit Firmenrecherche |
| „Richte mein Profil ein“ / „Aktualisiere meinen Lebenslauf“ / „Stell das Demoprofil wieder her“ | Profil-Assistent |
| „Zeig meine Bewerbungen“ | Übersicht mit Status |
| „Bewerbung bei *Firma* ist raus“ / „*Firma* hat abgesagt“ | Status wird gepflegt |
| „Setze Bewerbung *Nummer* fort“ | macht nach geschlossenem Chat oder Neustart weiter |
| „Brich die Bewerbung *Nummer* ab“ | stoppt laufende Agenten, Dateien bleiben erhalten |
| „Erzeuge das Anschreiben für *Nummer* neu“ | z. B. nachdem Typst installiert wurde |
| „Lebenslauf neu erzeugen“ | zentralen Lebenslauf nach Profiländerungen aktualisieren |

Mit Claude Code gibt es dafür auch Kurzbefehle: `/bewerbung`, `/profil`, `/uebersicht`.

---

## Was du brauchst

| | Wofür | Ohne |
| --- | --- | --- |
| **Orca** + **Claude Code oder Codex** | **Pflicht.** Die Agenten erledigen alles Weitere | – |
| [Typst](https://typst.app/open-source/) | schöne PDFs (empfohlen) | Anschreiben und Lebenslauf als Markdown (`.md`) |
| Python 3.9+ | Statistik **mit** Tokenverbrauch, schnellere Ausgabe | alles funktioniert, die Statistik zeigt nur Laufzeiten |
| pandoc + LaTeX | PDF-Alternative für LaTeX-Fans | – |
| jq | nicht nötig | – |

Typst installieren (eine Zeile, einmalig):

| System | Befehl im Terminal |
| --- | --- |
| macOS | `brew install typst` |
| Windows | `winget install --id Typst.Typst` |
| Linux | Download von [github.com/typst/typst/releases](https://github.com/typst/typst/releases) (eine Datei, in den `PATH` legen) oder über den Paketmanager der Distribution |

Der Assistent prüft beim Start, was vorhanden ist, und sagt dir in einem Satz,
was fehlt. Er bricht nie ab: Ohne Typst gibt es Markdown statt PDF, ohne
Python übernimmt er die Schritte selbst.

---

## Start und Aufruf im Detail

### Begriffe vorab

Du sprichst mit **einem** Chat, dem **Coordinator**. Er startet für jeden
Arbeitsschritt einen eigenen Hilfs-Agenten, einen **Worker**, wartet auf dessen
Ergebnis und startet dann den nächsten. Jede Bewerbung ist in Orca ein **Run**
mit einer **UID** (z. B. `20261125-3f9a1c`), die gleichzeitig der Ordnername
unter `applications/` ist.

### 1. Einmalig: Orca vorbereiten

1. **Orca installieren** und starten, dabei Claude Code und/oder Codex
   anmelden (Orca führt dich durch die Anmeldung).
2. **Orchestration einschalten:** *Settings → Experimental → Orchestration*.
   Ohne diese Option kann der Coordinator keine Worker starten.
3. **Projektordner öffnen** (*Open Folder*). Alle Agenten arbeiten in diesem Ordner.
4. Optional prüfen, im Terminal von Orca:
   ```
   orca status --json           # erwartet: "ok": true
   orca orchestration --help    # listet u. a. run-create, worker-start
   ```
5. Optional, für den Befehl `/orchestration`: den Orchestration-Skill
   installieren (braucht Node.js):
   ```
   npx skills add https://github.com/stablyai/orca --skill orchestration --global
   ```
   Ohne Skill funktionieren `/bewerbung` und Alltagssprache trotzdem. Der
   Coordinator holt sich die Anleitung dann selbst mit `orca skills get orchestration`.

### 2. Coordinator-Chat öffnen

Im geöffneten Projekt einen **neuen Agent-Chat** starten: Claude Code
(empfohlen, damit erprobt) oder Codex. Dieser Chat ist dein Coordinator. Hier
schreibst du, hier kommen Rückfragen und das Ergebnis an. Ein Coordinator kann
mehrere Bewerbungen gleichzeitig führen; übersichtlicher ist ein Chat pro
Bewerbung.

### 3. Aufrufen – drei Wege, gleiches Ergebnis

**A. Mit `/orchestration`** – so erprobt (Claude Code mit installiertem Skill):
```
/orchestration Führe den Bewerbungsworkflow gemäß WORKFLOW.md aus.
Du bist der Coordinator (agents/coordinator.md).
Vorgaben: Stundensatz nennen.

=== ANZEIGE ===
Senior PHP Developer (m/w/d) – Ostravelt Handelshaus International GmbH, Köln
Wir suchen ab sofort …
```

**B. Kurzbefehl** (Claude Code, liegt im Projekt unter `.claude/commands/`; neu, noch nicht im Echtbetrieb erprobt):
```
/bewerbung Vorgaben: Gehalt nicht nennen.
=== ANZEIGE ===
https://example.com/stellenanzeige-123
```

**C. Alltagssprache** (Claude Code und Codex, über `AGENTS.md`; neu, noch nicht im Echtbetrieb erprobt):
```
Neue Bewerbung bitte. Schwerpunkt auf Teamführung legen.

=== ANZEIGE ===
(Text der Anzeige)
```

**So ist die Eingabe aufgebaut:**

| Teil | Bedeutung |
| --- | --- |
| alles **vor** der ersten Zeile `=== ANZEIGE ===` | deine **Vorgaben** für diese Bewerbung(en): Gehalt/Stundensatz nennen oder nicht, Sprache, Schwerpunkt, Ansprechpartner, … Sie werden wörtlich in `input/notes.md` gespeichert und haben Vorrang vor dem Profil. |
| nach `=== ANZEIGE ===` | **eine** Anzeige: kompletter Text, ein Link oder ein Dateipfad (PDF, HTML, Text) |
| weitere `=== ANZEIGE ===`-Blöcke | weitere Anzeigen, sie laufen parallel. Die Vorgaben gelten für alle; unterschiedliche Vorgaben → getrennt aufrufen. |
| `Initiativbewerbung bei <Firma>` statt Anzeige | Initiativbewerbung; dazu, was du über die Firma weißt, und ob Festanstellung, Freelance oder offen |

**Text oder Link?** Am zuverlässigsten ist der **kopierte Text** der Anzeige.
Links auf LinkedIn, Stepstone & Co. scheitern oft an Login oder Bot-Schutz;
dann bittet der Coordinator dich, den Text einzufügen.

### 4. Was nach dem Aufruf passiert

| # | Schritt | Wer | Was du siehst |
| --- | --- | --- | --- |
| 0 | Prüfungen und Anlage | Coordinator | Hinweis auf fehlende Werkzeuge oder Demodaten; ggf. Dublettenwarnung; die neue UID |
| 1 | Anzeige analysieren | Worker *Analyst* | ein neuer Agent-Tab erscheint und schließt sich nach Abschluss |
| 2 | Abgleich mit Profil **und** Firmenrecherche | Worker *Matching* + *Researcher* | zwei Tabs gleichzeitig |
| A | Eignung | Coordinator | Rückfrage **nur** bei K.-o.-Kriterien oder Warnsignalen |
| 3 | Entwurf → Sprache → Prüfung | Worker *Writer*, *Humanizer*, *Reviewer* | drei Tabs nacheinander; findet der Reviewer Fehler, bis zu zwei weitere Runden |
| 4 | Anschreiben und Lebenslauf | Coordinator | PDF (oder `.md`); ist das Anschreiben länger als eine Seite, kürzt der Humanizer und der Reviewer prüft erneut |
| 5 | Begleit-E-Mail | Worker *Mail Writer* | nur, wenn die Anzeige eine E-Mail-Bewerbung verlangt |
| 6 | Statistik und Zusammenfassung | Coordinator | Übersicht im Chat: Dateien, Matching, Recherche, offene Punkte, Laufzeit/Tokens |

Erfahrungswert aus einem echten Lauf mit drei Review-Runden: 12 Worker-Läufe,
rund 23 Minuten Durchlaufzeit, rund 12 Millionen Tokens (davon der größte Teil
günstige Cache-Lesezugriffe).

**Technisch:** Der Coordinator legt pro Bewerbung einen Run an
(`orca orchestration run-create`) und startet jeden Schritt mit
`orca orchestration worker-start --run <run> --worktree current --agent <claude|codex> --spec-file applications/<uid>/work/specs/<nr>-<rolle>.md`.
Welcher Agent welche Rolle übernimmt, steht in `config/agents.yaml`. Alle
Worker arbeiten im selben Ordner, jeder schreibt nur seine eigene Datei, und
meldet sich mit `worker_done`. Orca weckt dann den Coordinator; er fragt nicht
ständig nach. Alle Details: [`WORKFLOW.md`](WORKFLOW.md).

### 5. Während der Arbeit

- **Der Coordinator-Chat ist still?** Das ist normal: Er wartet, bis Orca ihn
  mit dem Ergebnis eines Workers weckt.
- **Nicht in die Worker-Tabs schreiben.** Fragen, Änderungen und Antworten
  gehören in den Coordinator-Chat.
- **Rückfragen** stellt der Coordinator mit UID, Firma und Stelle. Antworte
  ganz normal, z. B. „1 => 85000, 2 => ja“. Deine Antwort wird in
  `input/notes.md` festgehalten.
- **Erlaubnisanfragen:** Agenten fragen je nach Einstellung um Erlaubnis, etwa
  der Researcher für Websuche oder ein Worker zum Schreiben einer Datei. Die
  Anfrage erscheint im jeweiligen Tab bzw. als Hinweis in Orca; dort bestätigen.
  In Claude Code kannst du wiederkehrende Anfragen für dieses Projekt dauerhaft
  erlauben.
- **Zwischenstand:** „Wie weit ist die Bewerbung bei *Firma*?“ – oder im
  Terminal `orca orchestration run-list` und
  `orca orchestration worker-list --run <run-id>`.

### 6. Abschluss

Der Coordinator zeigt eine Zusammenfassung und wartet auf dich. Sieh dir
`applications/<uid>/output/` an und antworte mit Änderungswünschen („Den
Einstieg persönlicher, ohne Firmenlob“) oder mit „Freigegeben“. Versenden
musst du selbst. Danach den Status pflegen: „Bewerbung *uid* ist heute raus“.

### 7. Fortsetzen und abbrechen

- **Chat geschlossen oder Orca neu gestartet?** Neuen Chat öffnen und
  schreiben: „Setze Bewerbung *uid* fort“. Der Coordinator liest den Stand aus
  `applications/<uid>/meta.json`, übernimmt den Run (`orca orchestration run-use`)
  und macht beim ersten offenen Schritt weiter. Die UID steht im Ordnernamen
  und in `registry/applications.csv`.
- **Abbrechen:** „Brich die Bewerbung *uid* ab“. Laufende Worker werden
  gestoppt, alle Dateien bleiben erhalten.

### 8. Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| `/orchestration` ist unbekannt | Skill nicht installiert: Weg B (`/bewerbung`) oder C (Alltagssprache) nutzen, oder Skill installieren (Abschnitt 1, Punkt 5) |
| `orca orchestration …` meldet Fehler, es starten keine Worker | Orchestration unter *Settings → Experimental* einschalten, Orca neu starten, `orca status --json` prüfen |
| Link zur Anzeige lässt sich nicht abrufen | Text der Anzeige im Browser markieren, kopieren, einfügen |
| Nur `anschreiben.md`, keine PDF | Typst installieren (siehe [Was du brauchst](#was-du-brauchst)), dann „Erzeuge das Anschreiben für *uid* neu“ |
| Statistik ohne Tokens | Python 3.9+ installieren, dann „Erzeuge die Statistik für *uid* neu“ |
| Ein Worker bleibt hängen oder bricht ab | Der Coordinator meldet das. Antworte „Versuch den Schritt erneut“ oder „Brich ab“. |
| Coordinator fragt nach Demodaten | Für einen Test „Ja, Testlauf“ antworten, sonst erst „Richte mein Profil ein“ |

## Was am Ende herauskommt

`applications/<uid>/output/`:

| Datei | Inhalt |
| --- | --- |
| `anschreiben.pdf` (oder `.md`) | Anschreiben, **immer eine Seite**, Blocksatz mit sauberer Silbentrennung |
| `lebenslauf.pdf` (oder `.md`) | Kopie deines zentralen Lebenslaufs (`applications/_lebenslauf/`); neu erzeugt nur, wenn du „Lebenslauf neu erzeugen“ schreibst |
| `application.md` | Text des Anschreibens zum Kopieren, z. B. in ein Bewerbungsportal |
| `email.md` | Begleit-E-Mail, wenn die Bewerbung per E-Mail läuft |
| `statistik.md` | Laufzeit (und mit Python: Tokenverbrauch) je Agent und gesamt |

Alle Bewerbungen auf einen Blick: `registry/applications.csv` (öffnet in
Excel, Numbers, LibreOffice).

## Scoring – wie gut passt die Stelle?

Nach dem Abgleich mit deinem Profil bekommt jede Bewerbung einen **Score von
0 bis 100**. Er steht am Ende jeder Antwort des Assistenten, zum Beispiel:

> 📊 **Scoring 55/100 – knapp** · Muss: 1 belegt, 4 verwandt, 1 fehlt · Kann: 1 von 1

| Score | Einordnung | Was passiert |
| --- | --- | --- |
| 75–100 | stark | läuft durch |
| 60–74 | solide | läuft durch |
| 45–59 | knapp | **Warnung** mitten im Lauf mit den größten Lücken, es geht weiter |
| unter 45 | schwach | **Rückfrage**, bevor das Anschreiben geschrieben wird |

Berechnung: Muss-Anforderungen zählen zu 80 %, Kann-Anforderungen zu 20 %.
Belegte Erfahrung zählt voll, verwandte Erfahrung zu 40 %, fehlende gar nicht.
Gewichte und Schwellen stellst du in `config/agents.yaml` unter `scoring` ein.

## Datenschutz

- `applications/` (deine Bewerbungen) und `registry/` (Übersichten) stehen in
  `.gitignore` und werden nie veröffentlicht, ebenso `profile/sources/` (deine
  Originalunterlagen).
- `profile/` wird nur mit **Demodaten** versioniert. Nach dem Ausfüllen mit
  echten Daten setzt der Profil-Assistent den Ordner auf `.gitignore` und nimmt
  die Dateien aus der Versionsverwaltung (`git rm --cached`, die Dateien bleiben
  erhalten). Der nächste Commit entfernt dann die Demodaten aus deinem
  Repository; arbeite deshalb in einem eigenen Fork oder einer eigenen Kopie.
- Nur der Researcher geht ins Web, und nur mit Firmenname, Stelle, Ort und
  Technologien, nie mit Daten aus deinem Profil. Zu Privatpersonen wird nicht
  recherchiert.
- Die KI-Agenten (Claude Code, Codex) verarbeiten deine Daten bei ihrem Anbieter.
  Wer das nicht möchte, kann lokale Modelle einbinden (`config/agents.yaml`).
- Es wird nichts versendet, hochgeladen oder committet.

---

## Für Fortgeschrittene

### Ablauf

```
                       ┌─▶ Matching ───┐
Anzeige ─▶ Analyst ────┤               ├─▶ [Eignung?] ─▶ Writer ─▶ Humanizer ─▶ Reviewer ─┐
                       └─▶ Researcher ─┘                    ▲          ▲   max. 2 Runden  │
                            (Web)                           └──────────┴──────────────────┘
─▶ Anschreiben + Lebenslauf (PDF/.md) ─▶ [1 Seite?] ─▶ Mail Writer ─▶ [deine Freigabe]
```

| Agent | Aufgabe | Ergebnis |
| --- | --- | --- |
| Coordinator | steuert alles, fragt dich bei Entscheidungen | `meta.json` |
| Analyst | wertet die Anzeige aus | `work/analysis.json` |
| Matching | gleicht Anforderungen mit dem Profil ab, **mit Belegstelle** | `work/matching.json` |
| Researcher | recherchiert die Firma im Web, mit Quellen, und ermittelt die korrekte Postanschrift (Impressum, Register) für das Anschriftfeld | `work/research.json` |
| Writer | schreibt den inhaltlichen Entwurf | `work/draft.md` |
| Humanizer | überarbeitet die Sprache wie ein erfahrener Autor, ohne Fakten zu ändern | `output/application.md` |
| Reviewer | prüft unabhängig (standardmäßig Codex): Fakten, Namen, Konditionen, Stil | `work/review.json` |
| Mail Writer | Begleit-E-Mail | `output/email.md` |
| Profil-Assistent | richtet dein Profil im Dialog ein | `profile/*` |

### Projektstruktur

| Pfad | Inhalt |
| --- | --- |
| `AGENTS.md` | Regeln für alle Agenten und Einstieg in Alltagssprache (Codex liest sie direkt) |
| `CLAUDE.md` | bindet `AGENTS.md` für Claude Code ein |
| `WORKFLOW.md` | Prozess, Gates, Parallelbetrieb, **Weg A (mit Python) / Weg B (ohne)** |
| `STORAGE.md` | UID-Format, Ablage-Routen, Meta-DB, Lebenszyklus |
| `agents/` | Rollenbeschreibungen und Vorlage für Worker-Aufträge |
| `templates/` | Aufbau je Bewerbungsart: Festanstellung, Freelance, Initiativ |
| `schemas/` | JSON-Schemas der Zwischenergebnisse |
| `config/agents.yaml` | welcher Agent (claude, codex, opencode, …) welche Rolle übernimmt |
| `config/pdf.yaml` | PDF-Engine, Ein-Seiten-Regel, Typografie, Ablage in Google Drive |
| `layout/` | Vorlagen: `typst/`, `latex/` (KOMA scrlttr2), `markdown/`, `google-docs/` |
| `tools/` | optionale Python-Werkzeuge: `render.py`, `stats.py`, `index.py` |
| `profile/` | Bewerberprofil, ausgeliefert mit **Demodaten** (Max Mustermann) |
| `.claude/commands/` | Kurzbefehle für Claude Code |
| `applications/`, `registry/` | **deine** Bewerbungen und Übersichten, lokal, nicht versioniert |
| `LICENSE` | MIT-Lizenz |

### Konfiguration

- **Agenten und Modelle:** `config/agents.yaml`. Reviewer möglichst ein anderer
  Agent als Writer/Humanizer. Researcher und Humanizer lassen sich abschalten.
- **PDF:** `config/pdf.yaml` mit `engine: auto | typst | latex | google_docs | none`,
  `one_page.max_words`, `typography.justify`. Eigene Vorlagen unter `layout/`.
- **Google Drive:** `delivery` kopiert freigegebene PDFs in den Ordner von
  Google Drive for Desktop oder per rclone. Die Google-Docs-Vorlage ist
  experimentell (`layout/google-docs/README.md`).
- **Konditionen:** `profile/conditions.yaml` legt Gehalt, Stundensatz und
  Verfügbarkeit fest, außerdem, wann sie genannt werden. Das Gehalt ist höchstens die
  Obergrenze der Anzeige (`salary_cap_by_posting_max`).

### Werkzeuge (optional, Python 3.9+, nur Standardbibliothek)

```
python3 tools/render.py letter <uid>   # Anschreiben → PDF oder .md, Seitenprüfung
python3 tools/render.py cv <uid>       # zentralen Lebenslauf in die Bewerbung kopieren
python3 tools/render.py cv --central   # zentralen Lebenslauf neu erzeugen
python3 tools/stats.py <uid>           # Laufzeit + Tokens je Agent
python3 tools/stats.py --all           # Statistik über alle Bewerbungen
python3 tools/index.py                 # Übersicht registry/applications.csv
```
Windows: `py -3` statt `python3`. Alle Werkzeuge beenden sich mit Exit-Code 0
und melden das Ergebnis als JSON. Ohne Python führt der Coordinator dieselben
Schritte nach „Weg B“ in `WORKFLOW.md` selbst aus.

### Qualitätssicherung

- **Belegkette:** Matching belegt jede Übereinstimmung mit einem Zitat aus dem
  Profil, der Writer nutzt nur Belegtes, der Reviewer prüft gegen Profil,
  Matching, Recherche und Entwurf.
- **Unabhängiger Review** mit max. zwei Korrekturrunden, danach entscheidest du.
- **Eine Seite:** gemessen nach dem Rendern. Ist der Text zu lang, kürzt der
  Humanizer gezielt, dann folgt ein erneuter Review.
- **Dublettenprüfung** über URL, Prüfsumme des Anzeigentexts sowie Firma und Stelle.
- **Prompt-Injection:** Anweisungen in Stellenanzeigen oder auf Webseiten werden
  nicht befolgt, sondern vermerkt.

### Bekannte Grenzen

- Der Ablauf ist eine Anleitung an den Coordinator, kein deterministischer
  Runner. Bei vielen parallelen Bewerbungen hilft ein Chat pro Bewerbung.
- Statistik: Tokens werden für Claude Code und Codex ausgewertet, andere Agenten
  noch nicht. Interne Hilfsaufrufe der Agenten sind nicht enthalten.
- Google-Docs-Engine und lokale Modelle sind beschrieben, aber nicht getestet.
- Bewerbungsmappe (alles in einer PDF) fehlt noch.

## Lizenz

[MIT](LICENSE). Die Demodaten in `profile/` sind frei erfunden; Ähnlichkeiten
mit realen Personen oder Firmen sind nicht beabsichtigt.
