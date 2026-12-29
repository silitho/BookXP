# BookXP: Spezifikation

BookXP (Book Explorer) zeigt Schach-Eröffnungsbücher im Terminal an. BookXP ändert nie eine geöffnete Datei; was geschrieben wird, geht in eine neue Datei.

## 1. Aufruf

- Der sichtbare Name ist BookXP: im Kopf der Terminal-Oberfläche, im Titel von `--web`, `--gui` und `--window` und bei `--version`. Daneben steht überall die Versionsnummer („BookXP 0.8.3“): im Kopf der Terminal-Oberfläche (damit auch bei `--web`), im Kopf der Seite bei `--gui` und `--window` und im Titel von Browser-Tab und Fenster. Der Befehl heißt `bkx`, alles klein.
- `bkx DATEI` öffnet die Datei; `bookx` ist ein zweiter Name für denselben Befehl.
- Die Endung bestimmt das Format: `.bin` (Polyglot), `.pgn`, `.epd` (Groß- und Kleinschreibung egal).
- Fehlende Datei, unbekannte Endung oder kaputte `.bin` (Größe kein Vielfaches von 16 Byte): Fehlermeldung in einem Satz, Rückgabewert 2.
- `--theme blue|wood|green|gray` wählt die Brettfarbe für diesen Lauf; die deutschen Namen `blau|holz|gruen|grau` gelten weiter.
- `--lang en|de` wählt die Sprache für diesen Lauf (Abschnitt 18).
- `--ply N` begrenzt die Tiefe beim Lesen von PGN (Halbzüge, Standard 40).
- `--web` zeigt dieselbe Oberfläche über textual-serve im Browser, nur auf 127.0.0.1.

## 2. Kern (`bkx.core`, ohne Oberfläche importierbar)

Jede Quelle liefert zu einer Stellung eine Liste von Buchzügen.

- **Polyglot:** alle Einträge zur Stellung, absteigend nach Gewicht; Anteil = Gewicht durch Summe der Gewichte in Prozent (Summe 0: Anteil 0).
- **PGN:** nur Hauptvarianten. Je Zug Zahl der Partien, Siege Weiß, Remis, Siege Schwarz; absteigend nach Partien; Anteil = Partien durch Summe der Partien. Partien mit Ergebnis `*` zählen als Partie, aber in keiner der drei Ergebnisspalten. Partien mit eigener Startstellung (FEN-Kopf) zählen ab dieser Stellung.
- **EPD:** eine Liste der Stellungen in Dateireihenfolge; unlesbare Zeilen werden übersprungen und gezählt. Ein Zug gehört zum Baum, wenn die entstehende Stellung in der Datei steht.
- Große PGN-Dateien (ab 2 MB) werden nach dem ersten Lesen in `~/.cache/bkx` (oder `BKX_CACHE`) zwischengespeichert. Eine geänderte Datei oder andere Tiefe wird neu gelesen; ein kaputter Zwischenspeicher wird ignoriert.
- Zugumstellungen: gleiche Figurenstellung, Zugrecht, Rochaderechte und En-passant-Möglichkeit ergeben dieselben Züge.

## 3. Eröffnungsnamen

- Datensatz: lichess-org/chess-openings (CC0), Namen englisch.
- Die Namen folgen der Sprache (Abschnitt 18), Standard also Englisch. `--names de|en` setzt für einen Lauf nur die Sprache der Namen. Das gilt auch für `--gui`, `--window`, Suche, Statistik und die Namensspalte bei EPD.
- Die deutschen Namen entstehen aus den englischen: bekannte Eröffnungen aus einer Tabelle („Spanische Partie“, „Sizilianische Verteidigung“, „Abgelehntes Damengambit“), sonst nach der Art der Linie („Najdorf-Variante“, „Marshall-Angriff“, „Abtauschvariante“). Züge in deutschen Namen haben deutsche Figurenbuchstaben. Eigennamen und Bezeichnungen ohne gebräuchliche deutsche Form bleiben.
- Name einer Stellung = Eintrag für genau diese Stellung; gibt es keinen, gilt der letzte benannte Name entlang der gespielten Züge.

