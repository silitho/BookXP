"""Acceptance tests derived from docs/SPEC.md."""
import struct

import chess
import chess.polyglot
import pytest

from bkx import core


def entry(board, uci, weight):
    m = chess.Move.from_uci(uci)
    raw = m.to_square | (m.from_square << 6)
    return struct.pack(">QHHI", chess.polyglot.zobrist_hash(board), raw, weight, 0)


def make_bin(path, items):
    data = sorted((entry(b, u, w) for b, u, w in items), key=lambda e: e[:8])
    path.write_bytes(b"".join(data))
    return path


def after(*sans):
    b = chess.Board()
    for s in sans:
        b.push_san(s)
    return b


def test_polyglot_sorted_with_percent(tmp_path):
    p = make_bin(tmp_path / "a.BIN", [(chess.Board(), "d2d4", 25), (chess.Board(), "e2e4", 75)])
    moves = core.open_source(p).moves(chess.Board())
    assert [(m.move.uci(), m.weight, round(m.percent)) for m in moves] == [("e2e4", 75, 75), ("d2d4", 25, 25)]


def test_polyglot_zero_weights(tmp_path):
    p = make_bin(tmp_path / "a.bin", [(chess.Board(), "e2e4", 0)])
    assert [m.percent for m in core.open_source(p).moves(chess.Board())] == [0]


@pytest.mark.parametrize("name,data", [("broken.bin", b"123"), ("x.txt", b"")])
def test_errors(tmp_path, name, data):
    (tmp_path / name).write_bytes(data)
    with pytest.raises(core.BookError):
        core.open_source(tmp_path / name)


def test_missing_file(tmp_path):
    with pytest.raises(core.BookError):
        core.open_source(tmp_path / "no.bin")


PGN = """
[Result "1-0"]

1. e4 e5 (1... c5 2. Nf3) 2. Nf3 1-0

[Result "1/2-1/2"]

1. e4 c5 1/2-1/2

[Result "0-1"]

1. d4 d5 0-1

[Result "*"]

1. e4 e5 *

[SetUp "1"]
[FEN "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1"]
[Result "1-0"]

1. e4 1-0
"""


def test_pgn_stats(tmp_path):
    (tmp_path / "g.pgn").write_text(PGN)
    s = core.open_source(tmp_path / "g.pgn")
    first = s.moves(chess.Board())
    assert [(m.move.uci(), m.games, m.white, m.draws, m.black) for m in first] == [
        ("e2e4", 3, 1, 1, 0), ("d2d4", 1, 0, 0, 1)]
    assert round(first[0].percent) == 75
    replies = s.moves(after("e4"))
    assert [(m.move.uci(), m.games) for m in replies] == [("e7e5", 2), ("c7c5", 1)]
    assert s.moves(after("e4", "c5")) == []  # variation is ignored
    assert s.moves(chess.Board("4k3/8/8/8/8/8/4P3/4K3 w - - 0 1"))[0].games == 1


def test_pgn_ply_limit(tmp_path):
    (tmp_path / "g.pgn").write_text(PGN)
    s = core.open_source(tmp_path / "g.pgn", max_ply=1)
    assert s.moves(after("e4")) == []


def test_pgn_transposition(tmp_path):
    (tmp_path / "g.pgn").write_text('[Result "1-0"]\n\n1. Nf3 d5 2. d4 Nf6 1-0\n')
    s = core.open_source(tmp_path / "g.pgn")
    assert s.moves(after("d4", "d5", "Nf3"))[0].move.uci() == "g8f6"


def test_epd(tmp_path):
    lines = [after("e4").epd(), "nonsense line", after("e4", "c5").epd() + ' id "sic";']
    (tmp_path / "s.epd").write_text("\n".join(lines) + "\n\n")
    s = core.open_source(tmp_path / "s.epd")
    assert len(s.positions) == 2 and s.skipped == 1
    assert [m.move.uci() for m in s.moves(chess.Board())] == ["e2e4"]
    assert [m.move.uci() for m in s.moves(after("e4"))] == ["c7c5"]
    assert s.contains(after("e4", "c5")) and not s.contains(after("d4"))


def test_opening_names():
    o = core.Openings.load()
    assert o.name(after("e4", "e5", "Nf3", "Nc6", "Bb5")) == ("C60", "Spanische Partie")
    b = after("e4", "e5", "Nf3", "Nc6", "Bb5")
    for san in ("a6", "Ba4", "Nf6", "O-O", "Be7", "h3", "h6", "a3", "a5"):
        b.push_san(san)
    eco, name = o.name(b)  # not in the list: last named position applies
    assert eco.startswith("C") and "Spanische Partie" in name


