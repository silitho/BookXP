"""SPEC 18: English is the default, German is chosen and saved."""
import ast
import json
import string
import threading
from pathlib import Path

import pytest
from textual.widgets import DataTable, OptionList, Tree

from bkx import cli, core, i18n, web
from bkx.app import BkxApp
from test_app import run
from test_core import after, make_bin
from test_jja_web import get


@pytest.fixture()
def book(tmp_path):
    return core.open_source(make_bin(tmp_path / "a.bin", [
        (after(), "g1f3", 1), (after("Nf3"), "g8f6", 1)]))


def help_text(capsys, *args):
    with pytest.raises(SystemExit):
        cli.main([*args, "--help"])
    return capsys.readouterr().out


def test_command_line(book, capsys):
    assert "Browse chess opening books" in help_text(capsys)
    assert "Eröffnungsbücher" in help_text(capsys, "--lang", "de")
    assert "Eröffnungsbücher" in help_text(capsys, "--lang=de")
    core.save_setting("language", "de")
    assert "Eröffnungsbücher" in help_text(capsys)
    assert "Browse chess opening books" in help_text(capsys, "--lang", "en")


def test_messages_and_letters(book, capsys, tmp_path):
    assert cli.main([str(tmp_path / "no.bin")]) == 2
    assert "File not found" in capsys.readouterr().err
    assert cli.main([str(tmp_path / "no.bin"), "--lang", "de"]) == 2
    assert "Datei nicht gefunden" in capsys.readouterr().err
    assert core.load_setting("language") is None  # only for that run
    core.use_language("en")
    assert core.line_text(["g1f3"]) == "1.Nf3"
    core.use_language("de")
    assert core.line_text(["g1f3"]) == "1.Sf3"


def test_broken_setting_gives_english():
    core.save_setting("language", "fr")
    core.use_language(None)
    assert i18n.language() == "en"


def test_theme_names(book, monkeypatch):
    seen = []
    monkeypatch.setattr(web, "serve", lambda *args: seen.append(args[2]))
    for name in ("wood", "holz"):
        assert cli.main([str(book.path), "--gui", "--theme", name]) == 0
    assert seen == ["holz", "holz"]


def test_switch_in_interface(book):
    app = BkxApp(book)

    def shown():
        footer = {b.description for bs in app._bindings.key_to_bindings.values() for b in bs}
        moves = app.query_one("#moves", DataTable)
        return (str(app.query_one("#tree", Tree).root.label), str(moves.get_row_at(0)[0]),
                "Search" in footer, "Suchen" in footer)

    async def script(pilot):
        assert shown() == ("Start position", "Nf3", True, False)
        await pilot.press("s")
        options = app.screen.query_one(OptionList)
        options.highlighted = options.get_option_index("lang:de")
        await pilot.press("enter")
        await pilot.pause()
        assert shown() == ("Grundstellung", "Sf3", False, True)
        assert core.load_setting("language") == "de"

    run(app, script)


@pytest.mark.parametrize("language,word,turn", [("en", "Differences", "White to move"),
                                                ("de", "Unterschiede", "Weiß am Zug")])
def test_web(book, language, word, turn):
    core.use_language(language)
    httpd = web.make_server(book, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        info = json.loads(get(url + "/api/info"))
        assert info["lang"] == language and info["text"]["Differences"] == word
        assert json.loads(get(url + "/api/position"))["turn"] == turn
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_every_text_has_german():
    used = set()
    for path in Path(i18n.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr" and node.args:
                used |= {c.value for c in ast.walk(node.args[0])
                         if isinstance(c, ast.Constant) and isinstance(c.value, str)}
    assert used - set(i18n.GERMAN) <= {"EPD", "PGN"}  # names of formats
    fields = lambda text: {f[1] for f in string.Formatter().parse(text) if f[1]}
    assert all(fields(k) == fields(v) for k, v in i18n.GERMAN.items())