## 4. Suche

Eine Eingabe, in dieser Reihenfolge gedeutet:

1. **FEN** (enthält `/`; vier bis sechs Felder): springt zu dieser Stellung. Ungültige FEN: keine Treffer.
2. **ECO-Code** (`A00` bis `E99`): alle Eröffnungen mit diesem Code.
3. **Zugfolge** ab der Grundstellung, mit oder ohne Zugnummern, Figurenbuchstaben deutsch (K D T L S) oder englisch (K Q R B N).
4. **Name:** alle Wörter müssen im deutschen oder im englischen Namen vorkommen, Groß- und Kleinschreibung egal.

Jeder Treffer zeigt ECO, Name, Züge und ob die Stellung in der Datei vorkommt (Züge vorhanden oder, bei EPD, Stellung enthalten).

## 5. Oberfläche

- Bereiche: Brett mit Name und Zugfolge; Baum (bei EPD zusätzlich die Stellungsliste); Tabelle der Züge. Unter 100 Spalten Breite untereinander.
- Bei EPD steht der Cursor zu Beginn in der Stellungsliste; das Brett zeigt die markierte Stellung, `Enter` wechselt zu den Zügen.
- Züge werden mit den Figurenbuchstaben der Sprache angezeigt (englisch K Q R B N, deutsch K D T L S).
- Tasten: `↑↓` Auswahl, `Enter` oder `→` Zug ausführen, `←` zurück, `Pos1` Grundstellung (klappt auch den Baum bis auf die ersten Züge zu), `f` Brett drehen, `/` Suchen, `s` Einstellungen, `q` Ende. Die Tastenzeile nennt nur Zurück, Hilfe, Suchen und Ende; alle anderen Tasten, auch `Ctrl+P`, stehen in der Hilfe.
- **Hilfe** (`?`): steht als erste Taste in der Tastenzeile („Hilfe“), auch bei 80 Spalten sichtbar. Sie zeigt alle Tasten samt `f`, `?` und `Ctrl+P`; passt sie nicht auf den Schirm, lässt sie sich mit `↑` `↓` rollen. `Esc` schließt.
- Brett: Figuren (siehe Brettgröße), Weiß weiß und Schwarz schwarz gefärbt; letzter Zug markiert; Feldkoordinaten links (8 bis 1) und unten (a bis h).
- **Brettgröße:** Das Brett (auch beim Üben) nimmt die größte Stufe, die ins Fenster passt, und wird beim Ändern der Fenstergröße neu gezeichnet. Ein Feld ist 11×5, 9×4 oder 7×3 Zeichen groß, mit aus Blockzeichen gezeichneten Figuren (Pixelgrafik): an der rechten Seite schattiert und in den Stufen 11×5 und 9×4 mit dunkler Kontur; weiße Figuren sind weiß, schwarze mit Kontur dunkelgrau, ohne Kontur (7×3) schwarz. In kleinen Fenstern 5×2 oder 3×1 mit den Unicode-Figuren.
- **Bildfiguren:** In iTerm2, Ghostty und kitty ist das Brett (auch beim Üben) ein Bild mit den Figuren der grafischen Ansicht, so groß, wie es ins Fenster passt; die Koordinaten stehen als Text daneben. In allen anderen Terminals, auch in Apples Terminal, unter `--web` und vor Python 3.12, bleiben die Zeichenfiguren.
- **Brett drehen** (`f`): zeigt das Brett aus Sicht von Schwarz und wieder zurück. Dann ist h1 oben links, die Koordinaten laufen links von 1 bis 8 und unten von h bis a; Figuren und letzter Zug drehen mit. Das Üben zeigt das Brett in der gerade gewählten Richtung. Die Richtung wird nicht gespeichert.

