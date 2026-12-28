"""SPEC 15 and 16."""
import json
import os
import re
import socket
import stat
import sys
import threading
import urllib.error
import urllib.request

import chess
import pytest

from bkx import cli, core, tools, web
from test_core import after, make_bin


@pytest.fixture(autouse=True)
def config(tmp_path, monkeypatch):
    monkeypatch.setenv("BKX_CONFIG", str(tmp_path / "config.json"))


@pytest.fixture()
def fake_jja(tmp_path):
    """Stands in for jja: copies a prepared Polyglot book to the output."""
    book = make_bin(tmp_path / "prepared.bin", [(chess.Board(), "e2e4", 7)])
    script = tmp_path / "jja"
    script.write_text(f"""#!{sys.executable}
import shutil, sys
args = [a for a in sys.argv[1:] if a != "-0"]
with open({str(tmp_path / "calls")!r}, "a") as log:
    log.write(" ".join(sys.argv[1:]) + "\\n")
sys.argv[1:] = args
if "broken" in sys.argv[2]:
    sys.exit("jja: cannot read")
assert sys.argv[1] == "edit" and sys.argv[3] == "-o"
shutil.copy({str(book)!r}, sys.argv[4])
""")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    core.save_setting("jja", str(script))
    return script


@pytest.mark.parametrize("suffix", ["abk", "ctg", "obk", "CTG"])
def test_converted_books(tmp_path, fake_jja, suffix):
    path = tmp_path / f"x.{suffix}"
    path.write_bytes(b"original")
    source = core.open_source(path)
    assert [m.weight for m in source.moves(chess.Board())] == [7]
    assert source.path == path and path.read_bytes() == b"original"
    assert tools.check(source) == []
    out = tmp_path / "out.bin"
    tools.clean(source, out)
    assert out.stat().st_size == 16


@pytest.mark.parametrize("suffix, keeps", [("ctg", True), ("CTG", True), ("abk", False), ("obk", False)])
def test_ctg_keeps_weightless_moves(tmp_path, fake_jja, suffix, keeps):
    path = tmp_path / f"x.{suffix}"
    path.write_bytes(b"original")
    core.open_source(path)
    assert ("-0" in (tmp_path / "calls").read_text().split()) is keeps


def test_conversion_errors(tmp_path, fake_jja, capsys, monkeypatch):
    (tmp_path / "broken.abk").write_bytes(b"x")
    assert cli.main([str(tmp_path / "broken.abk"), "--stats", "--print"]) == 2
    assert capsys.readouterr().err.count("\n") == 1
    core.save_setting("jja", str(tmp_path / "missing"))
    with pytest.raises(core.BookError):
        core.open_source(tmp_path / "broken.abk")


@pytest.fixture()
def server(tmp_path):
    source = core.open_source(make_bin(tmp_path / "a.bin", [
        (chess.Board(), "e2e4", 3), (chess.Board(), "d2d4", 1), (after("e4"), "c7c5", 1)]))
    httpd = web.make_server(source, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def get(url, **headers):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers)) as response:
        return response.read().decode()


def test_web(server):
    assert "<svg" in get(server + "/") or "viewBox" in get(server + "/")
    start = json.loads(get(server + "/api/position"))
    assert [(m["san"], m["percent"]) for m in start["moves"]] == [("e4", 75), ("d4", 25)]
    reply = json.loads(get(server + "/api/position?moves=e2e4"))
    assert reply["line"] == "1.e4" and reply["last"] == ["e2", "e4"] and reply["moves"][0]["uci"] == "c7c5"
    assert reply["name"].endswith("(B00)")
    hits = json.loads(get(server + "/api/search?q=C60"))
    assert hits and hits[0]["moves"][0] == "e2e4"
    jumped = json.loads(get(server + "/api/position?fen=" + urllib.request.quote(after("e4").fen())))
    assert jumped["moves"][0]["uci"] == "c7c5"


def test_web_coordinates(server):
    page = get(server + "/")
    for name, labels in (("ranks", "87654321"), ("files", "abcdefgh")):
        content = re.search(rf'<div id="{name}"[^>]*>(.*?)</div>', page, re.S).group(1)
        assert re.sub(r"<[^>]*>|\s", "", content) == labels


@pytest.mark.parametrize("path,code", [("/api/position?moves=zz", 400), ("/api/position?fen=x", 400), ("/nope", 404)])
def test_web_errors(server, path, code):
    with pytest.raises(urllib.error.HTTPError) as error:
        get(server + path)
    assert error.value.code == code


def test_web_rejects_foreign_host(server):
    with pytest.raises(urllib.error.HTTPError) as error:
        get(server + "/api/position", Host="evil.example")
    assert error.value.code == 403


@pytest.mark.parametrize("option", ["--gui", "--window", "--web"])
@pytest.mark.parametrize("address", ["127.0.0.1", "0.0.0.0"])
def test_port_in_use(tmp_path, capsys, monkeypatch, option, address):
    def started(*args, **kwargs):
        raise AssertionError("must not start")
    monkeypatch.setattr(web, "make_server", started)
    monkeypatch.setattr("textual_serve.server.Server.serve", started)
    book = make_bin(tmp_path / "a.bin", [(chess.Board(), "e2e4", 1)])
    with socket.create_server((address, 0)) as other:
        port = other.getsockname()[1]
        assert cli.main([str(book), option, "--port", str(port)]) == 2
    error = capsys.readouterr().err
    assert str(port) in error and error.count("\n") == 1


def test_web_tree(server):
    """SPEC 16: the tree and its line in the help; a node reads its moves from the book."""
    page = get(server + "/")
    assert 'id="tree"' in page
    info = json.loads(get(server + "/api/info"))
    assert "Tree" in info["text"] and any(line.startswith("Tree:") for line in info["help"])
    below = json.loads(get(server + "/api/position?moves=e2e4"))
    assert below["fen"].split()[1::4] == ["b", "1"]


def test_web_frames(server):
    """SPEC 16: three frames with headings."""
    page = get(server + "/")
    assert all(f'id="{name}"' in page for name in ("boardtitle", "treetitle", "movestitle"))
    text = json.loads(get(server + "/api/info"))["text"]
    assert {"Position", "Tree", "Moves", "Practise"} <= set(text)
