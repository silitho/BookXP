"""Textual user interface."""
from __future__ import annotations

from pathlib import Path

import chess
from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Vertical
from textual.screen import ModalScreen
from textual.widgets import DataTable, Footer, Header, Input, OptionList, Static, Tree
from textual.widgets.option_list import Option

from . import analysis, core, engine, tools

THEME_NAMES = {"blau": "Blau", "holz": "Holz", "gruen": "Grün", "grau": "Grau"}
# no variation selectors: terminals disagree about their width
GLYPHS = {chess.PAWN: "♟", chess.KNIGHT: "♞", chess.BISHOP: "♝",
          chess.ROOK: "♜", chess.QUEEN: "♛", chess.KING: "♚"}


def board_text(board: chess.Board, theme: str, tall: bool) -> Text:
    light, dark, last = core.THEMES[theme]
    marked = {board.peek().from_square, board.peek().to_square} if board.move_stack else set()
    width, height = (5, 2) if tall else (3, 1)
    text = Text(no_wrap=True)
    for rank in range(7, -1, -1):
        for row in range(height):
            text.append(f"{rank + 1} " if row == height - 1 else "  ", "dim")
            for file in range(8):
                square = chess.square(file, rank)
                back = last if square in marked else (light if (file + rank) % 2 else dark)
                piece = board.piece_at(square)
                style, glyph = f"on {back}", " "
                if piece and row == height - 1:
                    glyph = GLYPHS[piece.piece_type]
                    style = f"bold {'#ffffff' if piece.color else '#0b0b0b'} on {back}"
                side = " " * (width // 2)
                text.append(side + glyph + side, style)
            text.append("\n")
    text.append("  " + "".join(f.center(width) for f in "abcdefgh"), "dim")
    return text


def bar(percent: float, width: int = 16) -> Text:
    filled = round(percent * width / 100)
    return Text("█" * filled, "#ffa62b") + Text("░" * (width - filled), "#555555")


def result_bar(move: core.BookMove, width: int = 10) -> Text:
    decided = move.white + move.draws + move.black
    if not decided:
        return Text("")
    white = round(move.white * width / decided)
    black = round(move.black * width / decided)
    return (Text("█" * white, "#eeeeee") + Text("█" * (width - white - black), "#808080")
            + Text("█" * black, "#3a3a3a"))


class SearchScreen(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "Schließen")]

    def __init__(self, source, openings):
        super().__init__()
        self.source, self.openings = source, openings
        self.hits: list[core.Hit] = []

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Input(placeholder="FEN, Zugfolge, ECO-Code oder Name (deutsch oder englisch), dann Enter", id="query")
            yield Static("", id="count")
            yield DataTable(id="hits", cursor_type="row")

    def on_mount(self) -> None:
        self.query_one("#hits", DataTable).add_columns("ECO", "in Datei", "Name", "Züge")

    @on(Input.Submitted)
    def run_search(self, event: Input.Submitted) -> None:
        self.hits = core.search(event.value, self.source, self.openings)
        table = self.query_one("#hits", DataTable)
        table.clear()
        for h in self.hits:
            table.add_row(h.eco, "ja" if h.in_book else "nein", h.name, core.line_text(h.moves))
        self.query_one("#count", Static).update(f"{len(self.hits)} Treffer")
        if self.hits:
            table.focus()

    @on(DataTable.RowSelected)
    def chosen(self, event: DataTable.RowSelected) -> None:
        self.dismiss(self.hits[event.cursor_row])


class SettingsScreen(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "Schließen")]

    def __init__(self, current: str, names: str):
        super().__init__()
        self.current, self.names = current, names

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog small"):
            yield Static("Einstellungen")
            yield OptionList(
                *(Option(f"Brettfarbe: {name}", id=theme) for theme, name in THEME_NAMES.items()),
                *(Option(f"Eröffnungsnamen: {name}" + (" ✓" if code == self.names else ""), id=f"names:{code}")
                  for code, name in core.NAME_LANGUAGES.items()))

    def on_mount(self) -> None:
        options = self.query_one(OptionList)
        options.highlighted = list(THEME_NAMES).index(self.current)
        options.focus()

    @on(OptionList.OptionSelected)
    def chosen(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)


class AskFile(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "Schließen")]

    def __init__(self, question: str):
        super().__init__()
        self.question = question

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog ask"):
            yield Static(self.question)
            yield Input(placeholder="Pfad zur Datei, dann Enter")

    @on(Input.Submitted)
    def chosen(self, event: Input.Submitted) -> None:
        self.dismiss(event.value.strip() or None)