## 6. Einstellungen

- Brettfarbe: Blau (Standard), Holz, Grün, Grau.
- Sprache: Englisch (Standard) oder Deutsch (Abschnitt 18).
- Gespeichert in `~/.config/bkx/config.json` (oder dem Pfad in `BKX_CONFIG`). Eine fehlende oder kaputte Datei ergibt die Standardwerte.

| Farbe | hell | dunkel | letzter Zug |
|---|---|---|---|
| Blau | `#7d98ad` | `#4f6b83` | `#8a7a2e` |
| Holz | `#8c7a62` | `#66533f` | `#4f7a4a` |
| Grün | `#8a9b70` | `#5b7343` | `#a8862c` |
| Grau | `#909090` | `#646464` | `#3f74a8` |

## 8. Vergleich, Lücken, Statistik

Alle drei laufen die Stellungen ab der Grundstellung (Lücken und Statistik einer PGN auch ab den Startstellungen ihrer Partien) entlang der Züge des Buchs ab, jede Stellung einmal (Zugumstellungen), höchstens `--depth` Halbzüge (Standard 30) und höchstens 100 000 Stellungen. Wird die Grenze erreicht, steht das im Ergebnis.

### Vergleich (`--compare B`, Taste `v`)

- Abgelaufen werden die Züge beider Bücher zusammen.
- Ein **Unterschied** ist ein Zug, den nur ein Buch hat (in einer Stellung, die beide kennen), oder dessen Anteile um mindestens 10 Prozentpunkte abweichen.
- Außerdem gezählt: Stellungen, die nur in A und nur in B Züge haben.
- Liste nach Tiefe, dann nach Abweichung absteigend.
- Solange ein zweites Buch geladen ist, zeigt die Zugtabelle zusätzlich dessen Anteil; Züge, die nur in B stehen, erscheinen mit A = „fehlt“.

### Lücken (`--gaps PARTIEN.pgn`, Taste `l`)

- Abgelaufen werden die Züge des geöffneten Buchs.
- Eine **Lücke** ist ein Zug aus den Partien mit mindestens `--min-games` Partien (Standard 5), den das Buch in dieser Stellung nicht hat. Hat das Buch dort gar keinen Zug, heißt die Lücke „Buch endet“.
- Liste nach Zahl der Partien absteigend.

### Statistik (`--stats`, Taste `i`)

- Stellungen mit Zügen, Züge insgesamt, Züge je Stellung im Schnitt, größte Tiefe, Verteilung der Stellungen auf die Eröffnungsfamilien (Name bis zum Doppelpunkt).
- Bei EPD: Zahl der Stellungen und Verteilung auf die Familien.

### Ausgabe

- Beginnen Partien der ausgewerteten PGN nicht in der Grundstellung (FEN-Kopf), werden sie ab ihrer Startstellung mit ausgewertet; die Tiefe zählt ab dort. Lücken und Statistik nennen in einer zweiten Titelzeile ihre Zahl. Ein FEN-Kopf mit der Grundstellung zählt nicht dazu. In der Liste steht bei solchen Stellungen „ab“ und die Startstellung.
- `--print` schreibt das Ergebnis als Text und öffnet keine Oberfläche.
- In der Oberfläche ist es eine Liste; `Enter` springt zur Stellung.

### Zwei Engine-Versionen (`PARTIEN.pgn --versus [NAME]`, Taste `w`)

- Wertet Partien mit Ergebnis aus, in denen genau eine Seite NAME heißt (Standard `new`, wie in BenchLab). Gibt es keine, nennt die Meldung die Namen in der Datei.
- Gruppiert wird nach der Startstellung der Partie (Name, falls bekannt, sonst FEN); beginnt sie in der Grundstellung, nach der letzten benannten Stellung der ersten 30 Halbzüge.
- Aufgelistet werden Gruppen ab `--min-games` Partien (Standard 2), in denen NAME höchstens 25 % oder mindestens 75 % der Punkte holt, die schwächsten zuerst. Der Titel nennt das Gesamtergebnis.
- Wenige Partien je Stellung sind stark vom Zufall abhängig.

