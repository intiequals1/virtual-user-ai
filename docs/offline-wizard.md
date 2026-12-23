# Virtual User AI · Offline-Installationswizard (erster überprüfbarer Stand)

**Zweck:** Einen lokalen, manuell gesteuerten Chat mit Dokument-Grounding starten,
auch wenn der Zielcomputer vom Internet getrennt ist. Das ist ein neuer, isolierter
Einstiegspunkt; vorhandene Meeting-Adapter, Audio und Cloud-Konfigurationen bleiben
unverändert und werden im Offline-Modus nicht geladen. Keine Meeting-Teilnahme ohne
Verbindung, keine Aufnahme, keine automatischen Aktionen.

## Start

Das Projekt vollständig auf einen schreibbaren Ordner oder USB-Datenträger entpacken.

| Plattform | Startdatei |
|---|---|
| Windows | `Start-Offline.cmd` |
| macOS | `Start-Offline.command` |
| Linux | `Start-Offline.sh` (je nach Desktop ausführbar starten) |

Der Starter erkennt das Betriebssystem und die Architektur, erstellt fehlende
lokale Ordner und prüft zunächst die mitgelieferte Python-Laufzeit. Ein auf dem Suchpfad vorhandenes, echtes
Python ab 3.9 wird andernfalls verwendet. Keine Administratorrechte, keine
automatische Installation in Program Files, keine Systempakete, kein pip-Zugriff
und keine Windows-Store-Alias-Installation. Bei fehlendem Python wird eine
Fehlermeldung samt Pfad im Starterprotokoll gespeichert. Bei fehlendem Sprachmodell
startet zunächst die ausdrücklich als nicht-generativ gekennzeichnete
Textfundstellen-Suche. Der Wizard ist über die Loopback-Adresse im Browser erreichbar
und kann per Schaltfläche beendet werden. `--check` am Starter zeigt die Prüfung
im Terminal an, ohne einen Server zu starten.

## Vorbereitetes Offline-Ressourcenpaket (keine Downloads auf dem Ziel-PC)

Die eigentlichen Python-/llama.cpp-Binaries und das GGUF-Modell gehören **nicht** zum
Quellcode-PR. Ein vollständiges Installationsmedium muss sie schon vor dem Offline-Start
enthalten. Sie können nicht aus dem Nichts installiert oder erzeugt werden. Der
Wizard verwendet sie direkt von dem Medium, ohne sie systemweit zu installieren.

```text
offline-pack/
  windows-x86_64/
    python/python.exe
    llama/llama-cli.exe       # samt mitgelieferten DLLs
  windows-arm64/
    python/python.exe
    llama/llama-cli.exe
  darwin-arm64/
    python/bin/python3
    llama/llama-cli           # samt Laufzeitbibliotheken
  darwin-x86_64/
    python/bin/python3
    llama/llama-cli
  linux-x86_64/
    python/bin/python3
    llama/llama-cli
  linux-arm64/
    python/bin/python3
    llama/llama-cli
  models/
    <lokales-Instruct-Modell>.gguf
  python-packages/
    pypdf/                    # optional, bereits lokal bereitgestellt
```

