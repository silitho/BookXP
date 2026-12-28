"""SPEC 5 and 16 (turning the board) and SPEC 18 (command palette, wrong options)."""
import json
import threading
import urllib.error

import chess
import pytest
from textual.command import CommandPalette
from textual.widgets import Static

from bkx import cli, core, i18n, web
from bkx.app import BkxApp, DrillScreen, KeysScreen, board_text
from test_app import run
from test_core import after, make_bin
from test_jja_web import get


@pytest.fixture()
def book(tmp_path):
    return core.open_source(make_bin(tmp_path / "a.bin", [(after(), "e2e4", 1)]))


@pytest.mark.parametrize("tall", [True, False])
def test_flipped_coordinates(tall):
    lines = board_text(chess.Board(), "blau", tall, flipped=True).plain.split("\n")
    assert [line[0] for line in lines[:-1] if line[0] != " "] == list("12345678")
    assert lines[-1].split() == list("hgfedcba")


def test_flipped_pieces():
    board = chess.Board("7k/8/8/8/8/8/8/Q6K w - - 0 1")  # queen on a1
    first = board_text(board, "blau", False, flipped=True).plain.split("\n")[0]
    assert first.rstrip().endswith("♛") and "♚" in first  # h1 left, a1 right


def test_flip_key(book):
    app = BkxApp(book)

    def shown():
        return app.query_one("#board", Static).render().plain.split("\n")[-1].split()[0]

    async def script(pilot):
        assert shown() == "a"
        await pilot.press("f")
        assert shown() == "h"
        await pilot.press("u")
        assert isinstance(app.screen, DrillScreen)
        drill = app.screen.query_one("#drillboard", Static).render().plain
        assert drill.split("\n")[-1].split()[0] == "h"
        await pilot.press("escape", "f")
        assert shown() == "a"

    run(app, script)


def test_web_page_has_flip():
    page = web.PAGE.read_text(encoding="utf-8")
    assert 'id="flip"' in page and "Flip board" in web.PAGE_TEXT


@pytest.mark.parametrize("args,words", [
    (["--nonsense"], "unbekannte Argumente: --nonsense"),
    (["--port", "abc"], "Argument --port: ungültiger int-Wert: 'abc'"),
    (["--port"], "Argument --port: ein Argument erwartet"),
    (["--theme", "pink"], "Argument --theme: ungültige Auswahl: 'pink'"),
])
def test_wrong_options_in_german(book, capsys, args, words):
    with pytest.raises(SystemExit) as stop:
        cli.main([str(book.path), "--lang", "de", *args])
    err = capsys.readouterr().err
    assert stop.value.code == 2 and "Aufruf: bkx" in err and "bkx: Fehler: " in err and words in err


def test_missing_file_and_english_stays(book, capsys):
    with pytest.raises(SystemExit):
        cli.main(["--lang", "de"])
    assert "Diese Argumente fehlen: DATEI" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        cli.main(["--nonsense", str(book.path)])
    err = capsys.readouterr().err
    assert "usage: bkx" in err and "error: unrecognized arguments" in err


@pytest.mark.parametrize("language,titles,placeholder,nothing", [
    ("en", {"Theme", "Quit", "Keys", "Screenshot"}, "Search for commands…", "No matches found"),
    ("de", {"Farbschema", "Ende", "Tasten", "Bildschirmfoto"}, "Befehl suchen …", "Keine Treffer."),
])
def test_command_palette(book, language, titles, placeholder, nothing):
    core.use_language(language)
    app = BkxApp(book)

    async def script(pilot):
        assert titles <= {c.title for c in app.get_system_commands(app.screen)}
        await pilot.press("ctrl+p")
        await pilot.pause()
        assert isinstance(app.screen, CommandPalette)
        assert app.screen.query_one("CommandInput").placeholder == placeholder
        await pilot.press(*"qqqq")
        await pilot.pause(1.5)
        options = app.screen.query_one("CommandList")
        prompt = options.get_option_at_index(0).prompt
        assert getattr(prompt, "renderable", prompt).plain == nothing
        await pilot.press("escape")
        await pilot.pause()
        keys = next(c for c in app.get_system_commands(app.screen) if c.title in ("Keys", "Tasten"))
        keys.callback()
        await pilot.pause()
        assert isinstance(app.screen, KeysScreen)

    run(app, script)


def test_web_colour_button():
    """SPEC 16: the board colour is a keyboard-usable button, not a native select."""
    page = web.PAGE.read_text(encoding="utf-8")
    assert "<select" not in page
    assert 'id="theme"' in page and 'aria-haspopup="listbox"' in page and "Escape" in page


