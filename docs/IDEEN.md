# BookXP (Book Explorer): Ideen, Vorgehen und Technik

Stand: 29.12.2026. Gebaut bis Version 0.10.28. Die Ideen unten sind der Stand vor dem Bauen; was heute gilt, steht in [SPEC.md](SPEC.md).

Hinter jedem Punkt steht das Linear-Issue im Projekt „BookXP“. Ohne Link sind der Überblick über vorhandene Werkzeuge, verworfene Alternativen und reine Hinweise.

**Zum Lesen:** Von den genannten Werkzeugen und Bibliotheken wurde in diesem Gespräch **nichts ausprobiert**. Die Angaben stammen aus Projektseiten oder aus dem Vorwissen von Claude. Was besonders unsicher ist, steht mit „(ungeprüft)“ dabei. Vor dem Bauen an der Quelle nachprüfen.

## 1. Anlass und Ziel

Eröffnungsbücher als Polyglot `.bin`, PGN und EPD analysieren und durchblättern. BanksiaGUI und RookStudio können vieles davon, sind aber zu mächtig. Gesucht ist ein kleines, schnelles Werkzeug im Terminal, das Bücher ansieht, prüft und vergleicht. ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))

- **Eigenes Werkzeug**, nicht Teil von BenchLab
- Aufruf auf der Kommandozeile direkt neben der Buchdatei, etwa `bookx buch.bin` (Befehlsname ist ein Vorschlag) ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen), [ME-649](https://linear.app/merdmann/issue/ME-649))
- Die Lücke, soweit gesucht wurde: ein kleines Terminal-Werkzeug zum Ansehen, Prüfen und Vergleichen. „Ultimativ“ wäre zu viel versprochen, RookStudio deckt das Buchthema schon weitgehend ab.

### Warum nicht in BenchLab

In BenchLab entscheidet die Eröffnungsdatei über die Qualität eines Tests, und sie wird dort bisher nur teilweise geprüft. Ein Explorer würde dabei helfen:

- vor einem SPRT sehen, was in der Datei steckt, Doppelte oder schiefe Stellungen finden ([ME-610](https://linear.app/merdmann/issue/ME-610/prufen-saubern-export-zusammenfuhren-und-schnelleres-pgn-lesen), [ME-615](https://linear.app/merdmann/issue/ME-615/buch-tuning-mit-benchlab-prufen-gewichte-anpassen-alt-gegen-neu-per))
- Eröffnungen aus Partien nachschlagen, bei denen neu und alt auffällig abschneiden ([ME-614](https://linear.app/merdmann/issue/ME-614/eroffnungen-nachschlagen-bei-denen-neue-und-alte-engine-version))
- zwei Bücher oder Versionen vergleichen (wie bei den Buch-Matches gegen Cerebellum) ([ME-609](https://linear.app/merdmann/issue/ME-609/zwei-bucher-vergleichen-lucken-gegenuber-pgn-statistik))

Stöbern und Bearbeiten passt aber nicht zum Testen. Entscheidung: separat.

## 2. Formate und Ansicht

| Format | Ansicht |
|---|---|
| Polyglot `.bin` | Eröffnungsbaum mit Gewichten in Prozent ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen)) |
| PGN | Baum direkt aus den Partien, mit Partienzahl und Bilanz je Zug ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen)) |
| EPD | Stellungsliste; Baum nur, wenn sich die Zwischenstellungen rekonstruieren lassen ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen)) |

- Ein Polyglot-Buch speichert keine Stellungen, nur Schlüssel. Man erreicht Stellungen über Züge ab der Grundstellung oder über eine eingegebene FEN. ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))
- Ansicht: links das Brett, daneben die Züge als aufklappbarer Baum. Bei `.bin` wächst der Baum beim Aufklappen aus dem Buch. ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))

## 3. Funktionen

