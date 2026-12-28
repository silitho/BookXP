"""SPEC 11 to 13."""
import asyncio
import random
import sys
from pathlib import Path

import chess
import pytest
from textual.widgets import DataTable, Input, Static

from bkx import cli, core, engine, tools
from bkx.app import BkxApp, DrillScreen
from test_app import run
from test_core import after, make_bin

FAKE = [sys.executable, str(Path(__file__).parent / "fake_engine.py")]


@pytest.fixture(autouse=True)
def config(tmp_path, monkeypatch):
    monkeypatch.setenv("BKX_CONFIG", str(tmp_path / "config.json"))


@pytest.fixture()
def book(tmp_path):
    return core.open_source(make_bin(tmp_path / "a.bin", [
        (chess.Board(), "e2e4", 10), (chess.Board(), "g2g4", 5), (after("e4"), "c7c5", 1)]))


def test_evaluate(book):
    with engine.Engine(FAKE, 0.01) as e:
        result = e.evaluate(chess.Board(), [m.move for m in book.moves(chess.Board())])
    got = {m.uci(): (r.text, r.weak) for m, r in result.items()}
    assert got == {"e2e4": ("+0.30", False), "g2g4": ("-0.90", True)}


def test_eval_report(book, capsys, monkeypatch):
    monkeypatch.setattr(engine, "command", lambda path: FAKE)
    assert cli.main([str(book.path), "--eval", "--engine", "x", "--movetime", "0.01", "--print"]) == 0
    out = capsys.readouterr().out
    assert "1 schwache Züge" in out and "g4" in out


def test_engine_missing(book, capsys):
    assert cli.main([str(book.path), "--eval", "--engine", "/nonexistent", "--print"]) == 2
    assert capsys.readouterr().err.startswith("bkx: ")


def test_engine_key(book):
    app = BkxApp(book, engine_command=FAKE, movetime=0.01)

    async def script(pilot):
        await pilot.press("g")
        await app.workers.wait_for_complete()
        await pilot.pause()
        table = app.query_one("#moves", DataTable)
        assert [str(c) for c in table.get_column_at(1)] == ["+0.30", "-0.90 ?"]

    run(app, script)


def test_drill(book):
    drill = engine.Drill(book, chess.Board(), random.Random(1))
    assert drill.try_move("xyz") == engine.UNREADABLE
    assert drill.try_move("d4") == engine.NOT_IN_BOOK
    assert drill.expected() == ["e4", "g4"]
    assert drill.try_move("e4") == engine.RIGHT
    assert drill.reply == "c5" and drill.done
    assert (drill.first_try, drill.asked) == (0, 1)


def test_drill_screen(book):
    app = BkxApp(book)

    async def script(pilot):
        await pilot.press("u")
        assert isinstance(app.screen, DrillScreen)
        app.screen.query_one(Input).value = "e2e4"
        await pilot.press("enter")
        await pilot.pause()
        assert "1 von 1" in str(app.screen.query_one("#feedback", Static).content)
        await pilot.press("escape")

    run(app, script)


def test_tune(book, tmp_path):
    pgn = tmp_path / "g.pgn"
    pgn.write_text('[Result "1-0"]\n\n1. e4 1-0\n\n' * 20 + '[Result "0-1"]\n\n1. g4 0-1\n\n' * 20)
    out = tmp_path / "t.bin"
    assert cli.main([str(book.path), "--tune", str(pgn), "--export", str(out)]) == 0
    tuned = core.open_source(out)
    # e4: (20+10)/40 = 0.75 -> 15; g4: 10/40 = 0.25 -> 2.5
    assert [(m.move.uci(), m.weight) for m in tuned.moves(chess.Board())] == [("e2e4", 15), ("g2g4", 2)]
    assert tuned.moves(after("e4"))[0].weight == 1