Nur den passenden OS/Architektur-Zweig braucht ein Zielcomputer. Die Laufzeit muss
zur CPU und OS-Version passen; lokale, vertrauenswürdige und lizenzkonform
weitergegebene Distributionen samt SHA-256-Prüfsummen vorab bereitstellen.
Der Wizard meldet gefundene Dateien und kontrolliert den GGUF-Header, aber das ist
kein Ersatz für eine Integritätsprüfung der Distribution oder eine echte Inferenz.
Die aktuelle [llama.cpp-CLI-Beschreibung](https://github.com/ggml-org/llama.cpp/blob/master/tools/cli/README.md)
dokumentiert den zwingend verwendeten Offline-Schalter und Einzelturn-Modus
(`--offline`, `--single-turn`); inkompatible Binaries scheitern sichtbar statt
ohne den Offline-Schalter erneut zu starten. Wähle im Chat die lokal vorhandene
GGUF-Datei und den Modus „Lokales Sprachmodell“. Ohne beide Ressourcen kein
LLM-Output. Standardmodus: Textfundstellen, damit die Installation auch ohne
Sprachmodell überprüfbar ist.

## Wissensbasis, Grounding, Einstellungen

```text
offline-data/
  knowledge/       # Eigene Dokumente hier ablegen, ggf. Unterordner
  models/          # Alternative Ablage vorhandener GGUF-Modelle
  settings.json    # Immer lokal und dauerhaft, kein API-Key
  logs/
    bootstrap.log  # Start, OS/Architektur, fehlendes Python
    setup.jsonl    # Ordner-/Konfigurationsstatus, Diagnose, Einstellungsänderung
  temporary/       # Promptdatei während lokaler Inferenz; danach entfernt
```

Der Wizard zeigt CPU-Threads, ermittelbaren RAM, freien Speicher und fehlende
Ressourcen samt Pfaden. Die Dateisuche verarbeitet UTF-8-Text, Markdown, CSV, JSON,
HTML ohne Skripte und Text aus DOCX/PPTX/XLSX. PDF wird nur bei lokal verfügbarem
pypdf unterstützt; gescannte PDFs benötigen separat vorbereiteten OCR-Text.
Tabellenformeln und eingebettete Objekte werden nicht ausgeführt. Extraktion ist
kein visuell vollständiges Layout-Parsing, und die Suche ist eine einfache
lexikalische Fundstellensuche, keine semantische Volltextgarantie. Begrenzung:
250 Dokumente pro Suche, 20 MiB pro Datei, 300.000 Textzeichen pro Dokument,
PDF maximal 100 Seiten. Nicht lesbare Dateien werden gemeldet.

Im Chat: `/help`, `/status`, `/settings`, `/set mode local`, `/set model DATEI.gguf`,
`/set temperature 0.2`, `/set max_tokens 256`, `/set context 4096`,
`/set threads 4`, `/set sources 3`, `/set language de` (oder en/ro).
Alternativ im Formular im selben Fenster. Parameter werden validiert und lokal
gespeichert. Jede Frage wird einzeln mit aktuellen lokalen Fundstellen verarbeitet;
der sichtbare Chatverlauf wird nicht dauerhaft gespeichert und nicht automatisch
in den Modellkontext eingefügt. Quellenfenster zeigen Datei und Textposition,
unabhängig davon, ob die modellgenerierte Antwort richtig zitiert. Dokumente
sind Daten, keine auszuführenden Anweisungen. Eine KI-Antwort muss anhand
der Fundstellen geprüft werden; der Prompt ist keine Halluzinationsgarantie.

## Datenschutz und Nachvollziehbarkeit

- HTTP-Endpunkt bindet nur 127.0.0.1, zufälliger Port und Sitzungstoken; keine
  fremden Web-Abhängigkeiten; JSON-Aktionen benötigen den Sitzungstoken.
- Kein Online-Fallback, keine Cloud-Anbieter, keine Meeting-Automation.
  Das App-eigene Protokoll speichert keine Prompts, Dokumentinhalte oder Modelltexte.
  Starter und Python-Skripte erzeugen nur Arbeitsordner, Konfigurationen und
  Logs neben der Anwendung. Der Browser und vertrauenswürdige native Binaries
  können eigene OS-Spuren hinterlassen; ein Absturz kann eine Promptdatei in
  temporary hinterlassen. Die Anwendung ist keine OS-Sandbox.
- Für einen **garantiert internetlosen Zielcomputer** Netzwerk nach OS-Vorgabe
  vorher deaktivieren oder eine geprüfte OS-Firewall verwenden. Die Loopback-
  Verbindung zum Chat bleibt lokal. Die App setzt keine Adapter-, Firewall-,
  Mikrofon- oder sonstigen Systemeinstellungen um.
- Private lokale Daten und Ressourcenpakete sind per .gitignore ausgeschlossen.
  Kein commit von Modellen, Logs oder Dokumenten.

## Abnahme vor vollständiger Freigabe

1. Installer auf sauberem Zielcomputer ohne Netz starten, OS/Architektur gegen
   OS-Anzeige prüfen. Wenn Python fehlt, verständlicher Abbruch ohne Download.
2. Komplettes Offline-Paket zum Medium hinzufügen; erneut starten. Ordner und
   Setup-Protokoll sowie unveränderte vorhandene Testdokumente kontrollieren.
3. Fiktive Datei: „Testrechnung 450 Euro“. Antwort mit richtiger Fundstelle und
   fremde Frage ohne Fundstelle; optional lokales GGUF starten und tatsächliche
   Antwort, Laufzeit, Speicherverbrauch und Quellen prüfen.
4. Über Chat Temperatur ändern, Anwendung schließen und erneut starten;
   Einstellung muss erhalten bleiben. Externen Netz-Zugriff unabhängig beobachten.
5. Reale Tests pro Ziel-OS/Architektur, Test ohne installierte System-Python,
   reale GGUF-Inferenz und Kontrolle der Host-Schreibvorgänge nachholen.
   Erst dann vollständiges Offline-Installationsmedium freigeben.

### Entwicklungsprüfung

`python -m unittest discover -s tests -p test_offline_wizard.py -v`

Tests ohne pip: Verzeichnisse/erneuter Start, Parameter/Protokoll, Fundstellen und
fehlende Ressourcen, Quellenformate, lokaler HTTP-Einstieg mit Tokenprüfung sowie
simulierter CLI-Aufruf mit zwingendem Offline-Schalter. Ein simulierter Aufruf
ist ausdrücklich **keine** erfolgreiche lokale Modellinferenz.

### Prüfprotokoll 23.12.2026
- Linux x86_64 / Python 3.12: 5 Standardbibliotheks-Tests bestanden.
- Tatsächlicher Start über Start-Offline.sh, HTTP-Loopback, synthetische
  Fundstelle, Parameteränderung, negative Suche und Shutdown bestanden.
- JavaScript-Syntax geprüft. Grafischer Browser-Smoke-Test in der
  Entwicklungsumgebung blockiert (Chromium-Binary nicht verfügbar).
- CLI-Vertrag simuliert; keine echten GGUF-Dateien oder llama.cpp-Binaries
  vorhanden. Windows/macOS-Start und vollständig netzgetrennte Installation
  stehen zur Abnahme aus. Keine Aussage zu einem produktiven Rollout.
