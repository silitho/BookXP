"""SPEC 5: pictures in iTerm2, Ghostty and kitty, characters everywhere else."""
import asyncio

import chess
import pytest
from textual.widgets import Static

from bkx import core, pictures
from bkx.app import BkxApp, PictureBoard
from test_core import after, make_bin


@pytest.fixture(autouse=True)
def config(tmp_path, monkeypatch):
    monkeypatch.setenv("BKX_CONFIG", str(tmp_path / "config.json"))


def test_which_terminals():
    assert all(pictures.capable(env) for env in ({"TERM_PROGRAM": "iTerm.app"}, {"TERM_PROGRAM": "ghostty"},
                                                 {"TERM": "xterm-kitty"}))
    assert not any(pictures.capable(env) for env in ({"TERM_PROGRAM": "Apple_Terminal"},
                                                     {"TERM_PROGRAM": "textual"}, {}))


def test_no_pictures_without_terminal(monkeypatch):
    monkeypatch.setenv("TERM_PROGRAM", "iTerm.app")
    assert pictures.load() is None  # tests write into no terminal


def test_board_image():
    pytest.importorskip("PIL")
    light, dark, last = core.THEMES["blau"]
    rgb = lambda colour: tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
    board = chess.Board()
    board.push_san("e4")
    image = pictures.board_image(board, "blau", False, 400)
    corner = lambda x, y: image.getpixel((x * 50 + 1, y * 50 + 1))
    assert image.size == (400, 400)
    assert corner(0, 0) == rgb(light) and corner(1, 0) == rgb(dark)
    assert corner(4, 6) == corner(4, 4) == rgb(last)  # e2, e4
    assert image.getpixel((225, 230)) != rgb(last) and image.getpixel((225, 330)) == rgb(last)
    assert pictures.board_image(board, "blau", True, 400).getpixel((151, 51)) == rgb(last)  # e2 seen from Black


def test_app_with_pictures(tmp_path):
    widget = pytest.importorskip("textual_image.widget")
    source = core.open_source(make_bin(tmp_path / "a.bin", [(chess.Board(), "e2e4", 1), (after("e4"), "c7c5", 1)]))
    app = BkxApp(source, images=(widget.UnicodeImage, (10, 20)))

    async def main():
        async with app.run_test(size=(160, 50)) as pilot:
            await pilot.pause()
            board = app.query_one("#board", PictureBoard)
            image = board.query_one(widget.UnicodeImage)
            assert (image.size.width, image.size.height) == (80, 40)
            assert str(board.query_one(".files", Static).render()).split() == list("abcdefgh")
            await pilot.press("f")
            await pilot.pause()
            assert str(board.query_one(".files", Static).render()).split() == list("hgfedcba")
            await pilot.press("u")
            await pilot.pause()
            assert app.screen.query_one("#drillboard", PictureBoard).query_one(widget.UnicodeImage).size.height >= 16

    asyncio.run(main())