def test_german_notation():
    b = after("e4", "e5")
    assert core.german_san(b, chess.Move.from_uci("g1f3")) == "Sf3"
    assert core.line_text(["e2e4", "e7e5", "g1f3"]) == "1.e4 e5 2.Sf3"


@pytest.fixture()
def book(tmp_path):
    items = [(chess.Board(), "e2e4", 10), (after("e4"), "c7c5", 10)]
    return core.open_source(make_bin(tmp_path / "a.bin", items))


def search(q, book):
    return core.search(q, book, core.Openings.load())


def test_search_fen(book):
    fen = after("e4").fen()
    for q in (fen, " ".join(fen.split()[:4])):
        hit, = search(q, book)
        assert hit.board.epd() == after("e4").epd() and hit.in_book
    assert search("8/8/nonsense w - -", book) == []
    assert search("8/8/8/8/8/8/8/8 w - -", book) == []


def test_search_eco(book):
    hits = search("c60", book)
    assert hits and all(h.eco == "C60" for h in hits)


@pytest.mark.parametrize("q", ["1.e4 e5 2.Sf3 Sc6 3.Lb5", "e4 e5 Nf3 Nc6 Bb5", "1. e4 e5 2. Nf3 Nc6 3. Bb5"])
def test_search_moves(book, q):
    hit, = search(q, book)
    assert hit.name == "Spanische Partie" and not hit.in_book
    assert hit.moves[-1].uci() == "f1b5"


def test_search_name(book):
    hits = search("lopez BERLIN", book)
    assert hits and all("Berlin" in h.name and "Spanische Partie" in h.name for h in hits)
    # "in the book" means the position has book moves (SPEC 4)
    king = [h for h in search("king's pawn game", book) if h.name == "Königsbauernspiel"]
    assert king and any(h.in_book for h in king)
    sic = [h for h in search("sicilian defense", book) if h.name == "Sizilianische Verteidigung"]
    assert sic and not sic[0].in_book
    assert search("xyzzy", book) == []
    assert search("   ", book) == []


def test_config(tmp_path, monkeypatch):
    path = tmp_path / "c" / "config.json"
    monkeypatch.setenv("BKX_CONFIG", str(path))
    assert core.load_theme() == "blau"
    core.save_theme("holz")
    assert core.load_theme() == "holz"
    for bad in ("{", '{"theme": "pink"}', "[1]"):
        path.write_text(bad)
        assert core.load_theme() == "blau"
    assert core.THEMES["blau"] == ("#7d98ad", "#4f6b83", "#8a7a2e")


MESSY = '''\ufeff% escape line
[Event "a {b}"]
[Result "1-0"]
1.e4! {comment with ( and [ and 1. d4} e5?! $1 (1... c5 {(} (1... e6) 2. Nf3) ; rest of line 2. d4
2.Nf3+- Nc6 3. Bc4 Bc5 4. 0-0 {
[not a header]
} Nf6 1-0
[Event "no blank line before"]
[Result "0-1"]

1. d4 d5 2. Qh5 c5 0-1

[Result "1/2-1/2"]

1. e4 -- 2. d4 1/2-1/2

[Result "1-0"]

1-0
'''


def test_pgn_messy_text_matches_python_chess(tmp_path):
    import chess.pgn
    p = tmp_path / "m.pgn"
    p.write_text(MESSY, encoding="utf-8")
    expected, games = {}, 0
    with open(p, encoding="utf-8-sig") as handle:
        while (game := chess.pgn.read_game(handle)) is not None:
            games += 1
            board = game.board()
            for move in game.mainline_moves():
                if not move:
                    break
                expected.setdefault(board.epd(), {}).setdefault(move.uci(), 0)
                expected[board.epd()][move.uci()] += 1
                board.push(move)
    source = core.open_source(p)
    assert source.games == games == 4
    got = {k: {m.uci(): s[0] for m, s in v.items()} for k, v in source.table.items()}
    assert got == expected


def test_pgn_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("BKX_CACHE", str(tmp_path / "cache"))
    monkeypatch.setattr(core, "CACHE_FROM", 0)
    p = tmp_path / "g.pgn"
    p.write_text(PGN)
    first = core.open_source(p)
    real = core.pgn_games
    monkeypatch.setattr(core, "pgn_games", lambda path: pytest.fail("read again"))
    second = core.open_source(p)
    assert (second.games, second.table) == (first.games, first.table)
    monkeypatch.setattr(core, "pgn_games", real)
    p.write_text(PGN + '\n[Result "1-0"]\n\n1. c4 1-0\n')
    assert core.open_source(p).games == first.games + 1
    for cache in (tmp_path / "cache").iterdir():
        cache.write_bytes(b"broken")
    assert core.open_source(p).games == first.games + 1
