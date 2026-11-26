<!-- MUSTERDATEN: fiktive Schreibprobe von Max Mustermann (interne Projektzusammenfassung, 2022) -->

Bis 2019 bekam unser Shop Preise und Bestände einmal pro Nacht als CSV-Datei aus SAP. Für den Außendienst hieß das: Was um 9 Uhr verkauft war, stand um 15 Uhr noch als lieferbar im Shop. Die Folge waren Reklamationen und viele Telefonate.

Wir haben den Import durch einen ereignisbasierten Abgleich ersetzt. SAP meldet jede Änderung über die Middleware, der Shop verarbeitet sie über RabbitMQ. Was schiefgeht, landet in einer eigenen Warteschlange und löst einen Alarm aus, statt still zu verschwinden.

Heute sind Preise und Bestände im Shop höchstens fünf Minuten alt. Der eigentliche Gewinn ist aber ein anderer: Niemand muss morgens mehr prüfen, ob der Import gelaufen ist.
