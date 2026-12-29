# BookXP: Hilfe

`bkx DATEI` öffnet ein Buch (`.bin`), Partien (`.pgn`) oder Stellungen (`.epd`).
Im Kopf steht neben dem Namen die Version. Webseite: <https://silitho.github.io/BookXP/de/> · Wiki: <https://github.com/silitho/BookXP/wiki/Startseite>

| Taste | Wirkung |
|---|---|
| `↑` `↓` | Zug, Stellung oder Knoten wählen |
| `Enter`, `→` | Zug ausführen |
| `←` | einen Zug zurück |
| `Pos1` | Grundstellung, der Baum klappt zu |
| `Tab` | zwischen den Bereichen wechseln |
| `f` | Brett drehen (Sicht von Schwarz) |
| `/` | Suchen |
| `v` | mit zweitem Buch vergleichen |
| `l` | Lücken gegenüber PGN |
| `i` | Statistik |
| `w` | Versionen: wo schneidet `new` auffällig ab (PGN) |
| `p` | prüfen |
| `c` | gesäuberte Kopie schreiben |
| `e` | Baum ab der angezeigten Stellung exportieren |
| `g` | Engine bewertet die Züge der Stellung |
| `u` | ab hier üben |
| `?` | Hilfe mit allen Tasten |
| `s` | Einstellungen (Brettfarbe, Sprache) |
| `Esc` | Dialog schließen |
| `q` | Ende |

Auf einem Mac ohne `Pos1`-Taste: `Fn` + `←`.

**Bildfiguren:** In iTerm2, Ghostty und kitty sind die Figuren Bilder (Python ab 3.12, in `build/bkx` immer). Apples Terminal kann keine Bilder zeigen und zeichnet sie aus Zeichen.

**Brettgröße:** Das Brett wächst mit dem Fenster. Für große gezeichnete Figuren mit Kontur und Schatten das Fenster vergrößern (oder die Schrift verkleinern, `Cmd` + `-`); ab etwa 160 × 50 Zeichen sind sie am größten.

**Suchen:** FEN, ECO-Code (`C65`), Zugfolge (`1.e4 e5 2.Sf3` oder `e4 e5 Nf3`) oder Teile des deutschen oder englischen Namens (`spanische berliner`, `ruy berlin`). In der Ergebnisliste springt `Enter` zur Stellung. „in Datei“ heißt: Zur Stellung gibt es Züge (bei EPD: die Stellung steht in der Datei).

**Sprache:** Standard ist Englisch. Deutsch: in den Einstellungen (`s`, wird gespeichert) oder mit `--lang de` für einen Lauf. Figurenbuchstaben und Eröffnungsnamen folgen der Sprache; `--names de|en` ändert nur die Namen. Eigennamen und Bezeichnungen ohne gebräuchliche deutsche Form bleiben, wie sie sind.

**EPD:** Die Liste steht über dem Baum. Der Baum wächst nur, wenn die Zwischenstellungen in der Datei stehen.

**Einstellungen** liegen in `~/.config/bkx/config.json`.

**Vergleich:** Ein Unterschied ist ein Zug, den nur ein Buch hat, oder ein Anteil, der um mindestens 10 Punkte abweicht. Danach zeigt die Zugtabelle die Spalte „B %“.

**Lücken:** Züge aus den Partien (mindestens 5, `--min-games`), die das Buch nicht hat. „Buch endet“: Dort hat es gar keinen Zug.

**Eigene Startstellung:** Beginnen Partien nicht in der Grundstellung (etwa aus SPRT-Läufen), werten Lücken und Statistik sie ab ihrer Startstellung aus. Ein Hinweis nennt ihre Zahl.

**Versionen (`--versus`, `w`):** `bkx games.pgn --versus` zeigt die Stellungen, aus denen `new` höchstens 25 % oder mindestens 75 % der Punkte holte; `Enter` springt hin. Andere Namen: `--versus NAME`. Bei zwei Partien je Stellung ist viel Zufall dabei; mehrere Läufe in einer Datei machen es aussagekräftiger.

