"""The graphical view: a read-only web page on this computer (SPEC 16)."""
from __future__ import annotations

import json
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import chess

from . import __version__, analysis, core, i18n
from .i18n import tr

PAGE = Path(__file__).parent / "data" / "web.html"
# the words of the page, in English; the page gets them in the current language
PAGE_TEXT = ("Differences", "Arrows", "Start position", "Back", "Board colour", "Board with the shown position",
             "Search: FEN, ECO, moves or name, then Enter", "Search", "missing", "Move", "Games", "Weight",
             "No moves.", "Comparing …", "After", "{n} differences; positions only in A: {a}, only in B: {b}",
             " (stopped at the position limit)", "Name", "Moves", "in file", "yes", "no", "No hits.",
             "W / D / B")
THEME_NAMES = {"blau": "Blue", "holz": "Wood", "gruen": "Green", "grau": "Gray"}


def position(source: core.Source, openings: core.Openings, moves: str = "", fen: str = "",
             other: core.Source | None = None) -> dict:
    board = core.parse_position(fen) if fen else chess.Board()
    for uci in filter(None, moves.split(",")):
        board.push_uci(uci)
    found = openings.name(board)
    rows = [{"uci": m.move.uci(), "san": core.san(board, m.move), "percent": round(m.percent),
             "weight": m.weight, "games": m.games, "white": m.white, "draws": m.draws, "black": m.black}
            for m in source.moves(board)]
    if other:
        second = {m.move.uci(): m for m in other.moves(board)}
        for row in rows:
            row["b"] = round(second[row["uci"]].percent) if row["uci"] in second else None
        own = {row["uci"] for row in rows}
        rows += [{"uci": uci, "san": core.san(board, m.move), "percent": None, "b": round(m.percent),
                  "weight": 0, "games": 0, "white": 0, "draws": 0, "black": 0}
                 for uci, m in second.items() if uci not in own]
    last = board.peek() if board.move_stack else None
    return {
        "fen": board.fen(),
        "turn": tr("White to move") if board.turn else tr("Black to move"),
        "name": f"{found[1]} ({found[0]})" if found else "",
        "line": core.line_text(board.move_stack, board.root()) if last else "",
        "last": [chess.square_name(last.from_square), chess.square_name(last.to_square)] if last else [],
        "moves": rows,
    }


def differences(a: core.Source, b: core.Source, depth: int = analysis.DEPTH) -> dict:
    result = analysis.compare(a, b, depth)
    share = lambda value: None if value is None else round(value)
    return {
        "onlyA": result.only_a, "onlyB": result.only_b, "truncated": result.truncated,
        "total": len(result.differences),
        "rows": [{"line": analysis.line_to(d.board), "san": core.san(d.board, d.move),
                  "a": share(d.a), "b": share(d.b), "moves": [m.uci() for m in d.board.move_stack]}
                 for d in result.differences[:2000]],
    }


def make_server(source: core.Source, port: int, theme: str | None = None,
                other: core.Source | None = None, depth: int = analysis.DEPTH) -> ThreadingHTTPServer:
    openings = core.Openings.load()
    info = {"version": __version__, "file": source.path.name, "kind": source.kind, "summary": source.summary(), "kindName": tr(source.kind),
            "theme": theme or core.load_theme(), "themes": core.THEMES,
            "other": other.path.name if other else "",
            "lang": i18n.language(), "themeNames": {key: tr(name) for key, name in THEME_NAMES.items()},
            "text": {text: tr(text) for text in PAGE_TEXT}}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, body, kind="application/json"):
            data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            port_number = self.server.server_address[1]
            # a foreign page could point its own name at 127.0.0.1
            if self.headers.get("Host") not in (f"127.0.0.1:{port_number}", f"localhost:{port_number}"):
                return self.send(403, {"error": "host"})
            url = urlsplit(self.path)
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            try:
                if url.path == "/":
                    return self.send(200, PAGE.read_text(encoding="utf-8"), "text/html")
                if url.path == "/api/info":
                    return self.send(200, info)
                if url.path == "/api/position":
                    return self.send(200, position(source, openings, query.get("moves", ""),
                                                   query.get("fen", ""), other))
                if url.path == "/api/compare" and other:
                    return self.send(200, differences(source, other, depth))
                if url.path == "/api/search":
                    hits = core.search(query.get("q", ""), source, openings)[:200]
                    return self.send(200, [
                        {"eco": h.eco, "name": h.name, "line": core.line_text(h.moves), "inBook": h.in_book,
                         "moves": [m.uci() for m in h.moves], "fen": h.board.fen()} for h in hits])
            except ValueError as error:
                return self.send(400, {"error": str(error)})
            return self.send(404, {"error": "not found"})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def check_port(port: int) -> None:
    """macOS lets us bind 127.0.0.1 although a program listens on all addresses,
    and we would then answer in its place. So ask whether somebody answers."""
    if not port:
        return
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1)
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            raise core.BookError(tr("Port {port} is already in use. Choose another one with --port.", port=port))


def serve(source: core.Source, port: int, theme: str | None = None, window: bool = False,
          other: core.Source | None = None, depth: int = analysis.DEPTH) -> None:
    check_port(port)
    webview = None
    if window:
        try:
            import webview
        except ImportError as error:
            raise core.BookError(tr('--window needs pywebview: pip install "bkx[window]"')) from error
    try:
        httpd = make_server(source, port, theme, other, depth)
    except OSError as error:
        raise core.BookError(tr("Port {port} is not free: {error}", port=port, error=error)) from error
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    with httpd:
        if webview:
            import threading

            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            webview.create_window(f"BookXP {__version__}", url, width=1000, height=760)
            webview.start()
            httpd.shutdown()
        else:
            print(tr("BookXP is running at {url} (stop with Ctrl+C)", url=url))
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print()
