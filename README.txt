MANNHEIM AM MORGEN – NACHRICHTENSTUFE 1

Enthalten:
- index.html: App-Oberfläche mit Laden von news.json
- fetch_news.py: liest öffentliche RSS-/Atom-Feeds und erzeugt news.json
- update-news.yml: GitHub-Actions-Ablauf für die tägliche Aktualisierung

WICHTIG:
Diese erste Stufe zeigt bis zu fünf aktuelle Überschriften und die Kurztexte, die in den Feeds stehen, mit Original-Link. Sie erstellt noch keine KI-Zusammenfassungen und keine unabhängige redaktionelle Einordnung. Es werden keine API-Schlüssel benötigt.

Quellen:
- Stadt Mannheim: https://www.mannheim.de/rss/nachrichten
- RNZ Mannheim/Metropolregion: https://www.rnz.de/feed/151-RL_metropolregion-mannheim_free.xml
- RNZ Kultur Regional: https://www.rnz.de/feed/166-RL_Kultur_regional_free.xml
- RNZ Sport Regional: https://www.rnz.de/feed/163-RL_Sport_regional_free.xml
- SWR Nachrichten: https://www.swr.de/~rss/index.xml

GitHub-Schritte:
1. index.html und sw.js im Repository durch die neuen Dateien ersetzen.
2. fetch_news.py neu ins Hauptverzeichnis hochladen.
3. In GitHub „Add file“ > „Create new file“ wählen und als Dateiname exakt
   .github/workflows/update-news.yml eingeben. Inhalt aus update-news.yml einfügen.
4. Commit changes.
5. Unter „Actions“ prüfen, ob „Update Mannheim am Morgen“ erfolgreich läuft.
6. Den ersten Lauf manuell über „Run workflow“ starten.

Zeit:
Der Ablauf ist auf ungefähr 08:30 Uhr deutscher Ortszeit ausgelegt. GitHub kann geplante Läufe verzögern; eine minutengenaue Zustellung ist nicht garantiert.