## 9. Prüfen und Säubern

### Prüfen (`--check`, Taste `p`)

| Format | Befunde |
|---|---|
| EPD | doppelt (gleiche Stellung, auch mit anderen Zählern), gespiegelt (Farben getauscht schon vorhanden), beendet (Matt, Patt, zu wenig Material), illegal (Stellung regelwidrig), einseitig (Materialunterschied ab 3 Bauern; Bauer 1, Springer und Läufer 3, Turm 5, Dame 9), unlesbare Zeile |
| Polyglot | nicht sortiert (Suche findet dann Züge nicht), doppelter Eintrag (gleiche Stellung, gleicher Zug), Gewicht 0 |
| PGN | Partie mit regelwidrigem Zug, doppelte Partie (gleiche Züge), ohne Ergebnis |

Jeder Befund nennt die Art und die Stelle (Zeile, Eintrag oder Partie, ab 1 gezählt).

Nach den Befunden listet das Prüfen die **Zugumstellungen**: Stellungen, die das Buch über verschiedene Zugfolgen erreicht (abgelaufen wie in Abschnitt 8, höchstens 30 Halbzüge und 100 000 Stellungen). Jede Zeile zeigt die Zugfolgen, mit `=` verbunden; `Enter` springt zur Stellung. Sie sind kein Fehler und werden im Titel getrennt gezählt. Eine bloße Zugwiederholung zählt nicht.

### Säubern (`--clean NEU`, Taste `c`)

- EPD: schreibt die Zeilen ohne doppelte, beendete, illegale und unlesbare. Gespiegelte und einseitige bleiben.
- Polyglot: sortiert, fasst doppelte Einträge zusammen (Gewichte addiert, höchstens 65535) und entfernt Gewicht 0.
- PGN wird nicht gesäubert.
- Eine vorhandene Datei wird nie überschrieben.

## 10. Export und Zusammenführen

- `--export NEU` schreibt den Baum ab der Stellung (`--from`, Zugfolge oder FEN, sonst Grundstellung; in der Oberfläche die angezeigte Stellung, Taste `e`). Die Endung von NEU bestimmt das Format.
- Grenzen: `--depth` Halbzüge; `--min-share P` lässt Züge unter P Prozent weg.
- `.bin`: Gewichte aus einem Polyglot-Buch bleiben; aus PGN ist das Gewicht 2 × Siege + Remis der ziehenden Seite (zu große Werte werden je Stellung gleichmäßig verkleinert), Züge mit 0 entfallen; aus EPD Gewicht 1.
- `.pgn`: eine Partie mit Varianten, meistgespielter Zug als Hauptvariante.
- `.epd`: jede erreichte Stellung einmal.
- `--merge B --export NEU.bin` addiert die Gewichte zweier Polyglot-Bücher (ab Stellung und Grenzen wie oben entfallen: es werden alle Einträge übernommen).

## 11. Engine-Bewertung

- Eine UCI-Engine: `--engine PFAD`, sonst die gespeicherte Einstellung `engine`, sonst `sice` im Suchpfad. Ohne Engine: Meldung.
- Jeder Buchzug einer Stellung wird mit gleicher Bedenkzeit (`--movetime`, Standard 0,5 s) bewertet, dazu der beste Zug der Engine. Bewertung in Bauerneinheiten aus Sicht der ziehenden Seite; Matt als `#3` oder `#-3`.
- Ein Zug ist **schwach** (`?`), wenn er mindestens 0,50 unter dem besten Ergebnis liegt.
- Oberfläche: Taste `g` bewertet die angezeigte Stellung; die Zugtabelle bekommt eine Spalte „Engine“. `--engine` allein ändert nichts an der Datei.
- `--eval` prüft das Buch von der Grundstellung an (höchstens `--positions` Stellungen, Standard 100) und listet die schwachen Züge.

