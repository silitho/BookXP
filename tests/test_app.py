"""SPEC 1, 5 and 6 against the running interface."""
import asyncio

import chess
import pytest
from textual.widgets import DataTable, Static, Tree

from bkx import __version__
from bkx import cli, core, web
from bkx.app import BkxApp, SearchScreen, SettingsScreen, board_text, square_cells
from test_core import PGN, after, make_bin


def run(app, script, size=(140, 45)):
    async def go():
        async with app.run_test(size=size) as pilot:
            await pilot.pause()
            await script(pilot)

    asyncio.run(go())


@pytest.fixture(autouse=True)
def config(tmp_path, monkeypatch):
    monkeypatch.setenv("BKX_CONFIG", str(tmp_path / "config.json"))


@pytest.fixture(params=["bin", "pgn", "epd"])
def source(request, tmp_path):
    if request.param == "bin":
        return core.open_source(make_bin(tmp_path / "a.bin", [
            (chess.Board(), "e2e4", 10), (after("e4"), "c7c5", 10)]))
    path = tmp_path / f"a.{request.param}"
    path.write_text(PGN if request.param == "pgn"
                    else f"{after('e4').epd()}\n{after('e4', 'c5').epd()}\n")
    return core.open_source(path)


def test_browse(source):
    app = BkxApp(source)

    async def script(pilot):
        if source.kind == "EPD":
            assert app.board.epd() == after("e4").epd()  # first position in the file
            await pilot.press("home")
            app.query_one("#moves", DataTable).focus()
        for key in ("enter", "right"):
            await pilot.press(key)
            await pilot.pause()
        assert len(app.board.move_stack) == 2
        assert app.query_one("#tree", Tree).cursor_node.data == app.board.move_stack
        await pilot.press("left")
        assert len(app.board.move_stack) == 1
        await pilot.press("home")
        assert app.board == chess.Board()

    run(app, script)


@pytest.mark.parametrize("tall", [True, False])
def test_board_coordinates(tall):
    lines = board_text(chess.Board(), "blau", tall).plain.split("\n")
    assert [line[0] for line in lines[:-1] if line[0] != " "] == list("87654321")
    assert lines[-1].split() == list("abcdefgh")


def colours(size):
    """The colours of the pieces in the start position on a drawn board."""
    text = board_text(chess.Board(), "blau", size)
    return {part.lower() for span in text.spans for part in str(span.style).split()}


@pytest.mark.parametrize("size", [4, 3])
def test_large_drawn_pieces_have_outline_and_shade(size):
    assert {"#ffffff", "#aebccb", "#14181c",  # white: body, shade, outline
            "#343b43", "#050607"} <= colours(size)  # black: dark gray body, outline


def test_small_drawn_pieces_have_shade_only():
    assert {"#ffffff", "#aebccb", "#0b0b0b", "#3d454e"} <= colours(2)
    assert not {"#14181c", "#050607", "#343b43"} & colours(2)


@pytest.mark.parametrize("size", [4, 3, 2])
def test_drawn_squares_keep_their_size(size):
    width, height = square_cells(size)
    lines = board_text(chess.Board(), "blau", size).plain.split("\n")
    assert len(lines) == 8 * height + 1
    assert {len(line) for line in lines[:-1]} == {8 * width + 2}


def test_search_jumps(source):
    app = BkxApp(source)

    async def script(pilot):
        await pilot.press("slash")
        assert isinstance(app.screen, SearchScreen)
        await pilot.press(*"e4", "enter")
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        assert app.board.epd() == after("e4").epd()

    run(app, script)


def test_settings_saved(source):
    app = BkxApp(source)

    async def script(pilot):
        assert app.board_theme == "blau"
        await pilot.press("s")
        assert isinstance(app.screen, SettingsScreen)
        await pilot.press("down", "enter")
        await pilot.pause()
        assert app.board_theme == "holz" and core.load_theme() == "holz"

    run(app, script)


def test_narrow_layout(source):
    app = BkxApp(source)

    async def script(pilot):
        assert app.screen.has_class("narrow")
        assert app.query_one("#moves", DataTable).row_count == 1 or source.kind == "PGN"

    run(app, script, size=(60, 30))


@pytest.mark.parametrize("name,data", [("no.bin", None), ("bad.bin", b"1"), ("x.doc", b"")])
def test_cli_errors(tmp_path, capsys, name, data):
    if data is not None:
        (tmp_path / name).write_bytes(data)
    assert cli.main([str(tmp_path / name)]) == 2
    err = capsys.readouterr().err
    assert err.startswith("bkx: ") and err.count("\n") == 1


