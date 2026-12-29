# BookXP (Book Explorer)

Ein kleines Terminal-Werkzeug zum Ansehen von Eröffnungsbüchern: Polyglot `.bin`, PGN und EPD. Es ändert nie eine geöffnete Datei; Geschriebenes geht in eine neue Datei.

Webseite: <https://silitho.github.io/BookXP/de/> · Wiki: <https://github.com/silitho/BookXP/wiki/Startseite>

## Terminalmodus

![BookXP im Terminal: großes Brett mit gezeichneten Figuren, Baum der Buchzüge und Zugtabelle](docs/img/terminal-de.png)

## Webmodus

![BookXP im Browser: Brett mit Pfeilen, Baum, Zugtabelle und Bewertung der Engine](docs/img/web-de.png)

## Installieren

Auf einem Mac mit Apple Silicon ab macOS 27 gibt es die fertige Datei im [neuesten Release](https://github.com/silitho/BookXP/releases/latest); sie braucht kein Python ([so startest du sie](https://silitho.github.io/BookXP/de/download.html)).

Sonst: Python 3.9 oder neuer.

```sh
python3 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -e ".[web,test]"
```

## Benutzen

```sh
.venv/bin/bkx pfad/zum/buch.bin       # oder .pgn / .epd
.venv/bin/bkx buch.bin --web          # im Browser unter http://127.0.0.1:8000
```

`--lang de|en` (Standard Englisch; der Einstellungsdialog `s` speichert die Sprache), `--theme blue|wood|green|gray` (auch `blau|holz|gruen|grau`), `--names de|en` (nur Eröffnungsnamen), `--ply N` (Tiefe bei PGN, Standard 40), `--port N` (Standard 8000; ein belegter Port wird gemeldet). BookXP gibt es auf Englisch und Deutsch. Die Tasten stehen in [help_de.md](help_de.md) (englisch: [help.md](help.md)).

Der Kern (`bkx.core`) lässt sich ohne Oberfläche importieren.

Die Versionsnummer steht im Kopf neben dem Namen und wird mit `bkx --version` ausgegeben.

In der Terminal-Oberfläche wächst das Brett mit dem Fenster: Große Fenster bekommen gezeichnete Pixelfiguren mit Schatten und Kontur (am größten ab etwa 160 × 50 Zeichen). iTerm2, Ghostty und kitty zeigen die Figuren als Bilder.

## Grafische Ansicht

`bkx buch.bin --gui` öffnet eine Seite unter http://127.0.0.1:8000 mit gezeichneten Figuren, Feldkoordinaten und aufklappbarem Baum der Buchzüge; „Drehen“ (in der Terminal-Oberfläche Taste `f`) zeigt es aus Sicht von Schwarz. Unter dem Brett geht es an den Anfang, zurück oder vor, dort wird ein Zug eingegeben, der beste Buchzug der Engine und die bekannten Varianten gezeigt. Knöpfe wählen Sprache (`EN`, `DE`) und Brettfarbe; „Hilfe“ (oder `?`, auch im Terminal) erklärt die Bedienung. Die Seite meldet, wenn sie BookXP nicht erreicht. `--window` zeigt sie in einem eigenen Fenster (`pip install -e ".[window]"`). Auch dort bewertet eine Engine die Züge („Engine“, mit `--engine pfad/zu/sice`) und lassen sich Linien üben („Üben“).

## CTG, ABK, OBK

Mit installiertem [jja](https://github.com/silitho/jja/releases) öffnet BookXP auch diese Bücher; `--export neu.bin` wandelt sie dauerhaft um. Bei CTG sind Anteile und Gewichte die von jja errechneten, nicht Partienzahlen; Züge mit Gewicht 0 stehen mit 0 % in der Liste. jja 0.10.0 liest CTG-Bücher falsch, nimm dafür den [neueren Build](https://github.com/silitho/jja/releases).

## Auswerten und schreiben

```sh
bkx a.bin --compare b.bin            # Unterschiede
bkx a.bin --gaps partien.pgn         # häufige Züge, die fehlen
bkx a.bin --gui --compare b.bin      # beide Bücher auf einem Brett, mit Pfeilen
bkx a.bin --stats
bkx a.bin --check                    # listet auch Zugumstellungen; und --clean neu.bin
bkx partien.pgn --export buch.bin --depth 24 --min-share 2
bkx a.bin --merge b.bin --export zusammen.bin
bkx partien.pgn --versus             # wo schneidet „new“ auffällig ab
bkx alt.bin --sprt neu.bin --engine pfad/zu/sice   # BenchLab-Match; --start führt es aus
bkx a.bin --tune partien.pgn --export neu.bin
bkx a.bin --eval --engine pfad/zu/sice --movetime 1
```

`--stats` und `--gaps` werten Partien mit eigener Startstellung ab dieser aus und melden ihre Zahl.

Mit `--print` kommt das Ergebnis als Text statt in der Oberfläche.

## Eine einzige Datei

`tools/build_app.sh` baut `build/bkx` (etwa 25 MB, ohne installiertes Python lauffähig, auch mit `--web`, `--gui` und `--window`).

## Testen

```sh
.venv/bin/pytest
```

## Lizenz

GPL-3.0-or-later (BookXP baut auf python-chess auf, das unter GPL-3 steht). Fremde Daten: [THIRD_PARTY.md](THIRD_PARTY.md).
