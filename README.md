# Abfuhrkalender 2026 für Neunkirchen (Saar)

Diese privat betriebene Terminauskunft zeigt nach Auswahl einer Straße und eines Startdatums die Abfuhrtage für Restabfall, Biogut, Wertstoffe und Papier. Grundlage ist der [Abfuhrkalender 2026 der Kreisstadt Neunkirchen (PDF)](https://www.neunkirchen.de/fileadmin/user_upload/neunkirchen/37_Dateien-Hochladen/37_PDF-Flyer-Hochladen/Abfuhr-Kalender_2026_A4.pdf).

## Lokal starten

Lege das verlinkte PDF unter `data/Abfuhr-Kalender_2026_A4.pdf` ab. Erzeuge auf macOS mit Swift einmalig die beiden JSON-Dateien für die Suche:

```sh
swift scripts/extract-2026.swift data/Abfuhr-Kalender_2026_A4.pdf data
```

Starte die Anwendung mit `python3 abfuhrplan.py` und öffne [localhost:8000](http://localhost:8000). Über [die JSON-API](http://localhost:8000/api/termine?strasse=Bahnhofstra%C3%9Fe&ab=2026-12-07) lassen sich die Termine auch direkt abfragen.

## Auf GitHub Pages veröffentlichen

Wähle im Repository unter **Settings → Pages → Source** die Option **GitHub Actions**. Bei jedem Push auf `main` lädt der [Workflow](.github/workflows/pages.yml) das städtische PDF, erzeugt und prüft die Kalenderdaten und veröffentlicht die statische Website samt JSON-Dateien.