def test_epd_list_moves_board(tmp_path):
    (tmp_path / "a.epd").write_text(f"{after('e4').epd()}\n{after('d4').epd()}\n")
    app = BkxApp(core.open_source(tmp_path / "a.epd"))

    async def script(pilot):
        await pilot.press("down")
        await pilot.pause()
        assert app.board.epd() == after("d4").epd()
        await pilot.press("enter")
        assert app.focused.id == "moves"

    run(app, script)


def test_compare_gaps_stats_screens(tmp_path):
    a = make_bin(tmp_path / "a.bin", [(chess.Board(), "e2e4", 1)])
    make_bin(tmp_path / "b.bin", [(chess.Board(), "d2d4", 1)])
    (tmp_path / "g.pgn").write_text('[Result "1-0"]\n\n1. c4 1-0\n\n' * 5)
    app = BkxApp(core.open_source(a))

    async def script(pilot):
        for key, path, rows in (("v", "b.bin", 2), ("l", "g.pgn", 1)):
            await pilot.press(key)
            app.screen.query_one("Input").value = str(tmp_path / path)
            await pilot.press("enter")
            await pilot.pause()
            assert app.screen.query_one("#report", DataTable).row_count == rows
            await pilot.press("escape")
            await pilot.pause()
        table = app.query_one("#moves", DataTable)
        assert [str(table.get_row_at(i)[1]) for i in range(table.row_count)] == ["missing", "100"]
        await pilot.press("i")
        assert app.screen.query_one("#report", DataTable) is not None

    run(app, script)


def test_check_and_export_keys(tmp_path):
    a = make_bin(tmp_path / "a.bin", [(chess.Board(), "e2e4", 1)])
    app = BkxApp(core.open_source(a))

    async def script(pilot):
        await pilot.press("p")
        await pilot.pause()
        assert app.screen.query_one("#report", DataTable).row_count == 0
        await pilot.press("escape")
        await pilot.press("e")
        app.screen.query_one("Input").value = str(tmp_path / "o.epd")
        await pilot.press("enter")
        await pilot.pause()
        assert (tmp_path / "o.epd").read_text().count("\n") == 2

    run(app, script)


def test_visible_name(source, capsys):
    """SPEC 1: the visible name is BookXP, the command is bkx."""
    assert BkxApp(source).title == f"BookXP {__version__}"
    with pytest.raises(SystemExit):
        cli.main(["--version"])
    assert capsys.readouterr().out.startswith("BookXP ")
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    assert capsys.readouterr().out.startswith("usage: bkx ")
    assert "<title>BookXP</title>" in web.PAGE.read_text(encoding="utf-8")


@pytest.mark.parametrize("window, square", [((80, 24), 3), ((110, 30), 5), ((130, 34), 7),
                                            ((140, 42), 9), ((160, 50), 11)])
def test_board_grows_with_window(source, window, square):
    """SPEC 5: the largest board that fits, with coordinates and all 32 pieces visible."""
    app = BkxApp(source)

    async def script(pilot):
        lines = app.query_one("#board", Static).render().plain.split("\n")
        assert len(lines[-2]) == 2 + 8 * square
        assert [line[0] for line in lines[:-1] if line[0] != " "] == list("87654321")
        assert lines[-1].split() == list("abcdefgh")

    async def main():
        async with app.run_test(size=window) as pilot:
            await pilot.pause()
            await script(pilot)

    asyncio.run(main())


def test_start_closes_tree(source):
    """SPEC 5: Home returns to the start position and closes the tree below the first moves."""
    app = BkxApp(source)

    async def script(pilot):
        tree = app.query_one("#tree", Tree)
        app.show(after("e4", "c5"))
        await pilot.pause()
        await pilot.press("home")
        await pilot.pause()
        assert app.board == chess.Board()
        assert tree.root.is_expanded and not any(node.is_expanded for node in tree.root.children)
        assert tree.cursor_node is tree.root

    run(app, script)


def test_key_bar_is_short(source):
    """SPEC 5: the key bar names back, help, search and quit only; the other keys still work."""
    app = BkxApp(source)

    async def script(pilot):
        shown = {b.binding.key for b in app.screen.active_bindings.values() if b.binding.show}
        assert shown == {"left", "question_mark", "slash", "q"}
        await pilot.press("s")
        assert isinstance(app.screen, SettingsScreen)

    run(app, script)