@pytest.mark.parametrize("language,label", [("en", "Help"), ("de", "Hilfe")])
def test_help_in_terminal(book, language, label):
    """SPEC 5: help is visible in the key line at 80x24 and can be read to the end."""
    core.use_language(language)
    app = BkxApp(book)

    def screen():
        return [strip.text for strip in app.screen._compositor.render_strips()]

    async def script(pilot):
        assert f"? {label}" in screen()[-1]
        await pilot.press("question_mark")
        await pilot.pause()
        assert isinstance(app.screen, KeysScreen)
        top = "\n".join(screen())
        assert "Ctrl+P" in top or (await pilot.press(*["down"] * 40)) is None
        await pilot.press(*["down"] * 40)
        await pilot.pause()
        assert "Ctrl+P" in "\n".join(screen())  # the last line
        await pilot.press("escape")
        assert not isinstance(app.screen, KeysScreen)

    run(app, script, size=(80, 24))


def test_web_help():
    """SPEC 16: the page has a help button, the key ? and German words for all of it."""
    page = web.PAGE.read_text(encoding="utf-8")
    assert 'id="help"' in page and "<dialog" in page and '"?"' in page
    assert set(web.PAGE_TEXT) <= set(i18n.GERMAN)


@pytest.mark.parametrize("language,label", [("en", "Help"), ("de", "Hilfe")])
def test_help_in_terminal(book, language, label):
    """SPEC 5: help is visible in the key line at 80x24 and can be read to the end."""
    core.use_language(language)
    app = BkxApp(book)

    def screen():
        return [strip.text for strip in app.screen._compositor.render_strips()]

    async def script(pilot):
        assert f"? {label}" in screen()[-1]
        await pilot.press("question_mark")
        await pilot.pause()
        assert isinstance(app.screen, KeysScreen)
        top = "\n".join(screen())
        assert "Ctrl+P" in top or (await pilot.press(*["down"] * 40)) is None
        await pilot.press(*["down"] * 40)
        await pilot.pause()
        assert "Ctrl+P" in "\n".join(screen())  # the last line
        await pilot.press("escape")
        assert not isinstance(app.screen, KeysScreen)

    run(app, script, size=(80, 24))


def test_web_help():
    """SPEC 16: the page has a help button, the key ? and German words for all of it."""
    page = web.PAGE.read_text(encoding="utf-8")
    assert 'id="help"' in page and "<dialog" in page and '"?"' in page
    assert set(web.PAGE_TEXT) <= set(i18n.GERMAN)


def test_web_language_button(book):
    """SPEC 16: EN and DE on the page; the choice applies at once and is saved."""
    core.use_language(None)
    httpd = web.make_server(book, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        assert json.loads(get(url + "/api/info"))["lang"] == "en"
        for language, turn, help_word in (("de", "Weiß am Zug", "Hilfe"), ("en", "White to move", "Help")):
            info = json.loads(get(url + f"/api/language?lang={language}"))
            assert info["lang"] == language and info["text"]["Help"] == help_word
            assert core.load_setting("language") == language
            assert json.loads(get(url + "/api/position"))["turn"] == turn
        with pytest.raises(urllib.error.HTTPError):
            get(url + "/api/language?lang=fr")
        assert core.load_setting("language") == "en"
    finally:
        httpd.shutdown()
        httpd.server_close()
    assert 'id="language"' in web.PAGE.read_text(encoding="utf-8")


def test_web_failures_are_answered(book, monkeypatch):
    """SPEC 16: a failing request gets a message, the connection is not just cut."""
    def broken(*args):
        raise TimeoutError()

    monkeypatch.setattr(web, "rate", broken)
    httpd = web.make_server(book, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        with pytest.raises(urllib.error.HTTPError) as failed:
            get(url + "/api/rate")
        assert failed.value.code == 500
        assert "TimeoutError" in json.loads(failed.value.read())["error"]
    finally:
        httpd.shutdown()
        httpd.server_close()
    words = "No connection to BookXP. Is it still running? Then reload the page."
    assert words in web.PAGE_TEXT and words in i18n.GERMAN


def test_web_practice_is_toggled_in_the_header():
    """SPEC 16: one button in the bar starts and ends practising."""
    page = web.PAGE.read_text(encoding="utf-8")
    header, rest = page.split("</header>")
    assert 'id="practise"' in header and 'id="stop"' not in page
    buttons = rest.split("<script>")[0]
    assert buttons.count("<button") == 5  # Close in the help, four to move about below the board