## 12. Linien üben

- Taste `u` beginnt an der angezeigten Stellung. Man spielt die Seite am Zug und gibt Züge ein (deutsche oder englische Figurenbuchstaben, auch `g1f3`).
- Ein Buchzug ist richtig; danach antwortet das Buch mit einem seiner Züge, häufigere öfter.
- Ein anderer legaler Zug: „nicht im Buch“, noch einmal versuchen. Leere Eingabe zeigt die Buchzüge. Ein unlesbarer Zug zählt nicht.
- Ende, wenn das Buch keinen Zug mehr hat; angezeigt wird, wie viele Züge auf Anhieb richtig waren.

## 13. Gewichte aus Partien anpassen

`--tune PARTIEN.pgn --export NEU.bin` (nur für `.bin`):

- Für jeden Buchzug, der in den Partien in dieser Stellung vorkommt: Punkte = (Siege + Remis/2 der ziehenden Seite + 10) / (entschiedene Partien + 20).
- Neues Gewicht = altes Gewicht × 2 × Punkte, mindestens 1 bei altem Gewicht über 0, höchstens 65535 (dann je Stellung gleichmäßig verkleinert).
- Züge ohne Partien und alle anderen Einträge bleiben. Neue Züge kommen nicht dazu; fehlende Stellungen schließt das nicht.

## 14. Einzeldatei

`tools/build_app.sh` baut mit PyInstaller die Datei `build/bkx` für das Betriebssystem, auf dem es läuft. Sie braucht kein installiertes Python und enthält auch `--web`, `--gui` und `--window`. Nach jeder Versionsänderung wird sie neu gebaut; ein fehlgeschlagener Bau ersetzt die vorhandene Datei nicht.

## 15. CTG, ABK und OBK über jja

- Dateien mit `.ctg`, `.abk` oder `.obk` werden mit `jja edit EINGABE -o TEMP.bin` in eine temporäre Polyglot-Datei umgewandelt und wie diese angezeigt. Die Originaldatei bleibt unverändert.
- Bei `.ctg` bekommt jja zusätzlich `-0`: Züge mit Gewicht 0 bleiben erhalten und stehen mit 0 % in der Liste. Ohne `-0` ließe jja sie weg, und manche Stellung wäre leer.
- jja wird gesucht: Einstellung `jja`, sonst im Suchpfad. Fehlt es, oder scheitert die Umwandlung: Meldung in einem Satz, Rückgabewert 2.
- `--export NEU.bin` schreibt damit eine dauerhafte Polyglot-Datei.

## 16. Grafische Ansicht

