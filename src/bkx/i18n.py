"""The two languages of BookXP (SPEC 18). English is the default and the key:
tr() looks the English text up and returns it unchanged in English."""
from __future__ import annotations

LANGUAGES = {"en": "English", "de": "Deutsch"}
DEFAULT = "en"

_current = DEFAULT


def set_language(language: str) -> None:
    global _current
    _current = language if language in LANGUAGES else DEFAULT


def language() -> str:
    return _current


def tr(text: str, **values) -> str:
    if _current == "de":
        text = GERMAN.get(text, text)
    return text.format(**values) if values else text


GERMAN = {
    '{n} entries':
        '{n} Einträge',
    '{n} games':
        '{n} Partien',
    '{n} positions':
        '{n} Stellungen',
    '{n} lines skipped':
        '{n} Zeilen übersprungen',
    'Invalid FEN: {text}':
        'Ungültige FEN: {text}',
    'Not a valid line of moves: {text}':
        'Keine gültige Zugfolge: {text}',
    '{name} is not a Polyglot file (size is not a multiple of 16).':
        '{name} ist keine Polyglot-Datei (Größe kein Vielfaches von 16).',
    '{suffix} books need jja (github.com/silitho/jja/releases).':
        'Für {suffix}-Bücher braucht es jja (github.com/silitho/jja/releases).',
    'Cannot run jja: {error}':
        'jja lässt sich nicht ausführen: {error}',
    'jja cannot read {name}.':
        'jja kann {name} nicht lesen.',
    'File not found: {path}':
        'Datei nicht gefunden: {path}',
    'Cannot read {name}: {error}':
        '{name} lässt sich nicht lesen: {error}',
    'Unknown file type of {name}: expected .bin, .pgn, .epd, .ctg, .abk or .obk.':
        'Unbekannte Endung bei {name}: erwartet .bin, .pgn, .epd, .ctg, .abk oder .obk.',
    'CTG via jja':
        'CTG über jja',
    'ABK via jja':
        'ABK über jja',
    'OBK via jja':
        'OBK über jja',
    'Start':
        'Start',
    '{line} from {position}':
        '{line} ab {position}',
    'Comparing two versions needs a PGN file.':
        'Für den Vergleich zweier Versionen braucht es eine PGN-Datei.',
    'no opening name':
        'ohne Eröffnungsnamen',
    'Total':
        'Gesamt',
    'none':
        'keine',
    'No decided games of {player}. Names in the file: {names}':
        'Keine gewerteten Partien von {player}. Namen in der Datei: {names}',
    'missing':
        'fehlt',
    ' (stopped at the position limit)':
        ' (bei der Stellungsgrenze abgebrochen)',
    'Note: {count} of {games} games do not begin in the initial position; they are walked from their own start position.':
        'Hinweis: {count} von {games} Partien beginnen nicht in der Grundstellung; sie sind ab ihrer Startstellung ausgewertet.',
    '{n} differences; positions only in {a}: {only_a}, only in {b}: {only_b}':
        '{n} Unterschiede; Stellungen nur in {a}: {only_a}, nur in {b}: {only_b}',
    'After':
        'Nach',
    'Move':
        'Zug',
    'book ends':
        'Buch endet',
    'move missing':
        'Zug fehlt',
    '{n} gaps against {name}':
        '{n} Lücken gegenüber {name}',
    'Games':
        'Partien',
    'Kind':
        'Art',
    '{positions} positions with moves, {moves} moves, {average} per position, depth {depth} plies':
        '{positions} Stellungen mit Zügen, {moves} Züge, {average} je Stellung, Tiefe {depth} Halbzüge',
    'Opening':
        'Eröffnung',
    'Positions':
        'Stellungen',
    '{player}: {score} % from {games} games; striking: {n} openings (from {min} games on, at most {low} % or at least {high} %)':
        '{player}: {score} % aus {games} Partien; auffällig: {n} Eröffnungen (ab {min} Partien, höchstens {low} % oder mindestens {high} %)',
    'Opening or position':
        'Eröffnung oder Stellung',
    'Score':
        'Punkte',
    'unreadable':
        'unlesbar',
    'illegal':
        'illegal',
    'duplicate':
        'doppelt',
    'mirrored':
        'gespiegelt',
    'finished':
        'beendet',
    'lopsided':
        'einseitig',
    'not sorted':
        'nicht sortiert',
    'weight 0':
        'Gewicht 0',
    'illegal move':
        'regelwidrig',
    'no result':
        'ohne Ergebnis',
    'Line':
        'Zeile',
    'Game':
        'Partie',
    'Entry':
        'Eintrag',
    '{n} findings':
        '{n} Befunde',
    '{n} positions with transpositions':
        '{n} Stellungen mit Zugumstellungen',
    'transposition':
        'Zugumstellung',
    'Finding':
        'Befund',
    'Position':
        'Stellung',
    'The file already exists: {path}':
        'Die Datei gibt es schon: {path}',
    'No such folder: {path}':
        'Den Ordner gibt es nicht: {path}',
    '{n} positions written':
        '{n} Stellungen geschrieben',
    '{n} entries written':
        '{n} Einträge geschrieben',
    'PGN files are not cleaned.':
        'PGN-Dateien werden nicht gesäubert.',
    'Merging needs two .bin books and a .bin file to write.':
        'Zusammenführen geht nur mit zwei .bin-Büchern in eine .bin-Datei.',
    'Export writes .bin, .pgn or .epd.':
        'Export geht nach .bin, .pgn oder .epd.',
    'Tuning goes from a .bin book to a .bin file.':
        'Anpassen geht nur von einem .bin-Buch in eine .bin-Datei.',
    'Tuning needs a PGN file.':
        'Zum Anpassen braucht es eine PGN-Datei.',
    '{changed} weights adjusted, {n} entries written':
        '{changed} Gewichte angepasst, {n} Einträge geschrieben',
    'No engine found. Give one with --engine PATH.':
        'Keine Engine gefunden. Mit --engine PFAD angeben.',
    'The engine does not start: {error}':
        'Engine startet nicht: {error}',
    'Engine error: {error}':
        'Engine-Fehler: {error}',
    '{n} weak moves in {positions} positions':
        '{n} schwache Züge in {positions} Stellungen',
    'Rating':
        'Bewertung',
    'BenchLab not found ({script}). Give it with --benchlab FOLDER.':
        'BenchLab nicht gefunden ({script}). Mit --benchlab ORDNER angeben.',
    'Book {new} against {old}':
        'Buch {new} gegen {old}',
    'An SPRT needs two .bin books.':
        'Ein SPRT geht nur mit zwei .bin-Büchern.',
    '{name} is faulty, clean it first (--clean).':
        '{name} ist fehlerhaft, erst säubern (--clean).',
    '{name}: {entries} entries, {findings} findings':
        '{name}: {entries} Einträge, {findings} Befunde',
    'No engine. Give one with --engine PATH.':
        'Keine Engine. Mit --engine PFAD angeben.',
    'BenchLab needs python3 on the search path.':
        'Für BenchLab braucht es python3 im Suchpfad.',
    'Start it with --start, from the folder in which BenchLab should keep the runs.':
        'Gestartet wird mit --start, aus dem Ordner, in dem BenchLab die Läufe ablegen soll.',
    'White to move':
        'Weiß am Zug',
    'Black to move':
        'Schwarz am Zug',
    'Differences':
        'Unterschiede',
    'Arrows':
        'Pfeile',
    'Start position':
        'Grundstellung',
    'Back':
        'Zurück',
    'Board colour':
        'Brettfarbe',
    'Board with the shown position':
        'Schachbrett der angezeigten Stellung',
    'Search: FEN, ECO, moves or name, then Enter':
        'Suchen: FEN, ECO, Züge oder Name (deutsch oder englisch), dann Enter',
    'Search':
        'Suchen',
    'Weight':
        'Gewicht',
    'No moves.':
        'Keine Züge.',
    'Comparing …':
        'Vergleiche …',
    '{n} differences; positions only in A: {a}, only in B: {b}':
        '{n} Unterschiede; Stellungen nur in A: {a}, nur in B: {b}',
    'Name':
        'Name',
    'Moves':
        'Züge',
    'in file':
        'in Datei',
    'yes':
        'ja',
    'no':
        'nein',
    'No hits.':
        'Keine Treffer.',
    'W / D / B':
        'W / R / S',
    'Blue':
        'Blau',
    'Wood':
        'Holz',
    'Green':
        'Grün',
    'Gray':
        'Grau',
    'Port {port} is already in use. Choose another one with --port.':
        'Port {port} ist schon belegt. Mit --port einen anderen wählen.',
    '--window needs pywebview: pip install "bkx[window]"':
        'Für --window fehlt pywebview: pip install "bkx[window]"',
    'Port {port} is not free: {error}':
        'Port {port} ist nicht frei: {error}',
    'BookXP is running at {url} (stop with Ctrl+C)':
        'BookXP läuft unter {url} (Ende mit Strg+C)',
    'Browse chess opening books in the terminal.':
        'Eröffnungsbücher im Terminal ansehen.',
    'positional arguments':
        'Argumente',
    'options':
        'Optionen',
    'show this help and exit':
        'diese Hilfe zeigen und beenden',
    'file':
        'DATEI',
    'book or positions: .bin, .pgn, .epd (with jja: .ctg, .abk, .obk)':
        'Buch oder Stellungen: .bin, .pgn, .epd (mit jja: .ctg, .abk, .obk)',
    'language for this run (default: saved setting, else English)':
        'Sprache für diesen Lauf (Standard: gespeicherte Einstellung, sonst Englisch)',
    'language of the opening names only, for this run':
        'nur die Sprache der Eröffnungsnamen, für diesen Lauf',
    'board colour for this run':
        'Brettfarbe für diesen Lauf',
    'depth when reading PGN (default 40)':
        'Tiefe beim Lesen von PGN (Standard 40)',
    'BOOK':
        'BUCH',
    'compare with a second book':
        'mit einem zweiten Buch vergleichen',
    'find gaps against games':
        'Lücken gegenüber Partien suchen',
    'statistics':
        'Statistik',
    'depth of the evaluation in plies':
        'Tiefe der Auswertung in Halbzügen',
    'smallest number of games for a gap (5) or --versus (2)':
        'Mindestzahl Partien für eine Lücke (5) oder --versus (2)',
    'openings where this engine (default: new) scores strikingly':
        'Eröffnungen, bei denen diese Engine (Standard: new) auffällig abschneidet',
    'NEW.bin':
        'NEU.bin',
    'SPRT in BenchLab: NEW.bin against the opened book':
        'SPRT in BenchLab: NEU.bin gegen das geöffnete Buch',
    'FOLDER':
        'ORDNER',
    'folder of BenchLab (else setting, ~/benchlab)':
        'Ordner von BenchLab (sonst Einstellung, ~/benchlab)',
    'also start the SPRT':
        'den SPRT auch starten',
    'check for faults':
        'auf Fehler prüfen',
    'NEW':
        'NEU',
    'write a cleaned copy':
        'gesäuberte Kopie schreiben',
    'write the tree as .bin, .pgn or .epd':
        'Baum als .bin, .pgn oder .epd schreiben',
    'MOVES|FEN':
        'ZÜGE|FEN',
    'export from this position':
        'Export ab dieser Stellung',
    'do not export moves below this share (%%)':
        'Züge unter diesem Anteil (%%) nicht exportieren',
    'second .bin book to add for --export':
        'zweites .bin-Buch für --export dazurechnen',
    'PATH':
        'PFAD',
    'UCI engine for rating':
        'UCI-Engine zum Bewerten',
    'seconds per move for the engine (default 0.5, graphical view 0.2)':
        'Bedenkzeit je Zug in Sekunden (Standard 0,5, grafische Ansicht 0,2)',
    'find weak book moves':
        'schwache Buchzüge suchen',
    'positions for --eval':
        'Stellungen für --eval',
    'adjust weights from games, with --export':
        'Gewichte nach Partien anpassen, mit --export',
    'print as text':
        'als Text ausgeben',
    'show in the browser (textual-serve)':
        'im Browser zeigen (textual-serve)',
    'graphical view in the browser':
        'grafische Ansicht im Browser',
    'graphical view in its own window':
        'grafische Ansicht im eigenen Fenster',
    'port for --web and --gui':
        'Port für --web und --gui',
    'show the version and exit':
        'Version zeigen und beenden',
    '--print needs --compare, --gaps, --stats, --versus, --check or --eval':
        '--print braucht --compare, --gaps, --stats, --versus, --check oder --eval',
    '--start and --benchlab need --sprt':
        '--start und --benchlab brauchen --sprt',
    '--merge and --tune need --export':
        '--merge und --tune brauchen --export',
    '{n} games read …':
        '{n} Partien gelesen …',
    '--web needs textual-serve: pip install "bkx[web]"':
        'für --web fehlt textual-serve: pip install "bkx[web]"',
    'Close':
        'Schließen',
    'FEN, moves, ECO code or name (English or German), then Enter':
        'FEN, Zugfolge, ECO-Code oder Name (deutsch oder englisch), dann Enter',
    '{n} hits':
        '{n} Treffer',
    'Settings':
        'Einstellungen',
    'Board colour: {name}':
        'Brettfarbe: {name}',
    'Language: {name}':
        'Sprache: {name}',
    'Path of the file, then Enter':
        'Pfad zur Datei, dann Enter',
    'Your move, then Enter (empty: show the book moves)':
        'Dein Zug, dann Enter (leer: Buchzüge zeigen)',
    'Your move.':
        'Du bist am Zug.',
    'End of the book: {right} of {asked} at the first try.':
        'Ende des Buchs: {right} von {asked} auf Anhieb.',
    'In the book: {moves}':
        'Im Buch: {moves}',
    'Reply: {move}.':
        'Antwort: {move}.',
    'Right.':
        'Richtig.',
    'Not in the book, try again.':
        'Nicht im Buch, noch einmal.',
    'There is no such move here.':
        'Diesen Zug gibt es hier nicht.',
    'Play':
        'Ausführen',
    'Compare':
        'Vergleich',
    'Gaps':
        'Lücken',
    'Statistics':
        'Statistik',
    'Versions':
        'Versionen',
    'Check':
        'Prüfen',
    'Clean':
        'Säubern',
    'Export':
        'Export',
    'Engine':
        'Engine',
    'Practise':
        'Üben',
    'End practice':
        'Üben beenden',
    'All keys':
        'Alle Tasten',
    'Quit':
        'Ende',
    'Positions and tree':
        'Stellungen und Baum',
    'Tree':
        'Baum',
    'No.':
        'Nr.',
    'Share':
        'Anteil',
    'Wh %':
        'W %',
    'Dr %':
        'R %',
    'Bl %':
        'S %',
    'no moves':
        'keine Züge',
    'Second book to compare with':
        'Zweites Buch zum Vergleichen',
    'Finding gaps needs a PGN file.':
        'Für die Lückensuche braucht es eine PGN-Datei.',
    'Games (PGN) for finding gaps':
        'Partien (PGN) für die Lückensuche',
    'Write a cleaned copy to':
        'Gesäuberte Kopie schreiben nach',
    'Write the tree from the shown position to (.bin, .pgn, .epd)':
        'Baum ab der angezeigten Stellung nach (.bin, .pgn, .epd)',
    'The book has no move here.':
        'Hier hat das Buch keinen Zug.',
    'The engine is thinking …':
        'Die Engine rechnet …',
    'Not saved: {error}':
        'Nicht gespeichert: {error}',
    '↑ ↓      choose a move, position or node\nEnter →  play the move\n←        one move back\nHome     start position (Mac: Fn + ←)\nTab      switch between the panels\nf        flip the board\n/        search\nv        compare with a second book\nl        gaps against a PGN\ni        statistics\nw        versions: where new scores strikingly (PGN)\np        check\nc        write a cleaned copy\ne        export the tree from here\ng        the engine rates the moves\nu        practise a line\n?        this help\nCtrl+P   command palette\ns        settings\nEsc      close a dialog\nq        quit':
        '↑ ↓      Zug, Stellung oder Knoten wählen\nEnter →  Zug ausführen\n←        einen Zug zurück\nPos1     Grundstellung (Mac: Fn + ←)\nTab      zwischen den Bereichen wechseln\nf        Brett drehen\n/        Suchen\nv        mit zweitem Buch vergleichen\nl        Lücken gegenüber PGN\ni        Statistik\nw        Versionen: wo schneidet new auffällig ab (PGN)\np        prüfen\nc        gesäuberte Kopie schreiben\ne        Baum ab hier exportieren\ng        Engine bewertet die Züge\nu        Linie üben\n?        diese Hilfe\nCtrl+P   Befehlspalette\ns        Einstellungen\nEsc      Dialog schließen\nq        Ende',
    'Flip board':
        'Brett drehen',
    'Flip':
        'Drehen',
    'palette':
        'Befehle',
    'Theme':
        'Farbschema',
    'Change the current theme':
        'Farbschema wechseln',
    'Quit the application':
        'Das Programm beenden',
    'Keys':
        'Tasten',
    'Show all keys':
        'Alle Tasten zeigen',
    'Minimize':
        'Verkleinern',
    'Restore the panel to its normal size':
        'Den Bereich wieder in normaler Größe zeigen',
    'Maximize':
        'Vergrößern',
    'Maximize the focused panel':
        'Den ausgewählten Bereich vergrößern',
    'Screenshot':
        'Bildschirmfoto',
    'Save the screen as an SVG file':
        'Den Bildschirm als SVG-Datei speichern',
    'Search for commands…':
        'Befehl suchen …',
    'Search for themes…':
        'Farbschema suchen …',
    'Press q to quit.':
        'Zum Beenden q drücken.',
    'Screenshot saved: {path}':
        'Bildschirmfoto gespeichert: {path}',
    'The screenshot could not be saved.':
        'Das Bildschirmfoto ließ sich nicht speichern.',
    'usage: ':
        'Aufruf: ',
    '%(prog)s: error: %(message)s\n':
        '%(prog)s: Fehler: %(message)s\n',
    'argument %(argument_name)s: %(message)s':
        'Argument %(argument_name)s: %(message)s',
    'unrecognized arguments: %s':
        'unbekannte Argumente: %s',
    'the following arguments are required: %s':
        'Diese Argumente fehlen: %s',
    'expected one argument':
        'ein Argument erwartet',
    'expected at most one argument':
        'höchstens ein Argument erwartet',
    'expected at least one argument':
        'mindestens ein Argument erwartet',
    'invalid %(type)s value: %(value)r':
        'ungültiger %(type)s-Wert: %(value)r',
    'invalid choice: %(value)r (choose from %(choices)s)':
        'ungültige Auswahl: %(value)r (möglich: %(choices)s)',
    'invalid choice: %(value)r, maybe you meant %(closest)r? (choose from %(choices)s)':
        'ungültige Auswahl: %(value)r, meintest du %(closest)r? (möglich: %(choices)s)',
    'ambiguous option: %(option)s could match %(matches)s':
        '%(option)s ist mehrdeutig, es passt zu %(matches)s',
    'ignored explicit argument %r':
        '%r ist hier nicht erlaubt',
    'No matches found':
        'Keine Treffer.',
    'Help':
        'Hilfe',
    'Click a move in the table to play it. Arrows on the board show the book moves; the wider, the more often.':
        'Ein Klick auf einen Zug in der Tabelle führt ihn aus. Pfeile auf dem Brett zeigen die Buchzüge; je breiter, desto häufiger.',
    'Below the board: go to the beginning, back or forward, flip the board.':
        'Unter dem Brett: an den Anfang, zurück oder vor, Brett drehen.',
    'Type a move below the board and press Enter to play it.':
        'Unter dem Brett einen Zug eingeben und Enter drücken, um ihn auszuführen.',
    'Known variations: named openings from this position. A click shows the line.':
        'Bekannte Varianten: benannte Eröffnungen ab dieser Stellung. Ein Klick zeigt die Zugfolge.',
    'Forward':
        'Vor',
    'Known variations':
        'Bekannte Varianten',
    'Best book move: {move}':
        'Bester Buchzug: {move}',
    'Press Engine to rate the position.':
        '„Engine“ bewertet die Stellung.',
    'Your move, then Enter (e.g. Nf3)':
        'Zug eingeben, z. B. Sf3, dann Enter',
    'Search: FEN, ECO code, line of moves or opening name. Click a hit to jump there.':
        'Suchen: FEN, ECO-Code, Zugfolge oder Eröffnungsname. Ein Klick auf einen Treffer springt dorthin.',
    'Engine: rates the moves of the shown position, the best one also below the board; ? marks a weak move.':
        'Engine: bewertet die Züge der gezeigten Stellung, den besten auch unter dem Brett; ? markiert einen schwachen Zug.',
    'Practise: play the line yourself, the book answers. An empty input shows the book moves.':
        'Üben: die Linie selbst spielen, das Buch antwortet. Eine leere Eingabe zeigt die Buchzüge.',
    'Tree: ▸ opens the book moves below a move; a click on a move jumps there.':
        'Baum: ▸ klappt die Buchzüge unter einem Zug auf; ein Klick auf einen Zug springt dorthin.',
    'Arrows, language (EN, DE) and board colour: switch the arrows off, choose language and colour.':
        'Pfeile, Sprache (EN, DE) und Brettfarbe: Pfeile abschalten, Sprache und Farbe wählen.',
    'Differences: with two books (--compare), the moves in which they differ.':
        'Unterschiede: bei zwei Büchern (--compare) die Züge, in denen sie sich unterscheiden.',
    'Without a mouse: Tab and Shift+Tab move, Enter chooses, Space switches the arrows, Esc closes, ? opens this help.':
        'Ohne Maus: Tab und Umschalt+Tab wechseln, Enter wählt, Leertaste schaltet die Pfeile, Esc schließt, ? öffnet diese Hilfe.',
    'No connection to BookXP. Is it still running? Then reload the page.':
        'Keine Verbindung zu BookXP. Läuft es noch? Dann die Seite neu laden.',
    'Something went wrong: {error}':
        'Etwas ist schiefgegangen: {error}',
}