**Erste Version**
- Datei öffnen, im Baum blättern, Züge mit Gewichten; EPD-Stellungen blättern ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))
- Suchen: FEN, Zugfolge, ECO-Code, Eröffnungsname ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))
- Eröffnungsnamen an jeder Stellung ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen), [ME-638](https://linear.app/merdmann/issue/ME-638/deutsche-eroffnungsnamen-anzeigen))

**Danach (für die Buch-Matches am nützlichsten)**
- Zwei Bücher vergleichen: was fehlt, was anders gewichtet ist ([ME-609](https://linear.app/merdmann/issue/ME-609/zwei-bucher-vergleichen-lucken-gegenuber-pgn-statistik), [ME-617](https://linear.app/merdmann/issue/ME-617/grafische-ansicht-zwei-bucher-vergleichen-pfeile-auf-dem-brett))
- Lücken: häufige Züge aus PGN, die im Buch fehlen ([ME-609](https://linear.app/merdmann/issue/ME-609/zwei-bucher-vergleichen-lucken-gegenuber-pgn-statistik), [ME-636](https://linear.app/merdmann/issue/ME-636/statistik-und-lucken-auch-ab-eigener-startstellung-auswerten))

**Weitere Ideen**
- Prüfen und säubern: doppelte, illegale, gespiegelte, beendete und stark einseitige Stellungen, Zugumstellungen ([ME-610](https://linear.app/merdmann/issue/ME-610/prufen-saubern-export-zusammenfuhren-und-schnelleres-pgn-lesen), [ME-616](https://linear.app/merdmann/issue/ME-616/prufen-zugumstellungen-anzeigen))
- Statistik: Tiefe, Breite, Verteilung je Eröffnung ([ME-609](https://linear.app/merdmann/issue/ME-609/zwei-bucher-vergleichen-lucken-gegenuber-pgn-statistik), [ME-636](https://linear.app/merdmann/issue/ME-636/statistik-und-lucken-auch-ab-eigener-startstellung-auswerten))
- Stellung mit einer Engine (SiCE) bewerten, schlechte Buchzüge markieren ([ME-611](https://linear.app/merdmann/issue/ME-611/engine-bewertung-der-buchzuge-linien-uben-gewichte-aus-partien), [ME-652](https://linear.app/merdmann/issue/ME-652))
- Export: Teilbaum als PGN, EPD oder `.bin`, Filtern nach Tiefe und Gewicht ([ME-610](https://linear.app/merdmann/issue/ME-610/prufen-saubern-export-zusammenfuhren-und-schnelleres-pgn-lesen))
- Lernen: eine Linie als Übung abfragen ([ME-611](https://linear.app/merdmann/issue/ME-611/engine-bewertung-der-buchzuge-linien-uben-gewichte-aus-partien), [ME-652](https://linear.app/merdmann/issue/ME-652))

Eher lesen und prüfen als bearbeiten (Vorschlag aus der BenchLab-Überlegung). ([ME-610](https://linear.app/merdmann/issue/ME-610/prufen-saubern-export-zusammenfuhren-und-schnelleres-pgn-lesen))

### Idee: Buch-Tuning mit BenchLab

Der Kern von BookXP wird eine eigene, importierbare Python-Bibliothek. BookXP bleibt ein eigenständiges Werkzeug, BenchLab könnte den Kern aber nutzen, um ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen), [ME-615](https://linear.app/merdmann/issue/ME-615/buch-tuning-mit-benchlab-prufen-gewichte-anpassen-alt-gegen-neu-per)):

- Bücher vor einem Match zu prüfen ([ME-615](https://linear.app/merdmann/issue/ME-615/buch-tuning-mit-benchlab-prufen-gewichte-anpassen-alt-gegen-neu-per), [ME-610](https://linear.app/merdmann/issue/ME-610/prufen-saubern-export-zusammenfuhren-und-schnelleres-pgn-lesen))
- Gewichte nach Ergebnissen aus Testpartien anzupassen ([ME-615](https://linear.app/merdmann/issue/ME-615/buch-tuning-mit-benchlab-prufen-gewichte-anpassen-alt-gegen-neu-per), [ME-611](https://linear.app/merdmann/issue/ME-611/engine-bewertung-der-buchzuge-linien-uben-gewichte-aus-partien))
- die alte und die neue Fassung per SPRT gegeneinander zu testen ([ME-615](https://linear.app/merdmann/issue/ME-615/buch-tuning-mit-benchlab-prufen-gewichte-anpassen-alt-gegen-neu-per))

Das Anpassen der Gewichte wäre neu, BookXP selbst soll bisher nur ansehen und prüfen. Reines Gewichte-Tuning schließt fehlende Stellungen nicht: Bei den beiden bisherigen Buch-Matches lag die Lücke vor allem dort.

## 4. Vorhandene Werkzeuge

### jja (GPL-3, Rust, als Beta gekennzeichnet)

[Dokumentation](https://docs.rs/crate/jja/latest). Das vielseitigste gefundene Kommandozeilenwerkzeug für Buchdateien. Keine grafische Oberfläche.

- **Ansehen:** Dateiinfo, Stellung suchen, ECO-Eröffnungen durchblättern
- **Bücher:** aus PGN bauen, bearbeiten, zusammenführen, als JSON ausgeben und zurückholen
- **Liest:** Polyglot, Arena (ABK), CTG, OBK, BrainLearn
- **Schreibt:** Polyglot, Arena, BrainLearn
- **Testen:** Buch gegen Buch mit Zufallspartien, Perft
- **Sonstiges:** ChessBase-Archive entpacken, Syzygy abfragen, `jja quote` (zufälliges Schachzitat, ohne Bedeutung für BookXP)
- Laut Versionshinweisen kann 0.10.0 auch ChessBase-, Scid- und PGN-Datenbanken (ungeprüft)
- Fehlt: eine Bilanz je Zug aus PGN und das Lesen von EPD wurden nicht gefunden

### Weitere Kommandozeilenwerkzeuge

- [polyglot](https://manpages.ubuntu.com/manpages/focal/man6/polyglot.6.html): `make-book`, `merge-book`, `dump-book`; stabil, in Linux-Paketquellen, nur Polyglot
- [pgn-extract](https://www.cs.kent.ac.uk/~djb/pgn-extract/): filtert und säubert PGN vor dem Buchbau, baut selbst keine Bücher
- [cbookview](https://github.com/mlang/cbookview) (BSD): Polyglot im Terminal durchklicken. Vor dem Bauen einmal ausprobieren.
- **SiCE**: eigenes `makebook` für `.bin` aus PGN
- Vorschlag: jja für Formate und Umwandeln, polyglot als robuste Alternative beim Bauen und Zusammenführen, pgn-extract zum Vorfiltern ([ME-612](https://linear.app/merdmann/issue/ME-612/grafische-ansicht-im-browser-und-jja-anbindung-fur-ctg-abk-obk))

### Grafische Programme

**BanksiaGUI** ([Versionsverlauf](https://banksiagui.com/versions-history/))
- Betrachter für Polyglot, PGN, EPD und eigene Buchformate
- Bücher bauen aus Partien mit Filtern (Elo, Länge, Häufigkeit, Farbe) und Gewichtung nach Ergebnis, oder per Engine-Suche
- Konvertieren, zusammenführen, Turnierbücher verwalten
- Einen Editor von Hand habe ich dort nicht gefunden

**RookStudio** (MIT, [GitHub](https://github.com/jromang/rookstudio))
- EPD, PGN, Polyglot, CTG auf dem Brett durchblättern, Baum neben Datenbanken
- Prüfen und säubern: illegale, doppelte, gespiegelte und beendete Stellungen
- Polyglot von Hand bearbeiten, Buch lernt aus Partien
- Bauen aus PGN oder Lichess-Daten, Ergebnisse je Eröffnung nach Turnieren

**Scid vs. PC:** hat nach Claudes Kenntnis ein grafisches Buchfenster (ungeprüft).

**Anleihen für BookXP:** Prüfen/Säubern, Baum, Ergebnisse je Zug. ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen), [ME-610](https://linear.app/merdmann/issue/ME-610/prufen-saubern-export-zusammenfuhren-und-schnelleres-pgn-lesen))

## 5. Technik

### Sprache und Bibliotheken: Textual oder ratatui

| | **Textual** (Python) | **ratatui** (Rust) |
|---|---|---|
| Stil | fertige Widgets (Baum, Tabelle), CSS-artiges Layout, Maus | Bausteine, Ereignisschleife selbst schreiben |
| Aufwand | gering | deutlich höher |
| Eine Datei | PyInstaller, größer, startet langsamer | von Haus aus, klein und schnell |
| Schach | python-chess liest `.bin`, PGN, EPD | z. B. shakmaty, pgn-reader, Polyglot teils selbst |
| jja | als Programm aufrufen | ebenso; Einbinden als Bibliothek (ungeprüft) |
| Vertraut | ja | neu |

**Empfehlung: Python mit [Textual](https://textual.textualize.io) und [python-chess](https://python-chess.readthedocs.io).** ratatui ([ratatui.rs](https://ratatui.rs)) lohnt sich erst, wenn sehr große PGN-Dateien zu langsam werden oder eine kleine Binärdatei wichtig ist. ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))

### jja anbinden

1. **Textual ruft jja als Programm auf** (empfohlen): Die TUI liest das Buch selbst mit python-chess zum Blättern. Zusammenführen, Bauen aus PGN oder Umwandeln von CTG und ABK startet `jja` im Hintergrund. jja muss installiert oder mitgepackt sein. ([ME-612](https://linear.app/merdmann/issue/ME-612/grafische-ansicht-im-browser-und-jja-anbindung-fur-ctg-abk-obk), [ME-637](https://linear.app/merdmann/issue/ME-637/ctg-abk-und-obk-bucher-mit-echten-dateien-testen))
2. **ratatui mit jja als Rust-Bibliothek:** alles in einem Programm, Eignung ungeprüft.

jja nicht als Kern: Zum Durchklicken eines Baums wäre ein Programmaufruf pro Stellung umständlich.

**Lizenz:** jja ist GPL-3. Wird es fest eingebunden oder mitgeliefert, ist es am saubersten, BookXP ebenfalls unter GPL-3 zu stellen (passt zu SiCE und BenchLab). ([ME-650](https://linear.app/merdmann/issue/ME-650))

### Machbarkeit in der TUI

Suchen, Prüfen, Statistik, Lücken, Export und Engine-Bewertung sind Listen, Tabellen und Bäume, das kann Textual gut. Schwächer ist eine TUI beim Vergleich zweier Bücher auf schmalen Bildschirmen und bei Diagrammen oder Pfeilen auf dem Brett. Dafür wäre später eine Weboberfläche angenehmer. ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen), [ME-617](https://linear.app/merdmann/issue/ME-617/grafische-ansicht-zwei-bucher-vergleichen-pfeile-auf-dem-brett))

### Brett und Figuren

| | König | Dame | Turm | Läufer | Springer | Bauer |
|---|---|---|---|---|---|---|
| Weiß | ♔ | ♕ | ♖ | ♗ | ♘ | ♙ |
| Schwarz | ♚ | ♛ | ♜ | ♝ | ♞ | ♟ |

```
8 ♜ ♞ ♝ ♛ ♚ ♝ ♞ ♜
7 ♟ ♟ ♟ ♟ ♟ ♟ ♟ ♟
6 · · · · · · · ·
5 · · · · · · · ·
4 · · · · · · · ·
3 · · · · · · · ·
2 ♙ ♙ ♙ ♙ ♙ ♙ ♙ ♙
1 ♖ ♘ ♗ ♕ ♔ ♗ ♘ ♖
  a b c d e f g h
```

- Das Aussehen hängt von der Schrift ab. Auf dunklem Hintergrund wirken die Farben oft vertauscht, deshalb besser die ausgefüllten Figuren selbst einfärben. ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))
- BenchLab und die SiCE-Webseite nutzen keine Bibliothek, sondern eigene schlichte SVG-Figuren (`watch/pieces.py` in BenchLab, `website/src/pieces.py` in SiCE), 64 Quadrate, letzter Zug grün markiert (BenchLab). In einer Weboberfläche übernehmbar, in der TUI nicht (auch nicht über textual-serve). ([ME-612](https://linear.app/merdmann/issue/ME-612/grafische-ansicht-im-browser-und-jja-anbindung-fur-ctg-abk-obk))

### Idee: Brettfarben in den Einstellungen

- Die Farbe des Bretts ist in den Einstellungen der Anwendung wählbar. ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))
- **Blau** soll der Standard werden (Michael gefällt es am besten): helle Felder `#7d98ad`, dunkle Felder `#4f6b83`, letzter Zug `#8a7a2e`. ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))
- Weitere Farben aus dem Entwurf: Holz, Grün, Grau.

### Im Browser und grafisch

1. **Dieselbe TUI im Browser mit [textual-serve](https://github.com/Textualize/textual-serve)** (bevorzugt von Michael): eine Oberfläche, Browser fast geschenkt, sieht nach Terminal aus. ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))
   ```python
   from textual_serve.server import Server
   Server("python -m bookx buch.bin").serve()
   ```
   Standardmäßig nur auf dem eigenen Rechner erreichbar. Nicht ungeschützt ins Netz stellen, eine Anmeldung bringt textual-serve wohl nicht mit (ungeprüft).
2. **Alternativen** (ungeprüft):
   - [textual-web](https://github.com/Textualize/textual-web): gibt die App über den Dienst des Herstellers im Internet frei; lokal unnötig
   - [ttyd](https://github.com/tsl0922/ttyd): jedes Terminalprogramm im Browser, auch ratatui; `ttyd -W bookx buch.bin`, Passwortschutz mit `-c name:passwort`
   - [GoTTY](https://github.com/sorenisanerd/gotty): ähnlich wie ttyd
3. **Eigene Weboberfläche** (für „schön“): kleiner lokaler Server über dem Kern, Brett etwa mit [chessground](https://github.com/lichess-org/chessground) (GPL-3) oder eigenen SVG-Figuren. Aufruf etwa `bookx --web buch.bin`. ([ME-612](https://linear.app/merdmann/issue/ME-612/grafische-ansicht-im-browser-und-jja-anbindung-fur-ctg-abk-obk), [ME-617](https://linear.app/merdmann/issue/ME-617/grafische-ansicht-zwei-bucher-vergleichen-pfeile-auf-dem-brett))
4. **Desktop-Programm:** die Weboberfläche mit [pywebview](https://pywebview.flowrl.com) in ein eigenes Fenster packen. Nutzt das Browser-Modul des Systems (macOS: WebKit), bleibt klein. HTML, CSS und JavaScript als Daten einpacken (ungeprüft). ([ME-612](https://linear.app/merdmann/issue/ME-612/grafische-ansicht-im-browser-und-jja-anbindung-fur-ctg-abk-obk))
   ```python
   import threading, webview
   from server import run   # eigener lokaler Webserver

   threading.Thread(target=run, args=(8777,), daemon=True).start()
   webview.create_window("Book Explorer", "http://127.0.0.1:8777")
   webview.start()
   ```
5. **Tauri** ([tauri.app](https://tauri.app)): Desktop-App, passt zu Rust, mehr Aufwand beim Bauen und Verteilen.

### Eine einzige Datei

Python steckt bei Textual immer drin.

| Weg | Python nötig | Eigenschaften |
|---|---|---|
| `.pyz` | ja | kleine Datei mit allen Bibliotheken; reicht für den Eigengebrauch |
| [PyInstaller](https://pyinstaller.org) `--onefile` | nein | grob 15 bis 30 MB (geschätzt), startet etwas langsamer, je Betriebssystem einzeln bauen; bequemer zum Weitergeben; macOS kann beim ersten Start warnen ([ME-611](https://linear.app/merdmann/issue/ME-611/engine-bewertung-der-buchzuge-linien-uben-gewichte-aus-partien)) |

Bei PyInstaller die Stildateien von Textual als Zusatzdaten einpacken.

## 6. Vorgehen

1. Spezifikation und Issues, bevor Code entsteht ([ME-651](https://linear.app/merdmann/issue/ME-651))
2. **Kern** in Python ohne Oberfläche (Bücher lesen, Baum, Statistik) ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))
3. **TUI** mit Textual darauf, erste Version: Blättern, Suchen, Eröffnungsnamen ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen))
4. Vergleich und Lückensuche ([ME-609](https://linear.app/merdmann/issue/ME-609/zwei-bucher-vergleichen-lucken-gegenuber-pgn-statistik))
5. Browser über textual-serve, eine Datei, jja optional ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen), [ME-611](https://linear.app/merdmann/issue/ME-611/engine-bewertung-der-buchzuge-linien-uben-gewichte-aus-partien), [ME-612](https://linear.app/merdmann/issue/ME-612/grafische-ansicht-im-browser-und-jja-anbindung-fur-ctg-abk-obk))
6. Später bei Bedarf eine Weboberfläche auf demselben Kern, so wird nichts doppelt programmiert ([ME-612](https://linear.app/merdmann/issue/ME-612/grafische-ansicht-im-browser-und-jja-anbindung-fur-ctg-abk-obk))

## 7. Aufwand (grobe Schätzung, Arbeitszeit von Claude)

| Teil | Zeit |
|---|---|
| Erste Version (Blättern, Baum, Suchen, Eröffnungsnamen, `.bin`, PGN, EPD) | 1 bis 2 Stunden ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen)) |
| Prüfen, Vergleichen, Lücken | 1 bis 2 Stunden ([ME-609](https://linear.app/merdmann/issue/ME-609/zwei-bucher-vergleichen-lucken-gegenuber-pgn-statistik), [ME-610](https://linear.app/merdmann/issue/ME-610/prufen-saubern-export-zusammenfuhren-und-schnelleres-pgn-lesen)) |
| textual-serve, eine Datei, jja | 30 bis 60 Minuten ([ME-608](https://linear.app/merdmann/issue/ME-608/erste-version-kern-bibliothek-und-textual-oberflache-blattern-suchen), [ME-611](https://linear.app/merdmann/issue/ME-611/engine-bewertung-der-buchzuge-linien-uben-gewichte-aus-partien), [ME-612](https://linear.app/merdmann/issue/ME-612/grafische-ansicht-im-browser-und-jja-anbindung-fur-ctg-abk-obk)) |
| Tests und Doku in beiden Sprachen | etwa 1 Stunde ([ME-613](https://linear.app/merdmann/issue/ME-613/bkx-auf-dem-imac-unter-macos-testen), [ME-639](https://linear.app/merdmann/issue/ME-639/bookxp-zweisprachig-englisch-standard-und-deutsch)) |

Zusammen etwa 4 bis 6 Stunden, plus Zeit zum Ausprobieren und Entscheiden. Unsicher ist vor allem das Verhalten bei sehr großen PGN-Dateien.

## 8. Sonstiges

Früher unter „Offen“, inzwischen entschieden oder erledigt:

- Name des Befehls (`bookx` oder `bkx`): erledigt, `bkx` ([ME-649](https://linear.app/merdmann/issue/ME-649))
- Lizenz: erledigt, GPL-3.0-or-later ([ME-650](https://linear.app/merdmann/issue/ME-650))
- Spezifikation: erledigt, [SPEC.md](SPEC.md) ([ME-651](https://linear.app/merdmann/issue/ME-651))
- Engine-Bewertung und Linien üben in der grafischen Ansicht: erledigt in 0.8.6 ([ME-652](https://linear.app/merdmann/issue/ME-652))
- cbookview vorab ansehen: nicht geschehen und durch den Bau überholt, kein Issue

## 9. Offen

- Brett drehen, um ein Buch aus Sicht von Schwarz anzusehen: erledigt in 0.10.0 ([ME-658](https://linear.app/merdmann/issue/ME-658))
- Befehlspalette und Meldungen zu falschen Optionen auf Deutsch: erledigt in 0.10.0 ([ME-659](https://linear.app/merdmann/issue/ME-659))
- Release auf GitHub mit fertiger Mac-Datei: erledigt, zuerst 0.10.3 ([ME-660](https://linear.app/merdmann/issue/ME-660))
- Ein echtes SPRT-Match mit zwei Büchern: gelaufen am 28./29.12.2026. Ein mit `--tune` angepasstes `gm2600.bin` (38.445 Partien) gegen das Original, SiCE 0.3.77, 6+0,06, 7.700 Partien: Elo +0,2 ± 4,5, H0 angenommen, also kein Gewinn nachweisbar ([ME-615](https://linear.app/merdmann/issue/ME-615/buch-tuning-mit-benchlab-prufen-gewichte-anpassen-alt-gegen-neu-per))