- `--gui` startet einen kleinen Webserver auf 127.0.0.1 (`--port`, Standard 8000) und zeigt: Brett mit gezeichneten Figuren und Feldkoordinaten (links 8 bis 1, unten a bis h), Eröffnungsname, Zugfolge, Tabelle der Buchzüge (anklickbar), zurück, Start, Suche, Brettfarbe.
- **Baum:** Zwischen Brett und Zugtabelle steht der aufklappbare Baum der Buchzüge ab der Grundstellung, wie in der Terminal-Oberfläche (Zugnummer, Zug, Anteil; bei EPD ohne Anteil; bei `--compare` die Züge von A). `▸` klappt die Züge darunter auf, sie werden erst dann aus dem Buch gelesen, `▾` klappt zu; ein Klick auf den Zug zeigt die Stellung. Der Baum folgt dem Brett: Der Weg zur angezeigten Stellung ist aufgeklappt und der Zug markiert, soweit die Stellung über Buchzüge ab der Grundstellung erreicht wurde. Aufgeklapptes bleibt beim Sprachwechsel erhalten. „Start“ klappt den Baum bis auf die ersten Züge zu und rollt ihn nach oben. Baum und Zugtabelle teilen sich den Platz neben dem Brett etwa gleich. Nebeneinander (ab 900 Pixel Breite) stehen Brett, Baum und Züge in drei gleich hohen Rahmen mit Überschrift (Stellung, Baum, Züge), die am unteren Fensterrand enden; Baum und Zugtabelle rollen in ihrem Rahmen. Beim Üben bleibt nur der Rahmen mit dem Brett, mittig und mit der Überschrift „Üben“; Baum und Züge sind ausgeblendet. Unter schmalen Fenstern stehen die Bereiche untereinander.
- Die Brettfarbe wählt eine Schaltfläche, so hoch und gestaltet wie „Zurück“, mit kleinem Farbquadrat, Farbname und `▾`. Sie öffnet eine Liste der Farben und ist ganz per Tastatur bedienbar: `Enter` oder Leertaste öffnet, `↑` `↓` wählen, `Enter` übernimmt, `Esc` schließt ohne Änderung.
- Die Schaltfläche „Hilfe“ (auch Taste `?`, außer beim Tippen in ein Feld) zeigt in der gewählten Sprache, wie die Seite bedient wird, mit Maus und Tastatur. `Esc` oder „Schließen“ schließt sie.
- Die Sprache wählt eine Schaltfläche wie die der Brettfarbe, mit den Kurzbezeichnungen `EN` und `DE`. Die Seite wechselt sofort (Texte, Figurenbuchstaben, Eröffnungsnamen), ohne die Stellung zu verlieren, und die Wahl wird wie in den Einstellungen gespeichert (Abschnitt 6). Standard bleibt Englisch. Beim Üben ist die Schaltfläche ausgeblendet.
- Die Schaltfläche „Drehen“ (unter dem Brett) zeigt das Brett aus Sicht von Schwarz und wieder zurück: Figuren, Koordinaten, Markierung und Pfeile drehen mit. Sie bleibt auch beim Üben.
- Pfeile auf dem Brett zeigen die Buchzüge, breiter bei höherem Anteil; abschaltbar.
- Mit `--compare B`: Tabelle mit „A %“ und „B %“, Pfeile beider Bücher nebeneinander in zwei Farben, und die Schaltfläche „Unterschiede“ mit der Liste aus Abschnitt 8 (höchstens 2000 Zeilen, Klick springt zur Stellung). Ein zweites Buch lässt sich nur beim Start angeben, nicht im Browser.
- `--window` zeigt dieselbe Seite in einem eigenen Fenster (braucht pywebview).
- Antwortet auf dem Port schon ein anderes Programm, starten `--gui`, `--window` und `--web` nicht: Meldung in einem Satz, Rückgabewert 2. Das gilt auch, wenn es auf allen Adressen lauscht.
- **Unter dem Brett** stehen von oben nach unten:
  - Schaltflächen „Start“, „Zurück“, „Vor“, „Drehen“. „Vor“ geht die zurückgenommenen Züge wieder vor, sonst den ersten Buchzug. Beim Üben bleibt nur „Drehen“.
  - Ein Eingabefeld für Züge (englische oder deutsche Figurenbuchstaben oder UCI). `Enter` führt den Zug aus, auch wenn er nicht im Buch steht; ein unmöglicher Zug gibt eine Meldung. Beim Üben ist es das Feld zum Üben.
  - „Engine“: nach dem Bewerten der beste Buchzug mit Wert und bis zu drei weitere.
  - „Bekannte Varianten“: höchstens sechs benannte Eröffnungen (je Familie die kürzeste), die die Zugfolge auf dem Brett fortsetzen, reihum über die nächsten Züge in Buchreihenfolge; ein Klick zeigt die Zugfolge. Engine und Varianten sind beim Üben ausgeblendet.
