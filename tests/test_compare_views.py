"""SPEC 9 (transpositions) and 16 (two books in the graphical view)."""
import json
import threading

import chess
import pytest

from bkx import __version__
from bkx import analysis, cli, core, tools, web
from test_core import after, make_bin
from test_jja_web import get


def line_book(path, *lines):
    items = {}
    for line in lines:
        board = chess.Board()
        for san in line.split():
            move = board.parse_san(san)
            items[board.epd(), move.uci()] = (board.copy(), move.uci(), 1)
            board.push(move)
    return core.open_source(make_bin(path, list(items.values())))


def test_transpositions(tmp_path):
    book = line_book(tmp_path / "a.bin", "d4 e6 c4", "c4 e6 d4", "e4")
    found, truncated = analysis.transpositions(book)
    assert not truncated and len(found) == 1
    lines = {analysis.line_to(b) for b in (found[0].board, *found[0].others)}
    assert lines == {"1.d4 e6 2.c4", "1.c4 e6 2.d4"}
    report = tools.check_report(book)
    assert "0 findings" in report.title and "1 positions with transpositions" in report.title
    assert [r[0] for r in report.rows] == ["transposition"] and " = " in report.rows[0][2]
    assert report.boards[0].epd() == after("d4", "e6", "c4").epd()
    assert tools.check(book) == []  # not a fault


def test_repetition_is_no_transposition(tmp_path):
    book = line_book(tmp_path / "a.bin", "Nf3 Nf6 Ng1 Ng8 e4")
    assert analysis.transpositions(book)[0] == []


def test_transpositions_respect_depth(tmp_path):
    book = line_book(tmp_path / "a.bin", "d4 e6 c4", "c4 e6 d4")
    assert analysis.transpositions(book, depth=2)[0] == []


@pytest.fixture()
def two_books(tmp_path):
    start = chess.Board()
    a = make_bin(tmp_path / "a.bin", [(start, "e2e4", 3), (start, "d2d4", 1)])
    b = make_bin(tmp_path / "b.bin", [(start, "e2e4", 1), (start, "c2c4", 1)])
    return core.open_source(a), core.open_source(b)


def serve(source, other=None):
    httpd = web.make_server(source, 0, other=other)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def test_web_compare(two_books):
    httpd, url = serve(*two_books)
    try:
        assert json.loads(get(url + "/api/info"))["other"] == "b.bin"
        moves = json.loads(get(url + "/api/position"))["moves"]
        assert {m["san"]: (m["percent"], m["b"]) for m in moves} == {
            "e4": (75, 50), "d4": (25, None), "c4": (None, 50)}
        found = json.loads(get(url + "/api/compare"))
        assert found["total"] == 3 and {r["san"] for r in found["rows"]} == {"e4", "d4", "c4"}
        assert 'id="arrows"' in get(url + "/")
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_web_without_second_book(two_books):
    httpd, url = serve(two_books[0])
    try:
        assert json.loads(get(url + "/api/info"))["other"] == ""
        assert json.loads(get(url + "/api/info"))["version"] == __version__  # SPEC 1
        assert 'id="version"' in get(url + "/")
        assert "b" not in json.loads(get(url + "/api/position"))["moves"][0]
        with pytest.raises(Exception):
            get(url + "/api/compare")
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_cli_gui_compare(two_books, monkeypatch):
    called = {}
    monkeypatch.setattr(web, "serve", lambda *args: called.update(other=args[4]))
    a, b = two_books
    assert cli.main([str(a.path), "--gui", "--compare", str(b.path)]) == 0
    assert called["other"].path == b.path
