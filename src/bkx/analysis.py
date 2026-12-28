"""Comparing books, finding gaps and counting. Works on core sources only."""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field

import chess

from . import core

DEPTH = 30
LIMIT = 100_000
THRESHOLD = 10


class Walk:
    """Breadth first over all positions reachable by book moves, each once."""

    def __init__(self, sources, depth=DEPTH, limit=LIMIT, start=None):
        self.sources, self.depth, self.limit = sources, depth, limit
        self.start = start or chess.Board()
        self.truncated = False

    def __iter__(self):
        queue = deque([self.start.copy()])
        seen = {core.key(queue[0])}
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


def gaps(book: core.Source, games: core.Source, min_games=5, depth=DEPTH, limit=LIMIT) -> Gaps:
    result = Gaps()
    walk = Walk([book], depth, limit)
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
    walk = Walk([source], depth, limit)
    for board, (moves,) in walk:
        if not moves:
            continue
        result.positions += 1
        result.moves += len(moves)
        result.depth = max(result.depth, len(board.move_stack) + 1)
        family(board)
    result.truncated = walk.truncated
    return result


# --- results as tables, shared by --print and the interface -------------------

@dataclass
class Report:
    title: str
    columns: list[str]
    rows: list[list[str]]
    boards: list  # one board (or None) per row


def _share(value):
    return "fehlt" if value is None else f"{value:.0f} %"


def _cut(truncated):
    return " (bei der Stellungsgrenze abgebrochen)" if truncated else ""


def _start_note(source):
    """A second title line if games begin elsewhere: walks start at the initial position."""
    count = getattr(source, "own_start", 0)
    if not count:
        return ""
    return (f"\nHinweis: {count} von {source.games} Partien beginnen nicht in der Grundstellung; "
            "sie zählen nur, soweit ihre Stellungen von dort erreicht werden.")


def compare_report(a, b, depth=DEPTH) -> Report:
    r = compare(a, b, depth)
    title = (f"{len(r.differences)} Unterschiede; Stellungen nur in {a.path.name}: {r.only_a}, "
             f"nur in {b.path.name}: {r.only_b}{_cut(r.truncated)}")
    rows, boards = [], []
    for d in r.differences:
        rows.append([core.line_text(d.board.move_stack) or "Start", core.german_san(d.board, d.move),
                     _share(d.a), _share(d.b)])
        boards.append(d.board)
    return Report(title, ["Nach", "Zug", "A", "B"], rows, boards)


def gaps_report(book, games, min_games=5, depth=DEPTH) -> Report:
    r = gaps(book, games, min_games, depth)
    rows = [[core.line_text(g.board.move_stack) or "Start", core.german_san(g.board, g.move),
             str(g.games), "Buch endet" if g.book_ends else "Zug fehlt"] for g in r.gaps]
    title = f"{len(rows)} Lücken gegenüber {games.path.name}{_cut(r.truncated)}{_start_note(games)}"
    return Report(title, ["Nach", "Zug", "Partien", "Art"], rows, [g.board for g in r.gaps])


def stats_report(source, depth=DEPTH) -> Report:
    s = stats(source, depth)
    if isinstance(source, core.EpdSource):
        title = f"{s.positions} Stellungen"
    else:
        title = (f"{s.positions} Stellungen mit Zügen, {s.moves} Züge, "
                 f"{s.average:.2f} je Stellung, Tiefe {s.depth} Halbzüge{_cut(s.truncated)}{_start_note(source)}")
    rows = [[name, str(n)] for name, n in s.families.most_common()]
    return Report(title, ["Eröffnung", "Stellungen"], rows, [None] * len(rows))
