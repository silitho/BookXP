"""SPEC 8 (own start positions, versus) and 17 (SPRT with two books)."""
import chess
import pytest

from bkx import analysis, cli, core, match
from test_core import after, make_bin

ELSEWHERE = after("d4", "d5").fen()


def game(move, result="1-0", white="new", black="base", fen=ELSEWHERE):
    head = f'[White "{white}"]\n[Black "{black}"]\n[Result "{result}"]\n'
    if fen:
        head += f'[FEN "{fen}"]\n'
    return f"{head}\n{move} {result}\n\n"


@pytest.fixture()
def book(tmp_path):
    return core.open_source(make_bin(tmp_path / "a.bin", [(chess.Board(), "e2e4", 1)]))


@pytest.fixture()
def own_start(tmp_path):
    path = tmp_path / "own.pgn"
    path.write_text("".join(game("2. c4 e6 3. Nc3") for _ in range(6)))
    return core.open_source(path)


def test_stats_from_own_start(own_start):
    stats = analysis.stats(own_start)
    assert stats.positions >= 3 and stats.moves == 3
    assert stats.depth == 3  # counted from the start position of the game


def test_gaps_from_own_start(book, own_start):
    gaps = analysis.gaps(book, own_start).gaps
    assert [(g.move.uci(), g.games, g.book_ends) for g in gaps] == [("c2c4", 6, True)]
    row, = analysis.gaps_report(book, own_start).rows
    assert chess.Board(ELSEWHERE).epd() in row[0]


def test_own_start_survives_cache(tmp_path, monkeypatch, own_start):
    monkeypatch.setenv("BKX_CACHE", str(tmp_path / "cache"))
    monkeypatch.setattr(core, "CACHE_FROM", 0)
    for _ in range(2):
        assert analysis.stats(core.open_source(own_start.path)).moves == 3


def versus_file(tmp_path):
    other = after("e4", "c5").fen()
    path = tmp_path / "sprt.pgn"
    path.write_text(
        game("2. c4", "0-1") + game("2. c4", "1-0", "base", "new")  # new loses both
        + game("2. Nf3", "1-0", fen=other) + game("2. Nf3", "1/2-1/2", "base", "new", other)  # 75 %
        + game("1. e4", "1-0", fen="") + game("1. e4", "1-0", "base", "new", "")  # even
        + game("1. b3", "*", fen="") + game("1. b3", "1-0", "x", "y", ""))
    return core.open_source(path)


def test_versus(tmp_path):
    v = analysis.versus(versus_file(tmp_path))
    assert [(o.games, o.score) for o in v.openings] == [(2, 0), (2, 75)]
    assert v.openings[0].board.epd() == chess.Board(ELSEWHERE).epd()
    assert v.openings[1].label == "Sizilianische Verteidigung"
    assert (v.total.wins, v.total.draws, v.total.losses) == (2, 1, 3)


def test_versus_other_player_and_min_games(tmp_path):
    source = versus_file(tmp_path)
    assert [o.score for o in analysis.versus(source, "base").openings] == [25, 100]
    assert analysis.versus(source, min_games=3).openings == []
    with pytest.raises(core.BookError, match="base"):
        analysis.versus(source, "nobody")


def test_versus_needs_pgn(book):
    with pytest.raises(core.BookError):
        analysis.versus(book)


def test_cli_versus(tmp_path, capsys):
    path = versus_file(tmp_path).path
    assert cli.main([str(path), "--versus", "--print"]) == 0
    assert "Sizilianische Verteidigung" in capsys.readouterr().out


@pytest.fixture()
def match_setup(tmp_path):
    """A stand-in for BenchLab that records how it was called."""
    make_bin(tmp_path / "old.bin", [(chess.Board(), "e2e4", 1)])
    make_bin(tmp_path / "new.bin", [(chess.Board(), "d2d4", 1)])
    (tmp_path / "engine").write_text("x")
    (tmp_path / "lab" / "sprt").mkdir(parents=True)
    (tmp_path / "lab" / "sprt" / "sprt.py").write_text(
        "import sys, pathlib\npathlib.Path(__file__).with_name('args').write_text('\\n'.join(sys.argv[1:]))\n")
    return [str(tmp_path / "old.bin"), "--sprt", str(tmp_path / "new.bin"),
            "--engine", str(tmp_path / "engine"), "--benchlab", str(tmp_path / "lab")]


def test_sprt_prints_only(tmp_path, capsys, match_setup):
    assert cli.main(match_setup) == 0
    out = capsys.readouterr().out
    assert f"MainBookFile={(tmp_path / 'new.bin').resolve()}" in out
    assert not (tmp_path / "lab" / "sprt" / "args").exists()


def test_sprt_start(tmp_path, match_setup):
    assert cli.main([*match_setup, "--start"]) == 0
    args = (tmp_path / "lab" / "sprt" / "args").read_text().split("\n")
    pairs = list(zip(args, args[1:]))
    assert ("--new-option", f"MainBookFile={(tmp_path / 'new.bin').resolve()}") in pairs
    assert ("--base-option", f"MainBookFile={(tmp_path / 'old.bin').resolve()}") in pairs
    openings = args[args.index("--openings") + 1]
    assert open(openings).read() == chess.Board().epd() + "\n"


def test_sprt_refuses_broken_book(tmp_path, capsys, match_setup):
    data = (tmp_path / "new.bin").read_bytes()
    (tmp_path / "new.bin").write_bytes(data + data)
    assert cli.main(match_setup) == 2
    assert "--clean" in capsys.readouterr().err


def test_sprt_without_benchlab(tmp_path, capsys, match_setup):
    match_setup[-1] = str(tmp_path / "nowhere")
    assert cli.main(match_setup) == 2
    assert "--benchlab" in capsys.readouterr().err
