# Google-Docs-Vorlage (experimentell)

Mit `engine: google_docs` in `config/pdf.yaml` entsteht das Anschreiben aus
einer Vorlage in deinem Google Drive. So kannst du das Layout in Google Docs
gestalten und das ausgefüllte Dokument dort nachbearbeiten.

## Vorlage anlegen

1. In Google Docs ein Briefdokument mit deinem Layout anlegen: Briefkopf,
   Logo, Schrift, Fußzeile.
2. An den passenden Stellen diese Platzhalter einfügen, jeweils als eigene
   Zeile bzw. eigenen Absatz:

   | Platzhalter            | Inhalt                                                   |
   | ---------------------- | -------------------------------------------------------- |
   | `{{absender_name}}`    | `contact.yaml → name`                                    |
   | `{{absender_zeile}}`   | `headline` (leer, wenn nicht gesetzt)                    |
   | `{{absender_adresse}}` | `street`, `postal_code city`                             |
   | `{{absender_kontakt}}` | `phone · email · website`                                |
   | `{{ruecksendezeile}}`  | `name · street · postal_code city`                       |
   | `{{empfaenger}}`       | Firma bzw. Vermittler, Ansprechpartner, Anschrift (mehrzeilig) |
   | `{{ort_datum}}`        | `city`, Datum in der Sprache der Anzeige                 |
   | `{{betreff}}`          | Text hinter `Betreff:` aus `application.md`              |
   | `{{text}}`             | Rest von `application.md` (Anrede bis Name)              |

3. Die Dokument-ID aus der URL (`…/document/d/<ID>/edit`) in
   `config/pdf.yaml → google_docs.template_doc_id` eintragen, dazu die ID des
   Zielordners in `target_folder_id`.

## Ablauf (Coordinator)

1. Vorlage nach `target_folder_id` kopieren, Name laut `doc_name`.
2. Alle Platzhalter in der Kopie ersetzen.
3. Kopie als PDF exportieren und unter
   `applications/<uid>/output/anschreiben.pdf` speichern.
4. Link zum Google Doc in `meta.json → result.google_doc_url` eintragen. Bei
   `keep_doc: false` die Kopie anschließend in den Papierkorb verschieben.

## Einschränkungen

- Benötigt Werkzeuge, mit denen der Coordinator in Drive **kopieren**, in Docs
  **Text ersetzen** und als **PDF exportieren** kann, etwa einen MCP-Server
  für Google Drive/Docs. Fehlt eine dieser Fähigkeiten, ist die Engine nicht
  verfügbar und `auto` nimmt die nächste.
- `{{text}}` wird als reiner Text eingesetzt. Fettdruck und Aufzählungszeichen
  aus dem Markdown gehen dabei verloren, Absätze und Zeilenumbrüche bleiben.
  Wer Aufzählungen braucht, nutzt Typst oder LaTeX.
- Die Bewerbungsdaten werden an Google übertragen.
- Dieser Weg ist nicht getestet.

Willst du nur die **fertigen PDFs** in Google Drive haben, reicht
`delivery` in `config/pdf.yaml` (Ordner von Google Drive for Desktop oder
rclone). Dafür ist diese Vorlage nicht nötig.
