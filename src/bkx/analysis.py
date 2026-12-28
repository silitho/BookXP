"""Comparing books, finding gaps and counting. Works on core sources only."""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field

import chess

from . import core
from .i18n import tr

DEPTH = 30
LIMIT = 100_000
THRESHOLD = 10


class Walk:
    """Breadth first over all positions reachable by book moves, each once."""

    def __init__(self, sources, depth=DEPTH, limit=LIMIT, starts=None):
        self.sources, self.depth, self.limit = sources, depth, limit
        self.starts = starts or [chess.Board()]  # depth counts from each of them
        self.truncated = False

    def __iter__(self):
        unique = {core.key(board): board.copy() for board in self.starts}
        queue = deque(unique.values())
        seen = set(unique)
        visited = 0
        while queue:
            board = queue.popleft()
            found = [source.moves(board) for source in self.sources]
            if visited >= self.limit:
                self.truncated = True
                return
            visited += 1
            yield board, found
            if len(board.move_stack) + 1 >= self.depth:
                continue
            for move in dict.fromkeys(m.move for moves in found for m in moves):
                child = board.copy()
                child.push(move)
                k = core.key(child)
                if k not in seen:
                    seen.add(k)
                    queue.append(child)


@dataclass
class Difference:
    board: chess.Board
    move: chess.Move
    a: float | None  # share in percent, None if the book lacks the move
    b: float | None

    @property
    def size(self) -> float:
        return abs((self.a or 0) - (self.b or 0))


@dataclass
class Comparison:
    differences: list[Difference] = field(default_factory=list)
    only_a: int = 0
    only_b: int = 0
    truncated: bool = False


def compare(a: core.Source, b: core.Source, depth=DEPTH, limit=LIMIT) -> Comparison:
    result = Comparison()
    walk = Walk([a, b], depth, limit)
    for board, (moves_a, moves_b) in walk:
        if not moves_a or not moves_b:
            result.only_a += bool(moves_a)
            result.only_b += bool(moves_b)
            continue
        share_a = {m.move: m.percent for m in moves_a}
        share_b = {m.move: m.percent for m in moves_b}
        for move in dict.fromkeys([*share_a, *share_b]):
            d = Difference(board, move, share_a.get(move), share_b.get(move))
            if d.a is None or d.b is None or d.size >= THRESHOLD:
                result.differences.append(d)
    result.differences.sort(key=lambda d: (len(d.board.move_stack), -d.size))
    result.truncated = walk.truncated
    return result


@dataclass
class Gap:
    board: chess.Board
    move: chess.Move
    games: int
    book_ends: bool


@dataclass
class Gaps:
    gaps: list[Gap] = field(default_factory=list)
    truncated: bool = False


def _starts(source):
    return source.start_boards() if isinstance(source, core.PgnSource) else None


def line_to(board: chess.Board) -> str:
    """How a walk got to a position: the moves, and where they began if not at the start."""
    root = board.root()
    line = core.line_text(board.move_stack, root)
    if core.key(root) == core.START_KEY:
        return line or tr("Start")
    return tr("{line} from {position}", line=line, position=root.epd()) if line else root.epd()


def gaps(book: core.Source, games: core.Source, min_games=5, depth=DEPTH, limit=LIMIT) -> Gaps:
    result = Gaps()
    walk = Walk([book], depth, limit, _starts(games))
    for board, (moves,) in walk:
        known = {m.move for m in moves}
        for m in games.moves(board):
            if m.games >= min_games and m.move not in known:
                result.gaps.append(Gap(board, m.move, m.games, not known))
    result.gaps.sort(key=lambda g: (-g.games, len(g.board.move_stack)))
    result.truncated = walk.truncated
    return result


@dataclass
class Stats:
    positions: int = 0
    moves: int = 0
    depth: int = 0
    families: Counter = field(default_factory=Counter)
    truncated: bool = False

    @property
    def average(self) -> float:
        return self.moves / self.positions if self.positions else 0


