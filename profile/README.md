# Profil – derzeit DEMODATEN

Dieser Ordner enthält **Demodaten** der fiktiven Person **Max Mustermann**:
39 Jahre, Fachinformatiker Anwendungsentwicklung, drei Anstellungen,
Schwerpunkt E-Commerce. Alle Firmen sind erfunden. Damit kannst du den
Bewerbungs-Assistenten sofort ausprobieren.

Jede Datei trägt den Vermerk `DEMODATEN`. Solange er irgendwo steht, weist
der Assistent vor jeder Bewerbung darauf hin.

## Eigenes Profil einrichten

Im Orca-Chat schreiben:

> Richte mein Profil ein.

Der Profil-Assistent ersetzt die Demodaten Schritt für Schritt durch deine
Angaben und kann deinen vorhandenen Lebenslauf (PDF, Word, Text) einlesen.

> 🔒 **Nach dem Ausfüllen kommt dieser Ordner auf `.gitignore`.** Der
> Profil-Assistent trägt `profile/` dort ein und nimmt die Dateien aus der
> Versionsverwaltung. Deine Daten bleiben auf deinem Rechner, werden aber nicht
> mehr committet oder gepusht. Nur diese README bleibt versioniert.
> Beim nächsten Commit verschwinden dadurch die Demodaten aus deinem
> Repository; arbeite deshalb in einem eigenen Fork oder einer eigenen Kopie.

Demodaten zurückholen: im Chat *„Stell das Demoprofil wieder her“* schreiben.

## Dateien

| Datei | Inhalt |
| --- | --- |
| `contact.yaml` | Name, Anschrift, Telefon, E-Mail, Signatur |
| `cv.md` | Lebenslauf: Stationen, Ausbildung, Zertifikate, Sprachen |
| `experience.md` | Projekte mit Aufgaben und **Ergebnissen**, die wichtigste Datei |
| `skills.json` | Kenntnisse mit Niveau und Belegstelle in `experience.md` |
| `conditions.yaml` | Gehalt, Stundensatz, Verfügbarkeit, Remote, was genannt werden darf |
| `writing-style.md` | Stil und verbotene Floskeln |
| `writing-samples/` | optional: eigene Texte, damit die Anschreiben nach dir klingen |
| `attachments/` | feste Anlagen wie Zeugnisse und Zertifikate (der Lebenslauf wird aus `cv.md` erzeugt und liegt zentral unter `applications/_lebenslauf/`) |
| `sources/` | Originalunterlagen für den Profil-Assistenten, **wird nie versioniert** |

Was hier nicht steht, wird in keinem Anschreiben behauptet.
