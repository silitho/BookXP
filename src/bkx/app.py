"""Textual user interface."""
from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

import chess
from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.app import SystemCommand
from textual.binding import Binding
from textual.command import CommandList, CommandPalette
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.theme import ThemeProvider
from textual.widgets import DataTable, Footer, Header, Input, OptionList, Static, Tree
from textual.widgets.option_list import Option

from . import __version__
from . import analysis, core, engine, i18n, pictures, tools
from .i18n import tr

THEME_NAMES = {"blau": "Blue", "holz": "Wood", "gruen": "Green", "grau": "Gray"}
# no variation selectors: terminals disagree about their width
GLYPHS = {chess.PAWN: "♟", chess.KNIGHT: "♞", chess.BISHOP: "♝",
          chess.ROOK: "♜", chess.QUEEN: "♛", chess.KING: "♚"}


# larger boards draw the pieces in half blocks: two pixel rows per line
def _art(pawn, knight, bishop, rook, queen, king):
    return {piece: rows.split() for piece, rows in enumerate((pawn, knight, bishop, rook, queen, king), chess.PAWN)}


ART_SMALL = _art(  # 7 x 6 pixels
    "....... ....... ..###.. ...#... ..###.. .#####.",
    "..#.#.. .#####. ##.###. #..###. ..###.. .#####.",
    "...#... ..#.##. ..###.. ...#... ..###.. .#####.",
    ".#.#.#. .#####. ..###.. ..###.. ..###.. .#####.",
    "#..#..# ##.#.## .#####. .#####. ..###.. .#####.",
    "...#... ..###.. ...#... ##.#.## ####### .#####.")
ART_LARGE = _art(  # 9 x 8 pixels
    "......... ......... ...###... ..#####.. ...###... ...###... ..#####.. .#######.",
    "...#.#... ..#####.. .##.####. ########. ###.####. ...####.. ..#####.. .#######.",
    "....#.... ...###... ..###.#.. ..##.##.. ..#.###.. ...###... ..#####.. .#######.",
    ".##.#.##. .##.#.##. .#######. ..#####.. ..#####.. ..#####.. .#######. .#######.",
    "#...#...# ##.###.## .#######. .#######. ..#####.. ...###... ..#####.. .#######.",
    "....#.... ..#####.. ....#.... .##.#.##. ####.#### .#######. ..#####.. .#######.")
# body, shade, outline
WHITE = ("#ffffff", "#aebccb", "#14181c")
BLACK_OUTLINED = ("#343b43", "#14181c", "#050607")
BLACK_PLAIN = ("#0b0b0b", "#3d454e")


def _shaded(rows):
    """Marks the right side of every run of three or more pixels as shade (+)."""
    def side(run):
        length = len(run[0])
        dark = 0 if length < 3 else 2 if length >= 7 else 1
        return "#" * (length - dark) + "+" * dark
    return [re.sub("#+", side, row) for row in rows]


def _outlined(rows):
    """Adds a margin of one pixel and draws the outline (o) into it."""
    width = len(rows[0]) + 2
    grid = ["." * width, *(f".{row}." for row in rows), "." * width]

    def touches(y, x):
        return any(0 <= j < len(grid) and 0 <= i < width and grid[j][i] in "#+"
                   for j, i in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)))
    return ["".join("o" if c == "." and touches(y, x) else c for x, c in enumerate(row))
            for y, row in enumerate(grid)]


# by the height of a square in lines
DRAWN = {3: {piece: _shaded(rows) for piece, rows in ART_SMALL.items()},
         4: {piece: _outlined(_shaded(rows)) for piece, rows in ART_SMALL.items()},
         5: {piece: _outlined(_shaded(rows)) for piece, rows in ART_LARGE.items()}}


def _half_blocks(top: str, low: str, colors: tuple, back: str):
    """One line of a square: (character, style) for every two pixels on top of each other."""
    for upper, lower in zip(top, low):
        a, b = (None if pixel == "." else colors["#+o".index(pixel)] for pixel in (upper, lower))
        if a == b:
            yield (" ", f"on {back}") if a is None else ("█", f"{a} on {back}")
        elif a is None:
            yield "▄", f"{b} on {back}"
        else:
            yield "▀", f"{a} on {b or back}"


