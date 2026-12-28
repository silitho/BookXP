"""The graphical view: a read-only web page on this computer (SPEC 16)."""
from __future__ import annotations

import json
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import chess

from . import core

PAGE = Path(__file__).parent / "data" / "web.html"


def position(source: core.Source, openings: core.Openings, moves: str = "", fen: str = "") -> dict:
    board = core.parse_position(fen) if fen else chess.Board()
    for uci in filter(None, moves.split(",")):
        board.push_uci(uci)
    found = openings.name(board)
    rows = [{"uci": m.move.uci(), "san": core.german_san(board, m.move), "percent": round(m.percent),
             "weight": m.weight, "games": m.games, "white": m.white, "draws": m.draws, "black": m.black}
            for m in source.moves(board)]
    last = board.peek() if board.move_stack else None
    return {
        "fen": board.fen(),
        "turn": "Weiß" if board.turn else "Schwarz",
        "name": f"{found[1]} ({found[0]})" if found else "",
        "line": core.line_text(board.move_stack, board.root()) if last else "",
        "last": [chess.square_name(last.from_square), chess.square_name(last.to_square)] if last else [],
        "moves": rows,
    }


def make_server(source: core.Source, port: int, theme: str | None = None) -> ThreadingHTTPServer:
    openings = core.Openings.load()
    info = {"file": source.path.name, "kind": source.kind, "summary": source.summary(),
            "theme": theme or core.load_theme(), "themes": core.THEMES}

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
                    return self.send(200, position(source, openings, query.get("moves", ""), query.get("fen", "")))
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
            raise core.BookError(f"Port {port} ist schon belegt. Mit --port einen anderen wählen.")


def serve(source: core.Source, port: int, theme: str | None = None, window: bool = False) -> None:
    check_port(port)
    webview = None
    if window:
        try:
            import webview
        except ImportError as error:
            raise core.BookError('Für --window fehlt pywebview: pip install "bkx[window]"') from error
    try:
        httpd = make_server(source, port, theme)
    except OSError as error:
        raise core.BookError(f"Port {port} ist nicht frei: {error}") from error
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    with httpd:
        if webview:
            import threading

            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            webview.create_window("BookXP", url, width=1000, height=760)
            webview.start()
            httpd.shutdown()
        else:
            print(f"BookXP läuft unter {url} (Ende mit Strg+C)")
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print()
