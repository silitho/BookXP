"""SPEC 9 and 10."""
import struct

import chess
import chess.pgn
import chess.polyglot
import pytest

from bkx import cli, core, tools
from test_core import after, entry, make_bin


def kinds(findings):
    return [(f.kind, f.where) for f in findings]


def test_check_and_clean_epd(tmp_path):
    lines = [
        after("e4").epd(),                                   # 1 fine
        after("e4").epd() + " hmvc 3;",                      # 2 duplicate
        after("e4").mirror().epd(),                          # 3 mirrored
        after("f3", "e5", "g4", "Qh4#").epd(),               # 4 ended
        "4k3/8/8/8/8/8/8/R3K3 w - -",                        # 5 lopsided
        "4k3/4R3/8/8/8/8/8/4K3 w - -",                       # 6 illegal (side not to move in check)
        "nonsense",                                          # 7
    ]
    p = tmp_path / "a.epd"
    p.write_text("\n".join(lines) + "\n")
    assert kinds(tools.check(core.open_source(p))) == [
        ("doppelt", 2), ("gespiegelt", 3), ("beendet", 4), ("einseitig", 5), ("illegal", 6), ("unlesbar", 7)]
    out = tmp_path / "clean.epd"
    tools.clean(core.open_source(p), out)
    assert out.read_text().splitlines() == [lines[0], lines[2], lines[4]]
    with pytest.raises(core.BookError):
        tools.clean(core.open_source(p), out)


def test_check_and_clean_bin(tmp_path):
    b = chess.Board()
    p = tmp_path / "a.bin"
    good = [entry(b, "e2e4", 40000), entry(b, "e2e4", 40000), entry(b, "d2d4", 0)]
    p.write_bytes(b"".join(good + [struct.pack(">QHHI", 1, 0, 1, 0)]))
    assert kinds(tools.check(core.open_source(p))) == [("doppelt", 2), ("Gewicht 0", 3), ("nicht sortiert", 4)]
    out = tmp_path / "b.bin"
    tools.clean(core.open_source(p), out)
    cleaned = core.open_source(out)
    assert tools.check(cleaned) == []
    assert [(m.move.uci(), m.weight) for m in cleaned.moves(b)] == [("e2e4", 65535)]


def test_check_pgn(tmp_path):
    p = tmp_path / "a.pgn"
    p.write_text('[Result "1-0"]\n\n1. e4 1-0\n\n[Result "1-0"]\n\n1. e4 1-0\n\n'
                 '[Result "*"]\n\n1. d4 *\n\n[Result "0-1"]\n\n1. e4 e4 0-1\n')
    found = kinds(tools.check(core.open_source(p)))
    assert ("doppelt", 2) in found and ("ohne Ergebnis", 3) in found and ("regelwidrig", 4) in found
    with pytest.raises(core.BookError):
        tools.clean(core.open_source(p), tmp_path / "b.pgn")


@pytest.fixture()
def book(tmp_path):
    b = chess.Board()
    castle = after("e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5")
    items = [(b, "e2e4", 90), (b, "d2d4", 10), (after("e4"), "e7e5", 5),
             (after("e4", "e5"), "g1f3", 5), (after("e4", "e5", "Nf3"), "b8c6", 5),
             (after("e4", "e5", "Nf3", "Nc6"), "f1c4", 5),
             (after("e4", "e5", "Nf3", "Nc6", "Bc4"), "f8c5", 5), (castle, "e1h1", 7)]
    return core.open_source(make_bin(tmp_path / "book.bin", items))


def test_export_bin_keeps_weights_and_castling(book, tmp_path):
    out = tmp_path / "o.bin"
    tools.export(book, out)
    assert out.read_bytes() == book.path.read_bytes()


def test_export_limits_and_from(book, tmp_path):
    out = tmp_path / "o.bin"
    tools.export(book, out, depth=1, min_share=20)
    assert [(m.move.uci(), m.weight) for m in core.open_source(out).moves(chess.Board())] == [("e2e4", 90)]
    assert core.open_source(out).moves(after("e4")) == []
    sub = tmp_path / "s.epd"
    tools.export(book, sub, start=after("e4", "e5"), depth=1)
    assert {core.key(b) for b in core.open_source(sub).positions} == {
        core.key(after("e4", "e5")), core.key(after("e4", "e5", "Nf3"))}


def test_export_pgn(book, tmp_path):
    out = tmp_path / "o.pgn"
    tools.export(book, out)
    game = chess.pgn.read_game(open(out))
    assert [n.move.uci() for n in game.variations] == ["e2e4", "d2d4"]
    again = core.open_source(out)
    assert again.moves(after("e4"))[0].move.uci() == "e7e5"


def test_export_pgn_weights(tmp_path):
    p = tmp_path / "g.pgn"
    p.write_text('[Result "1-0"]\n\n1. e4 e5 1-0\n\n' * 2 + '[Result "1/2-1/2"]\n\n1. d4 1/2-1/2\n\n'
                 '[Result "0-1"]\n\n1. a3 0-1\n\n')
    out = tmp_path / "o.bin"
    tools.export(core.open_source(p), out)
    got = core.open_source(out)
    assert [(m.move.uci(), m.weight) for m in got.moves(chess.Board())] == [("e2e4", 4), ("d2d4", 1)]
    assert got.moves(after("e4")) == []  # black lost every game with e5


def test_merge(tmp_path):
    a = make_bin(tmp_path / "a.bin", [(chess.Board(), "e2e4", 3)])
    b = make_bin(tmp_path / "b.bin", [(chess.Board(), "e2e4", 4), (chess.Board(), "d2d4", 1)])
    out = tmp_path / "m.bin"
    assert cli.main([str(a), "--merge", str(b), "--export", str(out)]) == 0
    assert [(m.move.uci(), m.weight) for m in core.open_source(out).moves(chess.Board())] == [("e2e4", 7), ("d2d4", 1)]


def test_cli_check_clean_export(book, tmp_path, capsys):
    assert cli.main([str(book.path), "--check", "--print"]) == 0
    assert "0 Befunde" in capsys.readouterr().out
    assert cli.main([str(book.path), "--export", str(tmp_path / "x.epd"), "--from", "e4"]) == 0
    assert cli.main([str(book.path), "--export", str(tmp_path / "x.epd")]) == 2  # exists
    assert cli.main([str(book.path), "--clean", str(tmp_path / "c.bin")]) == 0