- **Engine** (Abschnitt 11): Die Schaltfläche „Engine“ bewertet die angezeigte Stellung; die Tabelle bekommt die Spalte „Engine“, schwache Züge sind mit `?` markiert. Während die Engine rechnet, steht das auf der Seite. Jede Bewertung erscheint in der Spalte, sobald sie da ist; die `?`-Markierungen können sich dabei noch ändern. Die Bewertung gilt nur für diese Stellung; wird sie gewechselt, hört die Engine auf zu rechnen. Engine wie beim Start angegeben (`--engine`), Bedenkzeit 0,2 s je Zug, mit `--movetime` anders. Ohne Engine: Meldung auf der Seite.
- **Üben** (Abschnitt 12): Die Schaltfläche „Üben“ beginnt an der angezeigten Stellung. Zugtabelle, Pfeile, Suche und Vergleich sind solange ausgeblendet; es bleiben Brett, Name, Zugfolge, ein Eingabefeld und die Rückmeldung. Solange geübt wird, heißt dieselbe Schaltfläche oben in der Leiste „Üben beenden“; sie bleibt an ihrem Platz und führt zur Ausgangsstellung zurück. Die Aktionen Engine, Üben, Unterschiede und Hilfe stehen in der Leiste; die zum Blättern stehen unter dem Brett. Hat das Buch dort keinen Zug, gibt es eine Meldung.
- Erreicht die Seite BookXP nicht (beendet oder neu gestartet), steht dort in der gewählten Sprache, dass keine Verbindung besteht, nicht die Meldung des Browsers. Scheitert eine Anfrage in BookXP selbst, auch weil die Engine nicht rechtzeitig antwortet, kommt eine Meldung statt eines Abbruchs.
- Außer der gespeicherten Sprache ändert die Seite keine Datei. Anfragen mit fremdem `Host`-Kopf oder von einer fremden Seite (`Sec-Fetch-Site`) werden abgewiesen.

## 17. SPRT: neues gegen altes Buch in BenchLab

`bkx ALT.bin --sprt NEU.bin --engine PFAD [--benchlab ORDNER] [--start]`

- Beide Bücher werden geprüft. Ist eines nicht sortiert oder hat doppelte Einträge, bricht BookXP ab.
- BookXP gibt den Befehl für `sprt/sprt.py` von BenchLab aus: dieselbe Engine auf beiden Seiten, `new` mit NEU.bin, `base` mit ALT.bin (UCI-Optionen `OwnBook` und `MainBookFile`, wie bei SiCE). Einzige Startstellung ist die Grundstellung; sie steht in `NEU-start.epd` neben NEU.bin.
- Mit `--start` wird der Befehl ausgeführt. BenchLab legt den Lauf im aktuellen Ordner an.
- BenchLab wird gesucht: `--benchlab`, sonst die Einstellung `benchlab`, sonst `~/benchlab`.

## 18. Sprache

- BookXP gibt es auf Englisch (Standard) und Deutsch. Das gilt für Hilfe und Meldungen der Kommandozeile, die Terminal-Oberfläche (auch Tastenzeile und Dialoge), `--web`, `--gui`, `--window`, Ergebnislisten, Figurenbuchstaben und Eröffnungsnamen.
- Wahl: `--lang en|de` für einen Lauf, sonst die Einstellung `language`, sonst Englisch. Die Systemsprache spielt keine Rolle.
- In der Oberfläche wechselt `s` die Sprache sofort und speichert sie.
- Eingaben (Suche, Üben, `--from`) nehmen immer beide Sprachen an.
- Deutsch sind auch die Meldungen zu falschen oder fehlenden Optionen („bkx: Fehler: …“, „Aufruf: …“) und die Befehlspalette (`Ctrl+P`): Befehle, Erklärungen, Suchfeld, „keine Treffer“ und die Meldungen dieser Befehle. Die Namen der Textual-Farbschemata bleiben.
- Die Befehlspalette zeigt unter „Tasten“ die Tastenübersicht von BookXP (wie `?`).
