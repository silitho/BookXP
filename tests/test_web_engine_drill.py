"""SPEC 16: engine rating and practising in the graphical view."""
import json
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import chess
import pytest

from bkx import cli, core, web
from test_core import after, make_bin

FAKE = [sys.executable, str(Path(__file__).parent / "fake_engine.py")]


@pytest.fixture()
def start(tmp_path):
    servers = []

    def run(**options):
        source = core.open_source(make_bin(tmp_path / "a.bin", [
            (chess.Board(), "e2e4", 10), (chess.Board(), "g2g4", 5), (after("e4"), "c7c5", 1)]))
        httpd = web.make_server(source, 0, **options)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        servers.append(httpd)
        base = f"http://127.0.0.1:{httpd.server_address[1]}"

        def get(path, headers=None, **params):
            request = urllib.request.Request(f"{base}{path}?{urllib.parse.urlencode(params)}",
                                             headers=headers or {})
            try:
                with urllib.request.urlopen(request) as response:
                    return response.status, response.read().decode()
            except urllib.error.HTTPError as error:
                return error.code, error.read().decode()

        return lambda *a, **k: (lambda code, body: (code, json.loads(body) if body.startswith("{") and body.count("\n") < 2 else body))(*get(*a, **k))

    yield run
    for httpd in servers:
        httpd.shutdown()
        httpd.server_close()


def test_rate(start):
    api = start(engine_command=FAKE, movetime=0.01)
    code, reply = api("/api/rate")
    assert code == 200
    lines = [json.loads(line) for line in str(reply).splitlines()] if isinstance(reply, str) else [reply]
    # one line per finished move, each with all ratings so far
    assert [list(line["ratings"]) for line in lines] == [["e2e4"], ["e2e4", "g2g4"]]
    assert lines[-1]["ratings"] == {"e2e4": {"text": "+0.30", "weak": False}, "g2g4": {"text": "-0.90", "weak": True}}


def test_rate_arrives_move_by_move(tmp_path):
    """The first rating is there before the engine has finished the last one."""
    source = core.open_source(make_bin(tmp_path / "b.bin", [
        (chess.Board(), "e2e4", 10), (chess.Board(), "g2g4", 5), (chess.Board(), "d2d4", 1)]))
    httpd = web.make_server(source, 0, engine_command=FAKE, movetime=0.01)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{httpd.server_address[1]}/api/rate") as reply:
            assert reply.headers["Content-Length"] is None
            assert list(json.loads(reply.readline())["ratings"]) == ["e2e4"]
            assert len(reply.read().splitlines()) == 2
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_default_thinking_time(tmp_path, monkeypatch):
    """SPEC 16: 0.2 s per move in the graphical view, 0.5 elsewhere, --movetime wins."""
    path = make_bin(tmp_path / "c.bin", [(chess.Board(), "e2e4", 1)])
    seen = []
    monkeypatch.setattr(web, "serve", lambda *args: seen.append(args[7]))
    cli.main([str(path), "--gui"])
    cli.main([str(path), "--gui", "--movetime", "1"])
    assert seen == [0.2, 1.0]


def test_rate_without_book_move(start):
    api = start(engine_command=FAKE, movetime=0.01)
    code, reply = api("/api/rate", moves="g2g4")
    assert code == 400 and reply["error"] == "The book has no move here."


def test_rate_engine_does_not_start(start):
    api = start(engine_command=["/nonexistent"])
    code, reply = api("/api/rate")
    assert code == 400 and reply["error"].startswith("The engine does not start")


def test_rate_without_engine(start, monkeypatch):
    monkeypatch.setattr(web.engine.shutil, "which", lambda name: None)
    code, reply = start()("/api/rate")
    assert code == 400 and reply["error"].startswith("No engine found")


@pytest.mark.parametrize("path", ["/api/rate", "/api/drill/start"])
@pytest.mark.parametrize("site", ["cross-site", "same-site"])
def test_foreign_page(start, path, site):
    code, _ = start(engine_command=FAKE)(path, headers={"Sec-Fetch-Site": site})
    assert code == 403


def test_drill(start):
    api = start()
    code, view = api("/api/drill/start")
    assert code == 200 and view["message"] == "Your move." and not view["done"]
    assert "moves" not in view and "c2" not in view["last"]
    ask = lambda q: api("/api/drill", id=view["id"], q=q)[1]
    assert ask("xyz")["message"] == "There is no such move here."
    assert ask("d4")["message"] == "Not in the book, try again."
    assert ask("")["message"] == "In the book: e4, g4"
    done = ask("e4")
    assert done["message"] == "Right. Reply: c5.  End of the book: 0 of 1 at the first try."
    assert done["done"] and done["line"] == "1.e4 c5" and done["last"] == ["c7", "c5"]
    assert done["fen"].startswith("rnbqkbnr/pp1ppppp/8/2p5/4P3/")


def test_drill_from_position_in_german(start):
    core.use_language("de")
    api = start()
    code, view = api("/api/drill/start", moves="e2e4")
    assert code == 200 and view["message"] == "Du bist am Zug." and view["line"] == "1.e4"
    done = api("/api/drill", id=view["id"], q="c5")[1]
    assert done["message"] == "Richtig.  Ende des Buchs: 1 von 1 auf Anhieb."


def test_drill_without_book_move(start):
    code, reply = start()("/api/drill/start", moves="g2g4")
    assert code == 400 and reply["error"] == "The book has no move here."


def test_drill_unknown(start):
    assert start()("/api/drill", id="nope", q="e4")[0] == 400


def test_page(start):
    page = start()("/")[1]
    for element in ('id="rate"', 'id="practise"', 'id="drill"', 'id="answer"'):
        assert element in page


def test_typed_move(start):
    """SPEC 16: a move typed below the board, German or English letters or UCI."""
    api = start()
    for text in ("Nf3", "Sf3", "g1f3"):
        assert api("/api/move", q=text) == (200, {"uci": "g1f3"})
    code, reply = api("/api/move", q="e5")
    assert code == 400 and reply["error"] == "There is no such move here."


def test_known_variations(start):
    """SPEC 16: at most six named openings that continue the moves on the board."""
    reply = start()("/api/position", moves="e2e4,e7e5")[1]
    found = reply["variations"]
    assert 0 < len(found) <= 6
    assert all(v["moves"][:2] == ["e2e4", "e7e5"] and len(v["moves"]) > 2 for v in found)
    assert len({v["name"].split(":")[0].split(",")[0] for v in found}) == len(found)
    # in turns over the next moves: not all of them start the same way
    assert len({v["moves"][0] for v in start()("/api/position")[1]["variations"]}) > 1
