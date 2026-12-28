"""Checking, cleaning, exporting and merging books."""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

import chess
import chess.pgn
import chess.polyglot

from . import analysis, core
from .i18n import tr

MAX_WEIGHT = 65535
VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
ENTRY = struct.Struct(">QHHI")
# kinds of findings; the English words are also their ids
KINDS = ("unreadable", "illegal", "duplicate", "mirrored", "finished", "lopsided",
         "not sorted", "weight 0", "illegal move", "no result")


@dataclass
class Finding:
    kind: str
    where: int  # line, entry or game, counted from 1
    board: chess.Board | None = None


def material(board: chess.Board) -> int:
    return sum(VALUES[p.piece_type] * (1 if p.color else -1) for p in board.piece_map().values())


# --- check -------------------------------------------------------------------

def _epd_lines(path: Path):
    """(line number, text, board or None, findings of that line)"""
    seen = set()
    with open(path, encoding="utf-8-sig", errors="replace") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                board = core.parse_position(line)
            except ValueError:
                yield number, line, None, ["unreadable"]
                continue
            found = []
            k = core.key(board)
            if not board.is_valid():
                found.append("illegal")
            elif k in seen:
                found.append("duplicate")
            else:
                if core.key(board.mirror()) in seen:
                    found.append("mirrored")
                if board.is_checkmate() or board.is_stalemate() or board.is_insufficient_material():
                    found.append("finished")
                elif abs(material(board)) >= 3:
                    found.append("lopsided")
            seen.add(k)
            yield number, line, board, found


def _bin_entries(path: Path):
    data = path.read_bytes()
    return [ENTRY.unpack_from(data, i) for i in range(0, len(data), ENTRY.size)]


def check(source: core.Source) -> list[Finding]:
    findings: list[Finding] = []
    if isinstance(source, core.EpdSource):
        for number, _, board, kinds in _epd_lines(source.path):
            findings += [Finding(kind, number, board) for kind in kinds]
    elif isinstance(source, core.PolyglotSource):
        seen, previous = set(), 0
        for number, (key, move, weight, _) in enumerate(_bin_entries(source.data_path), 1):
            if key < previous:
                findings.append(Finding("not sorted", number))
            if (key, move) in seen:
                findings.append(Finding("duplicate", number))
            if not weight:
                findings.append(Finding("weight 0", number))
            seen.add((key, move))
            previous = key
    else:
        seen = set()
        with open(source.path, encoding="utf-8-sig", errors="replace") as handle:
            number = 0
            while (game := chess.pgn.read_game(handle)) is not None:
                number += 1
                if game.errors:
                    findings.append(Finding("illegal move", number))
                    continue
                line = (game.headers.get("FEN"), tuple(game.mainline_moves()))
                if line in seen:
                    findings.append(Finding("duplicate", number))
                seen.add(line)
                if game.headers.get("Result", "*") == "*":
                    findings.append(Finding("no result", number))
    return findings


def check_report(source: core.Source) -> analysis.Report:
    findings = check(source)
    unit = tr({"EPD": "Line", "PGN": "Game"}.get(source.kind, "Entry"))
    rows = [[tr(f.kind), str(f.where), f.board.epd() if f.board else ""] for f in findings]
    counts: dict[str, int] = {}
    for f in findings:
        counts[f.kind] = counts.get(f.kind, 0) + 1
    detail = ", ".join(f"{n} {tr(kind)}" for kind, n in counts.items())
    title = tr("{n} findings", n=len(findings)) + (f": {detail}" if detail else "")
    boards = [f.board for f in findings]
    # not faults, so listed after them
    found, truncated = analysis.transpositions(source)
    title += "; " + tr("{n} positions with transpositions", n=len(found)) + analysis._cut(truncated)
    for t in found:
        lines = [analysis.line_to(board) for board in (t.board, *t.others)]
        rows.append([tr("transposition"), "", " = ".join(lines)])
        boards.append(t.board)
    return analysis.Report(title, [tr("Finding"), unit, tr("Position")], rows, boards)


# --- writing -----------------------------------------------------------------

def _new_file(path) -> Path:
    path = Path(path)
    if path.exists():
        raise core.BookError(tr("The file already exists: {path}", path=path))
    if not path.parent.is_dir():
        raise core.BookError(tr("No such folder: {path}", path=path.parent))
    return path


def _write_bin(path: Path, weights: dict[tuple[int, int], int]) -> int:
    """weights maps (position key, raw move) to weight."""
    items = sorted(weights.items(), key=lambda item: (item[0][0], -item[1]))
    path.write_bytes(b"".join(ENTRY.pack(k, m, min(w, MAX_WEIGHT), 0) for (k, m), w in items if w > 0))
    return sum(1 for _, w in items if w > 0)


def raw_move(board: chess.Board, move: chess.Move) -> int:
    """Polyglot encoding; castling is written as the king taking its own rook."""
    to = move.to_square
    if board.is_castling(move):
        to = chess.square(7 if chess.square_file(to) == 6 else 0, chess.square_rank(to))
    promotion = move.promotion - 1 if move.promotion else 0
    return to | (move.from_square << 6) | (promotion << 12)


def _sum_entries(paths) -> dict[tuple[int, int], int]:
    weights: dict[tuple[int, int], int] = {}
    for path in paths:
        for key, move, weight, _ in _bin_entries(path):
            weights[key, move] = weights.get((key, move), 0) + weight
    return weights


