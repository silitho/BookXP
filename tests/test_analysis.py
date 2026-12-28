"""SPEC 8."""
import chess
import pytest

from bkx import analysis, cli, core
from test_core import after, make_bin


@pytest.fixture()
def books(tmp_path):
    start = chess.Board()
    a = make_bin(tmp_path / "a.bin", [
        (start, "e2e4", 80), (start, "d2d4", 20),
        (after("e4"), "c7c5", 50), (after("e4"), "e7e5", 50),
        (after("d4"), "d7d5", 1)])
    b = make_bin(tmp_path / "b.bin", [
        (start, "e2e4", 75), (start, "c2c4", 25),
        (after("e4"), "c7c5", 100),
        (after("c4"), "e7e5", 1)])
    return core.open_source(a), core.open_source(b)


def test_compare(books):
    r = analysis.compare(*books)
    got = {(core.line_text(d.board.move_stack), core.german_san(d.board, d.move)): (d.a, d.b) for d in r.differences}
    assert got[("", "d4")] == (20, None)
    assert got[("", "c4")] == (None, 25)
    assert got[("1.e4", "c5")] == (50, 100)
    assert got[("1.e4", "e5")] == (50, None)
    assert ("", "e4") not in got  # 5 points
    assert len(got) == 4
    assert (r.only_a, r.only_b) == (1, 1)  # after d4 / after c4
    assert not r.truncated
    assert [len(d.board.move_stack) for d in r.differences] == sorted(len(d.board.move_stack) for d in r.differences)


def test_compare_depth_and_limit(books):
    assert all(not d.board.move_stack for d in analysis.compare(*books, depth=1).differences)
    assert analysis.compare(*books, limit=1).truncated


PGN = "".join(f'[Result "1-0"]\n\n{line} 1-0\n\n' for line in
              ["1. e4 e6"] * 6 + ["1. e4 c5 2. Nf3"] * 5 + ["1. e4 e5"] * 4 + ["1. b3"] * 2)


def test_gaps(books, tmp_path):
    (tmp_path / "g.pgn").write_text(PGN)
    games = core.open_source(tmp_path / "g.pgn")
    r = analysis.gaps(books[0], games)
    got = [(core.line_text(g.board.move_stack), core.german_san(g.board, g.move), g.games, g.book_ends) for g in r.gaps]
    assert got == [("1.e4", "e6", 6, False), ("1.e4 c5", "Sf3", 5, True)]
    assert ("", "b3", 2, False) in [
        (core.line_text(g.board.move_stack), core.german_san(g.board, g.move), g.games, g.book_ends)
        for g in analysis.gaps(books[0], games, min_games=1).gaps]


def test_stats(books):
    s = analysis.stats(books[0])
    assert (s.positions, s.moves, s.depth) == (3, 5, 2)
    assert round(s.average, 2) == 1.67
    assert s.families["Königsbauernspiel"] == 1 and s.families["Damenbauernspiel"] == 1


def test_stats_epd(tmp_path):
    (tmp_path / "a.epd").write_text(f"{after('e4', 'c5').epd()}\n{after('e4', 'c5', 'Nf3').epd()}\n")
    s = analysis.stats(core.open_source(tmp_path / "a.epd"))
    assert s.positions == 2 and s.families == {"Sizilianische Verteidigung": 2}


@pytest.mark.parametrize("args,expect", [
    (["--stats"], "Stellungen"), (["--compare", "b.bin"], "1.e4"), (["--gaps", "g.pgn"], "e6")])
def test_cli_print(books, tmp_path, capsys, args, expect):
    (tmp_path / "g.pgn").write_text(PGN)
    args = [str(tmp_path / x) if "." in x else x for x in args]
    assert cli.main([str(tmp_path / "a.bin"), *args, "--print"]) == 0
    assert expect in capsys.readouterr().out


def own_start_pgn(path):
    elsewhere = after("d4", "d5").fen()
    path.write_text(PGN + "".join(
        f'[FEN "{fen}"]\n[Result "1-0"]\n\n{move} 1-0\n\n'
        for fen, move in [(elsewhere, "2. c4")] * 3 + [(chess.STARTING_FEN, "1. e4")]))
    return path


def test_note_for_games_with_own_start(books, tmp_path, monkeypatch):
    monkeypatch.setenv("BKX_CACHE", str(tmp_path / "cache"))
    monkeypatch.setattr(core, "CACHE_FROM", 0)
    path = own_start_pgn(tmp_path / "own.pgn")
    for _ in range(2):  # read, then from the cache
        games = core.open_source(path)
        for report in (analysis.stats_report(games), analysis.gaps_report(books[0], games)):
            first, note = report.title.split("\n")
            assert "Hinweis" not in first
            assert "3 von 21 Partien" in note and "Grundstellung" in note


def test_no_note_without_own_start(books, tmp_path):
    (tmp_path / "g.pgn").write_text(PGN)
    games = core.open_source(tmp_path / "g.pgn")
    for report in (analysis.stats_report(games), analysis.gaps_report(books[0], games), analysis.stats_report(books[0])):
        assert "Hinweis" not in report.title and "\n" not in report.title


def test_note_is_printed(books, tmp_path, capsys):
    path = own_start_pgn(tmp_path / "own.pgn")
    assert cli.main([str(path), "--stats", "--print"]) == 0
    assert "3 von 21 Partien" in capsys.readouterr().out