def square_cells(size: int) -> tuple[int, int]:
    """Columns and lines of a square. Sizes: 0 and 1 use one glyph, 2 to 4 are drawn."""
    height = size + 1
    return (3 if height == 1 else 2 * height + 1), height


def board_size(columns: int, lines: int) -> int:
    """The largest drawn board that fits into this room, else the glyph boards' 1 or 0."""
    for size in (4, 3, 2):
        width, height = square_cells(size)
        if 8 * width + 2 <= columns and 8 * height + 1 <= lines:
            return size
    return 1 if columns >= 42 and lines >= 17 else 0


def board_text(board: chess.Board, theme: str, size: int, flipped: bool = False) -> Text:
    light, dark, last = core.THEMES[theme]
    marked = {board.peek().from_square, board.peek().to_square} if board.move_stack else set()
    width, height = square_cells(size)
    drawn = DRAWN.get(height)
    label = height // 2 if drawn else height - 1
    text = Text(no_wrap=True)
    files = range(7, -1, -1) if flipped else range(8)
    for rank in range(8) if flipped else range(7, -1, -1):
        for row in range(height):
            text.append(f"{rank + 1} " if row == label else "  ", "dim")
            for file in files:
                square = chess.square(file, rank)
                back = last if square in marked else (light if (file + rank) % 2 else dark)
                piece = board.piece_at(square)
                color = piece and ("#ffffff" if piece.color else "#0b0b0b")
                style, cells = f"on {back}", " " * width
                if piece and drawn:
                    picture = drawn[piece.piece_type]
                    colors = WHITE if piece.color else (BLACK_PLAIN if height == 3 else BLACK_OUTLINED)
                    for character, part in _half_blocks(picture[2 * row], picture[2 * row + 1], colors, back):
                        text.append(character, part)
                    continue
                if piece and row == height - 1:
                    cells = GLYPHS[piece.piece_type].center(width)
                    style = f"bold {color} on {back}"
                text.append(cells, style)
            text.append("\n")
    text.append("  " + "".join("abcdefgh"[f].center(width) for f in files), "dim")
    return text