**Buch gegen Buch (BenchLab):** `bkx alt.bin --sprt neu.bin --engine pfad/zu/sice` prüft beide Bücher und zeigt den SPRT-Befehl; `--start` führt ihn aus. Liegt BenchLab nicht in `~/benchlab`: `--benchlab ORDNER`. Er braucht `fastchess` (siehe BenchLab).

**Prüfen und Säubern:** `.bin`: Sortierung, doppelte Einträge, Gewicht 0. EPD: doppelt, gespiegelt, beendet, illegal, einseitig. PGN wird nur geprüft. Unter den Befunden stehen die **Zugumstellungen** (Stellungen, die über verschiedene Zugfolgen erreicht werden); sie sind kein Fehler.

**Engine:** `--engine PFAD`, sonst `sice` im Suchpfad. `?` markiert Züge, die mindestens 0,50 schlechter als der beste bewerten. Bei kurzer Bedenkzeit schwanken die Werte; mit `--movetime 1` oder mehr sind sie ruhiger.

**Üben:** Du gibst Züge ein (`Sf3`, `Nf3` oder `g1f3`), das Buch antwortet. Leere Eingabe zeigt die Buchzüge.

**Anpassen (`--tune`):** ändert nur Gewichte nach den Ergebnissen der Partien. Fehlende Stellungen kommen nicht dazu. Ob das Buch dadurch stärker spielt, muss ein SPRT-Match zeigen.

**Grafisch:** `bkx buch.bin --gui` zeigt das Buch im Browser mit Feldkoordinaten am Brett, anklickbaren Zügen und Suche (Ende mit Strg+C). Unter dem Brett geht es an den Anfang, zurück oder vor, dort wird das Brett gedreht, ein Zug eingegeben (`Sf3`, Enter), der beste Buchzug der Engine und die bekannten Varianten gezeigt. Neben dem Brett steht der Baum: `▸` klappt die Buchzüge unter einem Zug auf, ein Klick auf einen Zug zeigt die Stellung. „Start“ klappt auch den Baum zu. „Keine Verbindung zu BookXP“ heißt, dass es beendet wurde: neu starten und die Seite neu laden. Ist der Port 8000 schon belegt, mit `--port` einen anderen wählen. Der Knopf `EN`/`DE` wechselt und speichert die Sprache. „Hilfe“ (Taste `?`) erklärt die Seite. Der Farbknopf wechselt die Brettfarbe (Tastatur: `Enter`, `↑` `↓`, `Esc`). „Drehen“ zeigt die Stellung aus Sicht von Schwarz. „Engine“ bewertet die Züge der angezeigten Stellung nacheinander (`--engine`; 0,2 s je Zug, anders mit `--movetime`); „Üben“ blendet die Buchzüge aus und lässt die Linie spielen, „Üben beenden“ führt zurück. Prüfen gibt es nur in der Terminal-Oberfläche.

**Grafisch vergleichen:** `bkx a.bin --gui --compare b.bin` zeigt beide Anteile, Pfeile in zwei Farben (orange A, grün B) und unter „Unterschiede“ die Liste; ein Klick springt zur Stellung. Bei großen Büchern dauert die Liste einige Sekunden.

**Ohne Python:** `build/bkx DATEI` ist die eigenständige Datei mit allen Funktionen (gebaut mit `tools/build_app.sh`). Der erste Start dauert einige Sekunden.

**CTG, ABK, OBK:** brauchen jja ([Builds für macOS](https://github.com/silitho/jja/releases)). Liegt es nicht im Suchpfad, in `~/.config/bkx/config.json` `"jja": "/pfad/zu/jja"` eintragen. Zu `.ctg` gehören die Dateien `.cto` und `.ctb` daneben. Anteile und Gewichte sind die, die jja beim Umwandeln errechnet. Bei CTG entsprechen sie nicht der Partienzahl und enthalten auch Züge, die das Buch mit `?!` bewertet oder mit Gewicht 0 führt (Anteil 0 %). Zum Lesen von CTG braucht es einen Stand von [jja](https://github.com/silitho/jja), der neuer ist als 0.10.0.