def clean(source: core.Source, target) -> str:
    target = _new_file(target)
    if isinstance(source, core.EpdSource):
        drop = {"duplicate", "finished", "illegal", "unreadable"}
        keep = [line.rstrip("\r\n") for _, line, _, kinds in _epd_lines(source.path) if not drop & set(kinds)]
        target.write_text("".join(line + "\n" for line in keep), encoding="utf-8")
        return tr("{n} positions written", n=len(keep))
    if isinstance(source, core.PolyglotSource):
        return tr("{n} entries written", n=_write_bin(target, _sum_entries([source.data_path])))
    raise core.BookError(tr("PGN files are not cleaned."))


def merge(a: core.Source, b: core.Source, target) -> str:
    target = _new_file(target)
    if not all(isinstance(s, core.PolyglotSource) for s in (a, b)) or target.suffix.lower() != ".bin":
        raise core.BookError(tr("Merging needs two .bin books and a .bin file to write."))
    return tr("{n} entries written", n=_write_bin(target, _sum_entries([a.data_path, b.data_path])))


# --- export ------------------------------------------------------------------

def _weights(source, board, moves) -> list[tuple[chess.Move, int]]:
    if isinstance(source, core.PolyglotSource):
        return [(m.move, m.weight) for m in moves]
    if isinstance(source, core.PgnSource):
        raw = [(m.move, 2 * (m.white if board.turn else m.black) + m.draws) for m in moves]
        top = max((w for _, w in raw), default=0)
        if top > MAX_WEIGHT:
            raw = [(move, max(1, w * MAX_WEIGHT // top) if w else 0) for move, w in raw]
        return raw
    return [(m.move, 1) for m in moves]


class _Filtered(core.Source):
    def __init__(self, source, min_share):
        self.source, self.min_share = source, min_share

    def moves(self, board):
        found = self.source.moves(board)
        if isinstance(self.source, core.EpdSource):
            return found
        return [m for m in found if m.percent >= self.min_share]


def export(source: core.Source, target, start: chess.Board | None = None,
           depth: int = analysis.DEPTH, min_share: float = 0) -> str:
    target = _new_file(target)
    suffix = target.suffix.lower()
    if suffix not in (".bin", ".pgn", ".epd"):
        raise core.BookError(tr("Export writes .bin, .pgn or .epd."))
    start = (start or chess.Board()).copy(stack=False)
    walk = analysis.Walk([_Filtered(source, min_share)], depth + 1, starts=[start])
    visited = []
    for board, (moves,) in walk:
        visited.append((board, moves if len(board.move_stack) < depth else []))
    if suffix == ".epd":
        target.write_text("".join(board.epd() + "\n" for board, _ in visited), encoding="utf-8")
        message = tr("{n} positions written", n=len(visited))
    elif suffix == ".bin":
        weights = {}
        for board, moves in visited:
            key = chess.polyglot.zobrist_hash(board)
            for move, weight in _weights(source, board, moves):
                weights[key, raw_move(board, move)] = weight
        message = tr("{n} entries written", n=_write_bin(target, weights))
    else:
        game = chess.pgn.Game()
        game.setup(start)
        nodes = {core.key(start): game}
        # breadth first: a transposition is continued only where it appears first
        for board, moves in visited:
            node = nodes[core.key(board)]
            for found in moves:
                child = node.add_variation(found.move)
                after = board.copy(stack=False)
                after.push(found.move)
                nodes.setdefault(core.key(after), child)
        target.write_text(str(game) + "\n", encoding="utf-8")
        message = tr("{n} positions written", n=len(visited))
    if walk.truncated:
        message += tr(" (stopped at the position limit)")
    return message


# --- tuning ------------------------------------------------------------------

def tune(book: core.Source, games: core.Source, target) -> str:
    """Reweights book moves by how they scored; adds no moves (SPEC 13)."""
    target = _new_file(target)
    if not isinstance(book, core.PolyglotSource) or target.suffix.lower() != ".bin":
        raise core.BookError(tr("Tuning goes from a .bin book to a .bin file."))
    if not isinstance(games, core.PgnSource):
        raise core.BookError(tr("Tuning needs a PGN file."))
    weights = _sum_entries([book.data_path])
    changed = 0
    walk = analysis.Walk([book], depth=games.max_ply)
    for board, (moves,) in walk:
        played = {m.move: m for m in games.moves(board)}
        if not any(m.move in played for m in moves):
            continue
        key = chess.polyglot.zobrist_hash(board)
        new = {}
        for m in moves:
            stats = played.get(m.move)
            if stats is None or not m.weight:
                new[m.move] = m.weight
                continue
            decided = stats.white + stats.draws + stats.black
            wins = stats.white if board.turn else stats.black
            score = (wins + stats.draws / 2 + 10) / (decided + 20)
            new[m.move] = max(1, int(m.weight * 2 * score))
            changed += 1
        top = max(new.values())
        for move, weight in new.items():
            if top > MAX_WEIGHT and weight:
                weight = max(1, weight * MAX_WEIGHT // top)
            weights[key, raw_move(board, move)] = weight
    return tr("{changed} weights adjusted, {n} entries written", changed=changed, n=_write_bin(target, weights))