def stats(source: core.Source, depth=DEPTH, limit=LIMIT) -> Stats:
    openings = core.Openings.load()
    result = Stats()

    def family(board):
        found = openings.name(board)
        if found:
            result.families[found[1].split(":")[0]] += 1

    if isinstance(source, core.EpdSource):
        for board in source.positions:
            result.positions += 1
            family(board)
        return result
    walk = Walk([source], depth, limit, _starts(source))
    for board, (moves,) in walk:
        if not moves:
            continue
        result.positions += 1
        result.moves += len(moves)
        result.depth = max(result.depth, len(board.move_stack) + 1)
        family(board)
    result.truncated = walk.truncated
    return result


# --- transpositions ----------------------------------------------------------

@dataclass
class Transposition:
    board: chess.Board  # the position, reached the first way
    others: list[chess.Board] = field(default_factory=list)  # the same, by other moves


def transpositions(source: core.Source, depth=DEPTH, limit=LIMIT) -> tuple[list[Transposition], bool]:
    """Positions the book reaches by different move orders, and whether the walk was cut."""
    walk = Walk([source], depth, limit, _starts(source))
    first = {core.key(board): board for board in walk.starts}
    found: dict[str, Transposition] = {}
    for board, (moves,) in walk:
        if len(board.move_stack) >= depth:
            continue
        for m in moves:
            child = board.copy()
            child.push(m.move)
            k = core.key(child)
            seen = first.setdefault(k, child)
            # the same position later in its own line is a repetition, not another order
            if seen is child or (seen.root() == child.root()
                                 and child.move_stack[:len(seen.move_stack)] == seen.move_stack):
                continue
            found.setdefault(k, Transposition(seen)).others.append(child)
    rows = sorted(found.values(), key=lambda t: len(t.board.move_stack))
    return rows, walk.truncated


# --- two engine versions -----------------------------------------------------

VERSUS_GAMES = 2  # one pair of games with swapped colours
VERSUS_EDGE = 25  # points (percent) away from an even score
NAMING_PLY = 30


@dataclass
class Opened:
    """How one engine did from one beginning."""
    label: str
    board: chess.Board
    wins: int = 0
    draws: int = 0
    losses: int = 0

    @property
    def games(self) -> int:
        return self.wins + self.draws + self.losses

    @property
    def score(self) -> float:
        return 100 * (self.wins + self.draws / 2) / self.games


@dataclass
class Versus:
    openings: list[Opened] = field(default_factory=list)  # those far from even
    total: Opened | None = None


def _beginning(openings, headers, movetext):
    """(key, label, board): the start position of the game, or else its opening."""
    if "FEN" in headers:
        board = chess.Board(headers["FEN"])
        if core.key(board) != core.START_KEY:
            found = openings.by_key.get(core.key(board))
            return core.key(board), found.name if found else board.epd(), board
    board, last = chess.Board(), None
    for ply, token in enumerate(core.mainline_tokens(movetext)):
        if ply >= NAMING_PLY:
            break
        try:
            board.push_san(token)
        except ValueError:
            break
        last = openings.by_key.get(core.key(board)) or last
    if not last:
        return core.START_KEY, tr("no opening name"), chess.Board()
    return last.name, last.name, last.board.copy()