class ReportScreen(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "Schließen")]

    def __init__(self, report: analysis.Report):
        super().__init__()
        self.report = report

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Static(Text(self.report.title), id="title")
            yield DataTable(id="report", cursor_type="row")

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.add_columns(*self.report.columns)
        # the terminal stays responsive: very long lists are cut
        for row in self.report.rows[:2000]:
            table.add_row(*row)
        table.focus()

    @on(DataTable.RowSelected)
    def chosen(self, event: DataTable.RowSelected) -> None:
        board = self.report.boards[event.cursor_row]
        if board is not None:
            self.dismiss(board)


class DrillScreen(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "Schließen")]

    def __init__(self, drill: engine.Drill, theme: str):
        super().__init__()
        self.drill, self.board_theme = drill, theme

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Static(id="drillboard")
            yield Static(id="feedback")
            yield Input(placeholder="Dein Zug, dann Enter (leer: Buchzüge zeigen)")

    def on_mount(self) -> None:
        self.draw("Du bist am Zug.")

    def draw(self, message: str) -> None:
        tall = self.app.size.height >= 32
        self.query_one("#drillboard", Static).update(board_text(self.drill.board, self.board_theme, tall))
        if self.drill.done:
            message += f"  Ende des Buchs: {self.drill.first_try} von {self.drill.asked} auf Anhieb."
            self.query_one(Input).disabled = True
        self.query_one("#feedback", Static).update(Text(message))

    @on(Input.Submitted)
    def answer(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        event.input.value = ""
        if not text:
            self.draw("Im Buch: " + ", ".join(self.drill.expected()))
            return
        result = self.drill.try_move(text)
        if result == engine.RIGHT:
            reply = f" Antwort: {self.drill.reply}." if self.drill.reply else ""
            self.draw(f"Richtig.{reply}")
        elif result == engine.NOT_IN_BOOK:
            self.draw("Nicht im Buch, noch einmal.")
        else:
            self.draw("Diesen Zug gibt es hier nicht.")


KEYS = """\
↑ ↓      Zug, Stellung oder Knoten wählen
Enter →  Zug ausführen
←        einen Zug zurück
Pos1     Grundstellung (Mac: Fn + ←)
Tab      zwischen den Bereichen wechseln
/        Suchen
v        mit zweitem Buch vergleichen
l        Lücken gegenüber PGN
i        Statistik
w        Versionen: wo schneidet new auffällig ab (PGN)
p        prüfen
c        gesäuberte Kopie schreiben
e        Baum ab hier exportieren
g        Engine bewertet die Züge
u        Linie üben
s        Einstellungen
Esc      Dialog schließen
q        Ende"""


class KeysScreen(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "Schließen")]

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog keys"):
            yield Static(Text(KEYS))


