# Vorlage: Freelance-Projekt

Strukturvorgabe für den Writer – kein Lückentext.

## Länge
150–250 Wörter. Projektanfragen werden schnell gelesen; oft per Portal oder
Vermittler, die den Text an den Endkunden weiterreichen.

## Aufbau
1. **Betreff** – „<Projekttitel / Stellenbezeichnung>“ (+ Referenz-/Projektnummer)
   – bei Vermittlern die Projektnummer immer nennen.
2. **Kurzprofil (1–2 Sätze)** – Positionierung plus die zwei wichtigsten
   Technologien der Anzeige, die `proven` sind.
3. **Passende Erfahrung (3–5 Stichpunkte oder kurzer Absatz)** – je Punkt ein
   Bezug Anforderung ↔ Projekt aus `matching.highlights`. Stichpunkte sind hier erlaubt.
4. **Rahmen (2–3 Sätze)**
   - Verfügbarkeit: Startdatum **und** Kapazität (z. B. „ab 01.12. mit 60–80 %,
     ab 01.01. vollständig“) gemäß `conditions_check.availability`.
   - Remote/Vor-Ort gemäß `conditions.yaml` und Anzeige.
   - Stundensatz **nur** bei `disclose_rate: true`, dann mit `rate_text`
     (inkl. „zzgl. USt.“ bei `rate_basis: net`).
5. **Schluss (1 Satz)** – kurzfristiges Abstimmungsgespräch anbieten.

## Besonderheiten
- Bei Vermittlern (`company.intermediary`): an den Vermittler adressieren,
  aber inhaltlich auf das Kundenprojekt eingehen.
- Höchstens ein Satz Unternehmensbezug aus `research.json → hooks`, wenn er
  direkt zum Projekt passt (z. B. laufende Migration).
- Kein Motivationsabsatz über „das Unternehmen“ – im Projektgeschäft zählen
  Passung, Verfügbarkeit und Einsatzbereitschaft.