def versus(source: core.Source, player="new", min_games=VERSUS_GAMES) -> Versus:
    if not isinstance(source, core.PgnSource):
        raise core.BookError(tr("Comparing two versions needs a PGN file."))
    openings = core.Openings.load()
    total = Opened(tr("Total"), chess.Board())
    groups: dict[str, Opened] = {}
    players = set()
    for headers, movetext in core.pgn_games(source.path):
        white, black = headers.get("White"), headers.get("Black")
        players |= {white, black}
        result = {"1-0": 1, "1/2-1/2": 0, "0-1": -1}.get(headers.get("Result"))
        if result is None or (white == player) == (black == player):
            continue  # unfinished, not this engine, or against itself
        try:
            k, label, board = _beginning(openings, headers, movetext)
        except ValueError:
            continue
        points = result if white == player else -result
        for row in (total, groups.setdefault(k, Opened(label, board))):
            row.wins += points == 1
            row.draws += points == 0
            row.losses += points == -1
    if not total.games:
        names = ", ".join(sorted(filter(None, players))) or tr("none")
        raise core.BookError(tr("No decided games of {player}. Names in the file: {names}",
                                player=repr(player), names=names))
    rows = [g for g in groups.values() if g.games >= min_games and abs(g.score - 50) >= VERSUS_EDGE]
    rows.sort(key=lambda g: (g.score, -g.games))
    return Versus(rows, total)


# --- results as tables, shared by --print and the interface -------------------

@dataclass
class Report:
    title: str
    columns: list[str]
    rows: list[list[str]]
    boards: list  # one board (or None) per row


def _share(value):
    return tr("missing") if value is None else f"{value:.0f} %"


def _cut(truncated):
    return tr(" (stopped at the position limit)") if truncated else ""


def _start_note(source):
    """A second title line if games begin elsewhere."""
    count = getattr(source, "own_start", 0)
    if not count:
        return ""
    return "\n" + tr("Note: {count} of {games} games do not begin in the initial position; "
                     "they are walked from their own start position.", count=count, games=source.games)


def compare_report(a, b, depth=DEPTH) -> Report:
    r = compare(a, b, depth)
    title = tr("{n} differences; positions only in {a}: {only_a}, only in {b}: {only_b}",
               n=len(r.differences), a=a.path.name, only_a=r.only_a, b=b.path.name,
               only_b=r.only_b) + _cut(r.truncated)
    rows, boards = [], []
    for d in r.differences:
        rows.append([line_to(d.board), core.san(d.board, d.move), _share(d.a), _share(d.b)])
        boards.append(d.board)
    return Report(title, [tr("After"), tr("Move"), "A", "B"], rows, boards)


def gaps_report(book, games, min_games=5, depth=DEPTH) -> Report:
    r = gaps(book, games, min_games, depth)
    rows = [[line_to(g.board), core.san(g.board, g.move),
             str(g.games), tr("book ends") if g.book_ends else tr("move missing")] for g in r.gaps]
    title = (tr("{n} gaps against {name}", n=len(rows), name=games.path.name)
             + _cut(r.truncated) + _start_note(games))
    return Report(title, [tr("After"), tr("Move"), tr("Games"), tr("Kind")], rows, [g.board for g in r.gaps])


def stats_report(source, depth=DEPTH) -> Report:
    s = stats(source, depth)
    if isinstance(source, core.EpdSource):
        title = tr("{n} positions", n=s.positions)
    else:
        title = (tr("{positions} positions with moves, {moves} moves, {average} per position, depth {depth} plies",
                    positions=s.positions, moves=s.moves, average=f"{s.average:.2f}", depth=s.depth)
                 + _cut(s.truncated) + _start_note(source))
    rows = [[name, str(n)] for name, n in s.families.most_common()]
    return Report(title, [tr("Opening"), tr("Positions")], rows, [None] * len(rows))


def versus_report(source, player="new", min_games=VERSUS_GAMES) -> Report:
    v = versus(source, player, min_games)
    t = v.total
    title = tr("{player}: {score} % from {games} games; striking: {n} openings "
               "(from {min} games on, at most {low} % or at least {high} %)",
               player=player, score=f"{t.score:.1f}", games=t.games, n=len(v.openings),
               min=min_games, low=50 - VERSUS_EDGE, high=50 + VERSUS_EDGE)
    rows = [[o.label, str(o.games), f"+{o.wins} ={o.draws} −{o.losses}", f"{o.score:.0f} %"] for o in v.openings]
    return Report(title, [tr("Opening or position"), tr("Games"), "+ = −", tr("Score")], rows,
                  [o.board for o in v.openings])