class BkxApp(App):
    TITLE = "BookXP"
    CSS = """
    #main { layout: horizontal; }
    .panel { border: round $primary; border-title-color: $primary; padding: 0 1; }
    #left { width: 46; }
    #middle { width: 1fr; }
    #right { width: 1fr; }
    #positions { height: 1fr; }
    #tree { height: 1fr; }
    Screen.narrow #main { layout: vertical; overflow-y: auto; }
    Screen.narrow #left, Screen.narrow #middle, Screen.narrow #right { width: 1fr; }
    Screen.narrow #left { height: auto; }
    Screen.narrow #middle, Screen.narrow #right { height: 14; }
    ModalScreen { align: center middle; }
    .dialog { width: 90%; height: 80%; border: round $accent; background: $surface; padding: 0 1; }
    .small { width: 44; height: 11; }
    .ask { height: 7; }
    .keys { width: 56; height: 20; overflow-y: auto; }
    """
    BINDINGS = [
        Binding("right", "play", "Ausführen", priority=True, show=False),
        Binding("left", "back", "Zurück", priority=True),
        Binding("home", "start", "Anfang", priority=True, show=False),
        Binding("slash", "search", "Suchen", key_display="/"),
        Binding("v", "compare", "Vergleich"),
        Binding("l", "gaps", "Lücken"),
        Binding("i", "stats", "Statistik", show=False),
        Binding("w", "versus", "Versionen", show=False),
        Binding("p", "check", "Prüfen"),
        Binding("c", "clean", "Säubern", show=False),
        Binding("e", "export", "Export", show=False),
        Binding("g", "engine", "Engine"),
        Binding("u", "drill", "Üben"),
        Binding("s", "settings", "Einstellungen", show=False),
        Binding("question_mark", "keys", "Alle Tasten", key_display="?"),
        Binding("q", "quit", "Ende"),
    ]

    def __init__(self, source: core.Source, theme_name: str | None = None,
                 other: core.Source | None = None, report: analysis.Report | None = None,
                 engine_command: list[str] | None = None, movetime: float = 0.5):
        super().__init__()
        self.source = source
        self.other = other
        self.report = report
        self.engine_command, self.movetime = engine_command, movetime
        self.names = core.load_names()
        self.openings = core.Openings.load(self.names)
        self.board_theme = theme_name or core.load_theme()
        self.board = chess.Board()
        self.shown: list[core.BookMove] = []
        self.opening = ""
        self.ratings: dict = {}

    # --- layout ----------------------------------------------------------

    def compose(self) -> ComposeResult:
        yield Header()
        with Container(id="main"):
            with Vertical(id="left", classes="panel"):
                yield Static(id="board")
                yield Static(id="info")
            with Vertical(id="middle", classes="panel"):
                if self.is_epd:
                    yield DataTable(id="positions", cursor_type="row")
                yield Tree("Grundstellung", data=[], id="tree")
            with Vertical(id="right", classes="panel"):
                yield DataTable(id="moves", cursor_type="row", cursor_foreground_priority="renderable")
        yield Footer()

    @property
    def is_epd(self) -> bool:
        return isinstance(self.source, core.EpdSource)

    def on_mount(self) -> None:
        self.sub_title = f"{self.source.path.name} · {self.source.kind} · {self.source.summary()}"
        self.query_one("#left").border_title = "Stellung"
        self.query_one("#middle").border_title = "Stellungen und Baum" if self.is_epd else "Baum"
        self.query_one("#right").border_title = "Züge"
        table = self.query_one("#moves", DataTable)
        self.add_columns()
        if self.is_epd:
            positions = self.query_one("#positions", DataTable)
            positions.add_columns("Nr.", "FEN")
            for number, board in enumerate(self.source.positions, 1):
                positions.add_row(str(number), board.epd())
        tree = self.query_one("#tree", Tree)
        self.fill(tree.root)
        tree.root.expand()
        self.refresh_position()
        (self.query_one("#positions", DataTable) if self.is_epd else table).focus()
        if self.report:
            self.open_report(self.report)

    def add_columns(self) -> None:
        table = self.query_one("#moves", DataTable)
        table.clear(columns=True)
        if isinstance(self.source, core.PolyglotSource):
            columns = ["Zug", "%", "Gewicht", "Anteil"]
        elif isinstance(self.source, core.PgnSource):
            columns = ["Zug", "Partien", "W %", "R %", "S %", "W / R / S"]
        else:
            columns = ["Zug", "Name"]
        if self.other:
            columns.insert(1, "B %")
        if self.ratings:
            columns.insert(1, "Engine")
        table.add_columns(*columns)

    def open_report(self, report: analysis.Report) -> None:
        def jump(board) -> None:
            if board is not None:
                self.show(board.copy())
            self.query_one("#moves", DataTable).focus()

        self.push_screen(ReportScreen(report), jump)

    def on_resize(self) -> None:
        self.screen.set_class(self.size.width < 100, "narrow")
        if self.is_mounted and self.query("#board"):
            self.draw_board()

    # --- drawing ---------------------------------------------------------

    def draw_board(self) -> None:
        tall = self.size.height >= 28 and self.size.width >= 100
        self.query_one("#board", Static).update(board_text(self.board, self.board_theme, tall))

    def refresh_position(self, keep_ratings: bool = False) -> None:
        if self.ratings and not keep_ratings:
            self.ratings = {}
            self.add_columns()
        self.draw_board()
        found = self.openings.name(self.board)
        # positions reached by search have no move history
        name = f"{found[1]} ({found[0]})" if found else ""
        line = core.line_text(self.board.move_stack, self.board.root()) if self.board.move_stack else ""
        side = "Weiß" if self.board.turn else "Schwarz"
        self.query_one("#info", Static).update(
            Text("\n".join(filter(None, [name, line, f"{side} am Zug"]))))
        table = self.query_one("#moves", DataTable)
        table.clear()
        self.shown = self.source.moves(self.board)
        if not self.other:
            for move in self.shown:
                self.add_move(table, move.move, self.row(move))
        else:
            share = {m.move: m.percent for m in self.other.moves(self.board)}
            own = {m.move for m in self.shown}
            self.shown = self.shown + [core.BookMove(m, -1) for m in share if m not in own]
            for move in self.shown:
                if move.move in own:
                    cells = self.row(move)
                else:
                    cells = [core.german_san(self.board, move.move), "fehlt"]
                    cells += [""] * (len(table.columns) - 3 - bool(self.ratings))
                other = share.get(move.move)
                cells.insert(1, "fehlt" if other is None else f"{other:.0f}")
                self.add_move(table, move.move, cells)
        self.query_one("#right").border_subtitle = "" if self.shown else "keine Züge"

    def add_move(self, table: DataTable, move: chess.Move, cells: list) -> None:
        if self.ratings:
            found = self.ratings.get(move)
            cells.insert(1, found.text + (" ?" if found.weak else "") if found else "")
        table.add_row(*cells)

    def row(self, move: core.BookMove) -> list:
        label = core.german_san(self.board, move.move)
        if isinstance(self.source, core.PolyglotSource):
            return [label, f"{move.percent:.0f}", str(move.weight), bar(move.percent)]
        if isinstance(self.source, core.PgnSource):
            decided = move.white + move.draws + move.black
            shares = [f"{100 * n / decided:.0f}" if decided else "–"
                      for n in (move.white, move.draws, move.black)]
            return [label, str(move.games), *shares, result_bar(move)]
        self.board.push(move.move)
        found = self.openings.name(self.board)
        self.board.pop()
        return [label, found[1] if found else ""]

    # --- tree ------------------------------------------------------------

    def fill(self, node) -> None:
        """Adds the book moves below a tree node, once. node.data is its line."""
        if node.children:
            return
        board = chess.Board()
        for move in node.data:
            board.push(move)
        for move in self.source.moves(board):
            label = core.line_text([move.move], board)
            if not isinstance(self.source, core.EpdSource):
                label += f"  {move.percent:.0f} %"
            node.add(label, data=[*node.data, move.move])

    @on(Tree.NodeExpanded)
    def expanded(self, event: Tree.NodeExpanded) -> None:
        self.fill(event.node)

    @on(Tree.NodeSelected)
    def node_selected(self, event: Tree.NodeSelected) -> None:
        board = chess.Board()
        for move in event.node.data:
            board.push(move)
        self.board = board
        self.fill(event.node)
        self.refresh_position()

    def sync_tree(self) -> None:
        """Moves the tree cursor along with the board, where the line is in the tree."""
        tree = self.query_one("#tree", Tree)
        if self.board.root() != chess.Board():
            return
        node = tree.root
        for move in self.board.move_stack:
            self.fill(node)
            node.expand()
            node = next((c for c in node.children if c.data[-1] == move), None)
            if node is None:
                return
        self.call_after_refresh(tree.move_cursor, node)

    # --- actions ---------------------------------------------------------

    def show(self, board: chess.Board) -> None:
        self.board = board
        self.refresh_position()
        self.sync_tree()

    @on(DataTable.RowSelected, "#moves")
    def move_selected(self, event: DataTable.RowSelected) -> None:
        board = self.board.copy()
        board.push(self.shown[event.cursor_row].move)
        self.show(board)

    @on(DataTable.RowHighlighted, "#positions")
    def position_marked(self, event: DataTable.RowHighlighted) -> None:
        self.show(self.source.positions[event.cursor_row].copy())

    @on(DataTable.RowSelected, "#positions")
    def position_chosen(self, event: DataTable.RowSelected) -> None:
        self.show(self.source.positions[event.cursor_row].copy())
        self.query_one("#moves", DataTable).focus()

    def action_play(self) -> None:
        table = self.query_one("#moves", DataTable)
        if self.shown:
            board = self.board.copy()
            board.push(self.shown[table.cursor_row].move)
            self.show(board)

    def action_back(self) -> None:
        if self.board.move_stack:
            board = self.board.copy()
            board.pop()
            self.show(board)

    def action_start(self) -> None:
        self.show(chess.Board())

    def action_search(self) -> None:
        def jump(hit: core.Hit | None) -> None:
            if hit:
                self.show(hit.board.copy())
            self.query_one("#moves", DataTable).focus()

        self.push_screen(SearchScreen(self.source, self.openings), jump)

    def action_compare(self) -> None:
        def load(path: str | None) -> None:
            if path:
                try:
                    other = core.open_source(Path(path).expanduser())
                    report = analysis.compare_report(self.source, other)
                except core.BookError as error:
                    self.notify(str(error), severity="error")
                    return
                self.other = other
                self.add_columns()
                self.refresh_position()
                self.open_report(report)

        self.push_screen(AskFile("Zweites Buch zum Vergleichen"), load)

    def action_gaps(self) -> None:
        def load(path: str | None) -> None:
            if path:
                try:
                    games = core.open_source(Path(path).expanduser())
                    if not isinstance(games, core.PgnSource):
                        raise core.BookError("Für die Lückensuche braucht es eine PGN-Datei.")
                except core.BookError as error:
                    self.notify(str(error), severity="error")
                    return
                self.open_report(analysis.gaps_report(self.source, games))

        self.push_screen(AskFile("Partien (PGN) für die Lückensuche"), load)

    def action_stats(self) -> None:
        self.open_report(analysis.stats_report(self.source))

    def action_versus(self) -> None:
        try:
            report = analysis.versus_report(self.source)
        except core.BookError as error:
            self.notify(str(error), severity="error")
            return
        self.open_report(report)

    def action_check(self) -> None:
        self.open_report(tools.check_report(self.source))

    def write(self, question: str, job) -> None:
        def run(path: str | None) -> None:
            if path:
                try:
                    self.notify(job(Path(path).expanduser()))
                except (core.BookError, OSError) as error:
                    self.notify(str(error), severity="error")

        self.push_screen(AskFile(question), run)

    def action_clean(self) -> None:
        self.write("Gesäuberte Kopie schreiben nach", lambda path: tools.clean(self.source, path))

    def action_export(self) -> None:
        board = self.board.copy()
        self.write("Baum ab der angezeigten Stellung nach (.bin, .pgn, .epd)",
                   lambda path: tools.export(self.source, path, board))

    def action_keys(self) -> None:
        self.push_screen(KeysScreen())

    def action_drill(self) -> None:
        if not self.shown:
            self.notify("Hier hat das Buch keinen Zug.", severity="warning")
            return
        self.push_screen(DrillScreen(engine.Drill(self.source, self.board), self.board_theme))

    def action_engine(self) -> None:
        moves = [m.move for m in self.source.moves(self.board)]
        if not moves:
            self.notify("Hier hat das Buch keinen Zug.", severity="warning")
            return
        try:
            cmd = self.engine_command or engine.command(None)
        except core.BookError as error:
            self.notify(str(error), severity="error")
            return
        self.notify("Die Engine rechnet …", timeout=2)
        self.evaluate(cmd, self.board.copy(), moves)

    @work(thread=True, exclusive=True)
    def evaluate(self, cmd: list[str], board: chess.Board, moves: list[chess.Move]) -> None:
        try:
            with engine.Engine(cmd, self.movetime) as e:
                ratings = e.evaluate(board, moves)
        except core.BookError as error:
            self.call_from_thread(self.notify, str(error), severity="error")
            return
        self.call_from_thread(self.show_ratings, board, ratings)

    def show_ratings(self, board: chess.Board, ratings: dict) -> None:
        if board.fen() != self.board.fen():
            return  # the user has moved on
        self.ratings = ratings
        self.add_columns()
        self.refresh_position(keep_ratings=True)

    def action_settings(self) -> None:
        def apply(choice: str | None) -> None:
            if not choice:
                return
            try:
                if choice.startswith("names:"):
                    self.names = choice.removeprefix("names:")
                    core.use_names(self.names)  # reports follow too
                    self.openings = core.Openings.load(self.names)
                    self.refresh_position(keep_ratings=True)
                    core.save_setting("names", self.names)
                else:
                    self.board_theme = choice
                    self.draw_board()
                    core.save_theme(choice)
            except OSError as error:
                self.notify(f"Nicht gespeichert: {error}", severity="warning")

        self.push_screen(SettingsScreen(self.board_theme, self.names), apply)

    def check_action(self, action: str, parameters) -> bool:
        # the keys of the main view must not fire while a dialog is open
        if action in ("play", "back", "start", "search", "settings", "compare", "gaps", "stats", "check", "clean", "export", "engine", "drill", "keys", "versus"):
            return not isinstance(self.screen, ModalScreen)
        return True
