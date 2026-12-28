"""Engine evaluation and practising lines."""
from __future__ import annotations

import random
import shutil
from dataclasses import dataclass

import chess
import chess.engine

from . import analysis, core
from .i18n import tr

WEAK = 50  # centipawns below the best result


def command(path: str | None) -> list[str]:
    """The engine to start: the given path, the setting or sice on the search path."""
    chosen = path or core.load_setting("engine") or shutil.which("sice")
    if not chosen:
        raise core.BookError(tr("No engine found. Give one with --engine PATH."))
    return [chosen]


@dataclass
class Rating:
    score: chess.engine.Score  # from the mover's side
    weak: bool

    @property
    def text(self) -> str:
        if self.score.is_mate():
            return f"#{self.score.mate()}"
        return f"{self.score.score() / 100:+.2f}"


class Engine:
    def __init__(self, cmd: list[str], movetime: float = 0.5):
        self.limit = chess.engine.Limit(time=movetime)
        try:
            self.engine = chess.engine.SimpleEngine.popen_uci(cmd)
        except (OSError, chess.engine.EngineError) as error:
            raise core.BookError(tr("The engine does not start: {error}", error=error)) from error

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        try:
            self.engine.quit()
        except chess.engine.EngineError:
            pass

    def _score(self, board, roots=None):
        info = self.engine.analyse(board, self.limit, root_moves=roots, game=object())
        return info["score"].pov(board.turn)

    def stream(self, board: chess.Board, moves: list[chess.Move]):
        """After each move: the ratings so far. "Weak" may still change."""
        try:
            best = self._score(board) if moves else None
            scores = {}
            for move in moves:
                scores[move] = self._score(board, [move])
                best = max(best, scores[move], key=_centipawns)
                yield {m: Rating(s, _centipawns(best) - _centipawns(s) >= WEAK) for m, s in scores.items()}
        except (chess.engine.EngineError, TimeoutError) as error:
            raise core.BookError(tr("Engine error: {error}", error=error)) from error

    def evaluate(self, board: chess.Board, moves: list[chess.Move]) -> dict[chess.Move, Rating]:
        ratings = {}
        for ratings in self.stream(board, moves):
            pass
        return ratings


def _centipawns(score) -> int:
    return score.score(mate_score=100_000)


def eval_report(source: core.Source, cmd, movetime=0.5, positions=100, progress=None) -> analysis.Report:
    rows, boards, seen = [], [], 0
    with Engine(cmd, movetime) as engine:
        for board, (moves,) in analysis.Walk([source]):
            if not moves:
                continue
            if seen >= positions:
                break
            seen += 1
            if progress:
                progress(seen)
            ratings = engine.evaluate(board, [m.move for m in moves])
            for move, rating in ratings.items():
                if rating.weak:
                    rows.append([core.line_text(board.move_stack) or tr("Start"),
                                 core.san(board, move), rating.text])
                    boards.append(board)
    title = tr("{n} weak moves in {positions} positions", n=len(rows), positions=seen)
    return analysis.Report(title, [tr("After"), tr("Move"), tr("Rating")], rows, boards)


RIGHT, NOT_IN_BOOK, UNREADABLE = "right", "not in book", "unreadable"


def read_move(board: chess.Board, text: str) -> chess.Move | None:
    """A typed move, SAN with English or German piece letters or UCI; None if there is none."""
    for candidate in (text, text.translate(core._ENGLISH)):
        candidate = candidate.replace("0", "O")
        for parse in (board.parse_san, board.parse_uci):
            try:
                return parse(candidate) or None
            except ValueError:
                pass
    return None


class Drill:
    """Play the side to move; the book answers."""

    def __init__(self, source: core.Source, board: chess.Board, rng: random.Random | None = None):
        self.source, self.board = source, board.copy()
        self.rng = rng or random.Random()
        self.asked = self.first_try = 0
        self.missed = False
        self.reply = ""

    @property
    def done(self) -> bool:
        return not self.source.moves(self.board)

    def expected(self) -> list[str]:
        self.missed = True  # looking it up does not count as knowing it
        return [core.san(self.board, m.move) for m in self.source.moves(self.board)]

    def try_move(self, text: str) -> str:
        move = read_move(self.board, text.strip())
        if move is None:
            return UNREADABLE
        if move not in {m.move for m in self.source.moves(self.board)}:
            self.missed = True
            return NOT_IN_BOOK
        self.asked += 1
        self.first_try += not self.missed
        self.missed = False
        self.board.push(move)
        self.reply = ""
        answers = self.source.moves(self.board)
        if answers:
            weights = [max(m.weight or m.games, 1) for m in answers]
            answer = self.rng.choices(answers, weights)[0].move
            self.reply = core.san(self.board, answer)
            self.board.push(answer)
        return RIGHT