class PictureBoard(Vertical):
    """The board as a picture, with the coordinates as text around it."""

    DEFAULT_CSS = """
    PictureBoard { height: auto; }
    PictureBoard Horizontal { height: auto; }
    PictureBoard .ranks { width: 2; color: $text-muted; }
    PictureBoard .files { color: $text-muted; }
    """

    def __init__(self, image_class, cell: tuple[int, int], **kwargs):
        super().__init__(**kwargs)
        self.image_class, self.cell = image_class, cell
        self.drawn = None

    def compose(self) -> ComposeResult:
        with Horizontal():
            yield Static(classes="ranks")
            yield self.image_class()
        yield Static(classes="files")

    def room(self, columns: int, lines: int) -> tuple[int, int]:
        """Columns and lines of the largest square board that fits (without labels)."""
        width, height = self.cell
        per_square = max(2, min((lines - 1) // 8, (columns - 2) * width // height // 8))
        return round(8 * per_square * height / width), 8 * per_square

    def show(self, board: chess.Board, theme: str, flipped: bool, columns: int, lines: int) -> int:
        """Draws the board and returns its width including the rank labels."""
        cols, rows = self.room(columns, lines)
        state = (board.fen(), tuple(board.move_stack[-1:]), theme, flipped, cols, rows)
        if state != self.drawn:  # sending the same picture again would only flicker
            self.drawn = state
            image = self.query_one(self.image_class)
            image.styles.width, image.styles.height = cols, rows
            image.image = pictures.board_image(board, theme, flipped, rows * self.cell[1])
            ranks = range(1, 9) if flipped else range(8, 0, -1)
            half = rows // 16
            self.query_one(".ranks", Static).update(
                "\n".join(str(rank) if line == half else "" for rank in ranks for line in range(rows // 8)))
            files = "hgfedcba" if flipped else "abcdefgh"
            text = [" "] * (cols + 2)
            for number, name in enumerate(files):
                text[2 + int((number + 0.5) * cols / 8)] = name
            self.query_one(".files", Static).update("".join(text))
        return cols + 2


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


def localize(node) -> None:
    """Puts the key descriptions of a widget or app into the current language."""
    english = {b.key: b.description for cls in reversed(type(node).__mro__)
               for b in cls.__dict__.get("BINDINGS", []) if isinstance(b, Binding)}
    if isinstance(node, App):  # Textual adds this key itself
        english[node.COMMAND_PALETTE_BINDING] = "palette"
    for key, bindings in node._bindings.key_to_bindings.items():
        if key in english:
            node._bindings.key_to_bindings[key] = [replace(b, description=tr(english[key])) for b in bindings]


class Palette(CommandPalette):
    """Textual's command palette with its two fixed texts in the current language."""

    def _start_no_matches_countdown(self, search_value: str) -> None:
        self._stop_no_matches_countdown()
        if not search_value:
            self._list_visible = False
            return

        def show() -> None:
            self.query_one(CommandList).add_option(Option(
                Text(tr("No matches found"), justify="center"), disabled=True, id=self._NO_MATCHES))
            self._list_visible = True

        self._no_matches_timer = self.set_timer(self._NO_MATCHES_COUNTDOWN, show)


class Dialog(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "Close")]

    def __init__(self):
        super().__init__()
        localize(self)


class SearchScreen(Dialog):
    def __init__(self, source, openings):
        super().__init__()
        self.source, self.openings = source, openings
        self.hits: list[core.Hit] = []

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Input(placeholder=tr("FEN, moves, ECO code or name (English or German), then Enter"), id="query")
            yield Static("", id="count")
            yield DataTable(id="hits", cursor_type="row")

    def on_mount(self) -> None:
        self.query_one("#hits", DataTable).add_columns("ECO", tr("in file"), tr("Name"), tr("Moves"))

    @on(Input.Submitted)
    def run_search(self, event: Input.Submitted) -> None:
        self.hits = core.search(event.value, self.source, self.openings)
        table = self.query_one("#hits", DataTable)
        table.clear()
        for h in self.hits:
            table.add_row(h.eco, tr("yes") if h.in_book else tr("no"), h.name, core.line_text(h.moves))
        self.query_one("#count", Static).update(tr("{n} hits", n=len(self.hits)))
        if self.hits:
            table.focus()

    @on(DataTable.RowSelected)
    def chosen(self, event: DataTable.RowSelected) -> None:
        self.dismiss(self.hits[event.cursor_row])


class SettingsScreen(Dialog):
    def __init__(self, current: str):
        super().__init__()
        self.current = current

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog small"):
            yield Static(tr("Settings"))
            yield OptionList(
                *(Option(tr("Board colour: {name}", name=tr(name)), id=theme) for theme, name in THEME_NAMES.items()),
                *(Option(tr("Language: {name}", name=name) + (" ✓" if code == i18n.language() else ""),
                         id=f"lang:{code}") for code, name in i18n.LANGUAGES.items()))

    def on_mount(self) -> None:
        options = self.query_one(OptionList)
        options.highlighted = list(THEME_NAMES).index(self.current)
        options.focus()

    @on(OptionList.OptionSelected)
    def chosen(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)


class AskFile(Dialog):

    def __init__(self, question: str):
        super().__init__()
        self.question = question

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog ask"):
            yield Static(self.question)
            yield Input(placeholder=tr("Path of the file, then Enter"))

    @on(Input.Submitted)
    def chosen(self, event: Input.Submitted) -> None:
        self.dismiss(event.value.strip() or None)


class ReportScreen(Dialog):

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


class DrillScreen(Dialog):

    def __init__(self, drill: engine.Drill, theme: str, flipped: bool = False):
        super().__init__()
        self.drill, self.board_theme, self.flipped = drill, theme, flipped

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield self.app.board_widget("drillboard")
            yield Static(id="feedback")
            yield Input(placeholder=tr("Your move, then Enter (empty: show the book moves)"))

    def on_mount(self) -> None:
        self.draw(tr("Your move."))

    def draw(self, message: str) -> None:
        width, height = self.app.size
        # the dialog takes 90 by 80 percent; below the board: feedback and input
        self.app.paint(self.query_one("#drillboard"), self.drill.board, self.board_theme, self.flipped,
                       width * 9 // 10 - 4, height * 8 // 10 - 8)
        if self.drill.done:
            message += "  " + tr("End of the book: {right} of {asked} at the first try.",
                                 right=self.drill.first_try, asked=self.drill.asked)
            self.query_one(Input).disabled = True
        self.query_one("#feedback", Static).update(Text(message))

    @on(Input.Submitted)
    def answer(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        event.input.value = ""
        if not text:
            self.draw(tr("In the book: {moves}", moves=", ".join(self.drill.expected())))
            return
        result = self.drill.try_move(text)
        if result == engine.RIGHT:
            reply = " " + tr("Reply: {move}.", move=self.drill.reply) if self.drill.reply else ""
            self.draw(tr("Right.") + reply)
        elif result == engine.NOT_IN_BOOK:
            self.draw(tr("Not in the book, try again."))
        else:
            self.draw(tr("There is no such move here."))


KEYS = """\
↑ ↓      choose a move, position or node
Enter →  play the move
←        one move back
Home     start position (Mac: Fn + ←)
Tab      switch between the panels
f        flip the board
/        search
v        compare with a second book
l        gaps against a PGN
i        statistics
w        versions: where new scores strikingly (PGN)
p        check
c        write a cleaned copy
e        export the tree from here
g        the engine rates the moves
u        practise a line
?        this help
Ctrl+P   command palette
s        settings
Esc      close a dialog
q        quit"""


class KeysScreen(Dialog):

    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="dialog keys"):
            yield Static(Text(tr(KEYS)))

    def on_mount(self) -> None:
        self.query_one(VerticalScroll).focus()  # so the arrow keys scroll


class BkxApp(App):
    TITLE = f"BookXP {__version__}"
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
    .keys { width: 64; height: auto; max-height: 100%; }
    """
    BINDINGS = [
        Binding("question_mark", "keys", "Help", key_display="?"),
        Binding("right", "play", "Play", priority=True, show=False),
        Binding("left", "back", "Back", priority=True),
        Binding("home", "start", "Start", priority=True, show=False),
        Binding("slash", "search", "Search", key_display="/"),
        Binding("f", "flip", "Flip", show=False),
        Binding("v", "compare", "Compare", show=False),
        Binding("l", "gaps", "Gaps", show=False),
        Binding("i", "stats", "Statistics", show=False),
        Binding("w", "versus", "Versions", show=False),
        Binding("p", "check", "Check", show=False),
        Binding("c", "clean", "Clean", show=False),
        Binding("e", "export", "Export", show=False),
        Binding("g", "engine", "Engine", show=False),
        Binding("u", "drill", "Practise", show=False),
        Binding("s", "settings", "Settings", show=False),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, source: core.Source, theme_name: str | None = None,
                 other: core.Source | None = None, report: analysis.Report | None = None,
                 engine_command: list[str] | None = None, movetime: float = 0.5, images=None):
        super().__init__()
        localize(self)
        self.source = source
        self.other = other
        self.report = report
        self.engine_command, self.movetime = engine_command, movetime
        self.openings = core.Openings.load()
        self.board_theme = theme_name or core.load_theme()
        self.board = chess.Board()
        self.shown: list[core.BookMove] = []
        self.opening = ""
        self.ratings: dict = {}
        self.flipped = False  # True: seen from Black
        self.images = images  # pictures.load(): None draws the figures with characters

    # --- layout ----------------------------------------------------------

    def compose(self) -> ComposeResult:
        yield Header()
        with Container(id="main"):
            with Vertical(id="left", classes="panel"):
                yield self.board_widget("board")
                yield Static(id="info")
            with Vertical(id="middle", classes="panel"):
                if self.is_epd:
                    yield DataTable(id="positions", cursor_type="row")
                yield Tree(tr("Start position"), data=[], id="tree")
            with Vertical(id="right", classes="panel"):
                yield DataTable(id="moves", cursor_type="row", cursor_foreground_priority="renderable")
        yield Footer(show_command_palette=False)

    def board_widget(self, id: str):
        return PictureBoard(*self.images, id=id) if self.images else Static(id=id)

    def paint(self, widget, board: chess.Board, theme: str, flipped: bool, columns: int, lines: int) -> int:
        """Draws into a board widget that has columns x lines of room; returns the width used."""
        if self.images:
            return widget.show(board, theme, flipped, columns, lines)
        size = board_size(columns, lines)
        widget.update(board_text(board, theme, size, flipped))
        return 8 * square_cells(size)[0] + 2

    @property
    def is_epd(self) -> bool:
        return isinstance(self.source, core.EpdSource)

    def on_mount(self) -> None:
        self.set_titles()
        table = self.query_one("#moves", DataTable)
        self.add_columns()
        if self.is_epd:
            self.fill_positions()
        tree = self.query_one("#tree", Tree)
        self.fill(tree.root)
        tree.root.expand()
        self.refresh_position()
        (self.query_one("#positions", DataTable) if self.is_epd else table).focus()
        if self.report:
            self.open_report(self.report)

    def set_titles(self) -> None:
        self.sub_title = f"{self.source.path.name} · {tr(self.source.kind)} · {self.source.summary()}"
        self.query_one("#left").border_title = tr("Position")
        self.query_one("#middle").border_title = tr("Positions and tree") if self.is_epd else tr("Tree")
        self.query_one("#right").border_title = tr("Moves")

    def fill_positions(self) -> None:
        positions = self.query_one("#positions", DataTable)
        positions.add_columns(tr("No."), "FEN")
        for number, board in enumerate(self.source.positions, 1):
            positions.add_row(str(number), board.epd())

    def retranslate(self) -> None:
        """Redraws the main view after the language was changed."""
        localize(self)
        self.refresh_bindings()
        self.openings = core.Openings.load()
        self.set_titles()
        self.add_columns()
        board = self.board
        if self.is_epd:  # relabelled, not refilled: that would move the board
            positions = self.query_one("#positions", DataTable)
            next(iter(positions.columns.values())).label = Text(tr("No."))
            positions.refresh()
        tree = self.query_one("#tree", Tree)
        tree.clear()
        tree.root.set_label(tr("Start position"))
        self.fill(tree.root)
        tree.root.expand()
        self.board = board
        self.refresh_position(keep_ratings=True)
        self.sync_tree()

    def add_columns(self) -> None:
        table = self.query_one("#moves", DataTable)
        table.clear(columns=True)
        if isinstance(self.source, core.PolyglotSource):
            columns = [tr("Move"), "%", tr("Weight"), tr("Share")]
        elif isinstance(self.source, core.PgnSource):
            columns = [tr("Move"), tr("Games"), tr("Wh %"), tr("Dr %"), tr("Bl %"), tr("W / D / B")]
        else:
            columns = [tr("Move"), tr("Name")]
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
        wide = self.size.width >= 100
        # beside the board: tree and moves (56) and the frame (4); below it: the info lines
        width = self.paint(self.query_one("#board"), self.board, self.board_theme, self.flipped,
                           self.size.width - (60 if wide else 6), self.size.height - 8)
        self.query_one("#left").styles.width = max(46, width + 4) if wide else "1fr"

    def refresh_position(self, keep_ratings: bool = False) -> None:
        if self.ratings and not keep_ratings:
            self.ratings = {}
            self.add_columns()
        self.draw_board()
        found = self.openings.name(self.board)
        # positions reached by search have no move history
        name = f"{found[1]} ({found[0]})" if found else ""
        line = core.line_text(self.board.move_stack, self.board.root()) if self.board.move_stack else ""
        side = tr("White to move") if self.board.turn else tr("Black to move")
        self.query_one("#info", Static).update(
            Text("\n".join(filter(None, [name, line, side]))))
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
                    cells = [core.san(self.board, move.move), tr("missing")]
                    cells += [""] * (len(table.columns) - 3 - bool(self.ratings))
                other = share.get(move.move)
                cells.insert(1, tr("missing") if other is None else f"{other:.0f}")
                self.add_move(table, move.move, cells)
        self.query_one("#right").border_subtitle = "" if self.shown else tr("no moves")

    def add_move(self, table: DataTable, move: chess.Move, cells: list) -> None:
        if self.ratings:
            found = self.ratings.get(move)
            cells.insert(1, found.text + (" ?" if found.weak else "") if found else "")
        table.add_row(*cells)

    def row(self, move: core.BookMove) -> list:
        label = core.san(self.board, move.move)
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
        tree = self.query_one("#tree", Tree)  # the tree starts over too
        tree.root.collapse_all()
        tree.root.expand()
        self.show(chess.Board())
        self.call_after_refresh(tree.move_cursor, tree.root)

    def action_flip(self) -> None:
        self.flipped = not self.flipped
        self.draw_board()

    # --- command palette and Textual's own messages ------------------------

    def get_system_commands(self, screen):
        yield SystemCommand(tr("Theme"), tr("Change the current theme"), self.action_change_theme)
        yield SystemCommand(tr("Quit"), tr("Quit the application"), self.action_quit)
        yield SystemCommand(tr("Keys"), tr("Show all keys"), self.action_keys)
        if screen.maximized is not None:
            yield SystemCommand(tr("Minimize"), tr("Restore the panel to its normal size"), screen.action_minimize)
        elif screen.focused is not None and screen.focused.allow_maximize:
            yield SystemCommand(tr("Maximize"), tr("Maximize the focused panel"), screen.action_maximize)
        yield SystemCommand(tr("Screenshot"), tr("Save the screen as an SVG file"),
                            lambda: self.set_timer(0.1, self.deliver_screenshot))

    def action_command_palette(self) -> None:
        if self.use_command_palette and not CommandPalette.is_open(self):
            self.push_screen(Palette(placeholder=tr("Search for commands…"), id="--command-palette"))

    def search_themes(self) -> None:
        self.push_screen(Palette(providers=[ThemeProvider], placeholder=tr("Search for themes…")))

    def action_help_quit(self) -> None:
        self.notify(tr("Press q to quit."))

    def _on_delivery_complete(self, event) -> None:
        event.prevent_default()  # Textual's message is English
        if event.name == "screenshot":
            self.notify(tr("Screenshot saved: {path}", path=event.path or ""), markup=False)

    def _on_delivery_failed(self, event) -> None:
        event.prevent_default()
        if event.name == "screenshot":
            self.notify(tr("The screenshot could not be saved."), severity="error")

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

        self.push_screen(AskFile(tr("Second book to compare with")), load)

    def action_gaps(self) -> None:
        def load(path: str | None) -> None:
            if path:
                try:
                    games = core.open_source(Path(path).expanduser())
                    if not isinstance(games, core.PgnSource):
                        raise core.BookError(tr("Finding gaps needs a PGN file."))
                except core.BookError as error:
                    self.notify(str(error), severity="error")
                    return
                self.open_report(analysis.gaps_report(self.source, games))

        self.push_screen(AskFile(tr("Games (PGN) for finding gaps")), load)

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
        self.write(tr("Write a cleaned copy to"), lambda path: tools.clean(self.source, path))

    def action_export(self) -> None:
        board = self.board.copy()
        self.write(tr("Write the tree from the shown position to (.bin, .pgn, .epd)"),
                   lambda path: tools.export(self.source, path, board))

    def action_keys(self) -> None:
        self.push_screen(KeysScreen())

    def action_drill(self) -> None:
        if not self.shown:
            self.notify(tr("The book has no move here."), severity="warning")
            return
        self.push_screen(DrillScreen(engine.Drill(self.source, self.board), self.board_theme, self.flipped))

    def action_engine(self) -> None:
        moves = [m.move for m in self.source.moves(self.board)]
        if not moves:
            self.notify(tr("The book has no move here."), severity="warning")
            return
        try:
            cmd = self.engine_command or engine.command(None)
        except core.BookError as error:
            self.notify(str(error), severity="error")
            return
        self.notify(tr("The engine is thinking …"), timeout=2)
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
                if choice.startswith("lang:"):
                    language = choice.removeprefix("lang:")
                    core.use_language(language)  # reports follow too
                    self.retranslate()
                    core.save_setting("language", language)
                else:
                    self.board_theme = choice
                    self.draw_board()
                    core.save_theme(choice)
            except OSError as error:
                self.notify(tr("Not saved: {error}", error=error), severity="warning")

        self.push_screen(SettingsScreen(self.board_theme), apply)

    def check_action(self, action: str, parameters) -> bool:
        # the keys of the main view must not fire while a dialog is open
        if action in ("play", "back", "start", "search", "settings", "compare", "gaps", "stats", "check", "clean", "export", "engine", "drill", "keys", "versus", "flip"):
            return not isinstance(self.screen, ModalScreen)
        return True
