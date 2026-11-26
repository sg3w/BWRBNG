# Statistik – Bewerbung {{uid}}

{{company}} · {{position}}  
Erzeugt: {{generated}} (ohne Python: nur Laufzeiten, Tokens nicht ermittelt)

## Gesamt

| Kennzahl | Wert |
| --- | ---: |
| Worker-Läufe | {{worker_runs}} |
| Laufzeit aller Worker (Summe) | {{agent_time}} |
| Durchlaufzeit erster Start → letzter Abschluss | {{wall_time}} |
| Tokens | nicht ermittelt¹ |

## Einzelne Läufe

| Agent | Runde | Agent-CLI | Modell | Start (UTC) | Laufzeit |
| --- | ---: | --- | --- | --- | ---: |
{{rows}}

¹ Die Token-Zahlen stehen in den Sitzungsdateien der Agenten. Sie werden mit
`tools/stats.py` ausgewertet, dafür ist Python 3.9+ nötig. Laufzeiten stammen aus
`orca orchestration worker-show` (Felder `dispatchedAt`/`createdAt` und `completedAt`).
