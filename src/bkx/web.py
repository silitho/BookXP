"""The graphical view: a web page on this computer that changes no file (SPEC 16)."""
from __future__ import annotations

import json
import secrets
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import chess

from . import __version__, analysis, core, engine, i18n
from .i18n import tr

PAGE = Path(__file__).parent / "data" / "web.html"
# the words of the page, in English; the page gets them in the current language
# the help of the page, one line each
HELP = (
    'Click a move in the table to play it. Arrows on the board show the book moves; the wider, the more often.',
    'Tree: ▸ opens the book moves below a move; a click on a move jumps there.',
    'Below the board: go to the beginning, back or forward, flip the board.',
    'Type a move below the board and press Enter to play it.',
    'Known variations: named openings from this position. A click shows the line.',
    'Search: FEN, ECO code, line of moves or opening name. Click a hit to jump there.',
    'Engine: rates the moves of the shown position, the best one also below the board; ? marks a weak move.',
    'Practise: play the line yourself, the book answers. An empty input shows the book moves.',
    'Arrows, language (EN, DE) and board colour: switch the arrows off, choose language and colour.',
    'Differences: with two books (--compare), the moves in which they differ.',
    'Without a mouse: Tab and Shift+Tab move, Enter chooses, Space switches the arrows, Esc closes, ? opens this help.',
)
PAGE_TEXT = HELP + ("Differences", "Start", "Forward", "Flip", "Known variations", "Best book move: {move}", "Press Engine to rate the position.", "Your move, then Enter (e.g. Nf3)", "There is no such move here.", "Position", "Tree", "Arrows", "Start position", "Back", "Board colour", "Board with the shown position", "Flip board", "Help", "Close", "No connection to BookXP. Is it still running? Then reload the page.",
             "Search: FEN, ECO, moves or name, then Enter", "Search", "missing", "Move", "Games", "Weight",
             "No moves.", "Comparing …", "After", "{n} differences; positions only in A: {a}, only in B: {b}",
             " (stopped at the position limit)", "Name", "Moves", "in file", "yes", "no", "No hits.",
             "W / D / B", "Engine", "Practise", "End practice", "The engine is thinking …",
             "Your move, then Enter (empty: show the book moves)")
MOVETIME = 0.2  # seconds per move; the page shows each rating at once
DRILLS = 20  # practice runs kept at once, one per open page
THEME_NAMES = {"blau": "Blue", "holz": "Wood", "gruen": "Green", "grau": "Gray"}


def board_at(moves: str = "", fen: str = "") -> chess.Board:
    board = core.parse_position(fen) if fen else chess.Board()
    for uci in filter(None, moves.split(",")):
        board.push_uci(uci)
    return board


def view(board: chess.Board, openings: core.Openings) -> dict:
    found = openings.name(board)
    last = board.peek() if board.move_stack else None
    return {
        "fen": board.fen(),
        "turn": tr("White to move") if board.turn else tr("Black to move"),
        "name": f"{found[1]} ({found[0]})" if found else "",
        "line": core.line_text(board.move_stack, board.root()) if last else "",
        "last": [chess.square_name(last.from_square), chess.square_name(last.to_square)] if last else [],
    }


def position(source: core.Source, openings: core.Openings, moves: str = "", fen: str = "",
             other: core.Source | None = None) -> dict:
    board = board_at(moves, fen)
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
    return view(board, openings) | {"moves": rows, "variations": variations(board, openings, source)}


def variations(board: chess.Board, openings: core.Openings, source: core.Source, limit: int = 6) -> list[dict]:
    """Named openings that go on from the moves on the board, the book's next moves first."""
    played = board.move_stack
    if board.root() != chess.Board():
        return []
    families: dict[str, core.Opening] = {}
    for entry in openings.entries:
        if len(entry.moves) > len(played) and entry.moves[:len(played)] == played:
            family = entry.name.split(":")[0].split(",")[0]
            if family not in families or len(entry.moves) < len(families[family].moves):
                families[family] = entry
    order = [m.move for m in source.moves(board)]
    rank = lambda o: (order.index(o.moves[len(played)]) if o.moves[len(played)] in order else len(order), len(o.moves), o.eco)
    # in turns over the next moves, so that one move does not fill the whole list
    turn, ranked = {}, []
    for entry in sorted(families.values(), key=rank):
        nth = turn[entry.moves[len(played)]] = turn.get(entry.moves[len(played)], -1) + 1
        ranked.append((nth, rank(entry), entry))
    return [{"eco": o.eco, "name": o.name, "line": core.line_text(o.moves[len(played):], board),
             "moves": [m.uci() for m in o.moves]} for _, _, o in sorted(ranked, key=lambda r: r[:2])[:limit]]


def book_moves(source: core.Source, board: chess.Board) -> list[chess.Move]:
    moves = [m.move for m in source.moves(board)]
    if not moves:
        raise core.BookError(tr("The book has no move here."))
    return moves


def rate(source: core.Source, board: chess.Board, command: list[str] | None, movetime: float):
    """Yields all ratings so far, once after each move."""
    moves = book_moves(source, board)
    with engine.Engine(command or engine.command(None), movetime) as running:
        for ratings in running.stream(board, moves):
            yield {"ratings": {m.uci(): {"text": r.text, "weak": r.weak} for m, r in ratings.items()}}


def answer(drill: engine.Drill, text: str) -> str:
    """One input while practising, and what to say about it."""
    if not text:
        return tr("In the book: {moves}", moves=", ".join(drill.expected()))
    result = drill.try_move(text)
    if result == engine.NOT_IN_BOOK:
        return tr("Not in the book, try again.")
    if result != engine.RIGHT:
        return tr("There is no such move here.")
    message = tr("Right.")
    if drill.reply:
        message += " " + tr("Reply: {move}.", move=drill.reply)
    if drill.done:
        message += "  " + tr("End of the book: {right} of {asked} at the first try.",
                             right=drill.first_try, asked=drill.asked)
    return message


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
                other: core.Source | None = None, depth: int = analysis.DEPTH,
                engine_command: list[str] | None = None, movetime: float = MOVETIME) -> ThreadingHTTPServer:
    drills: dict[str, engine.Drill] = {}
    drilling, rating = threading.Lock(), threading.Lock()  # one engine at a time
    def texts() -> tuple[core.Openings, dict]:
        """Everything on the page that depends on the language."""
        openings = core.Openings.load()
        return openings, {"version": __version__, "file": source.path.name, "kind": source.kind, "summary": source.summary(), "kindName": tr(source.kind),
                "theme": theme or core.load_theme(), "themes": core.THEMES,
                "other": other.path.name if other else "", "help": HELP, "languages": i18n.LANGUAGES,
                "lang": i18n.language(), "themeNames": {key: tr(name) for key, name in THEME_NAMES.items()},
                "text": {text: tr(text) for text in PAGE_TEXT}}

    openings, info = texts()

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

        def stream(self, first, rest):
            """One JSON line per result, as they come; the end of the answer closes it."""
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(json.dumps(first).encode() + b"\n")
                try:
                    for result in rest:
                        self.wfile.write(json.dumps(result).encode() + b"\n")
                except core.BookError as error:
                    self.wfile.write(json.dumps({"error": str(error)}).encode() + b"\n")
            except ConnectionError:
                pass  # the page has moved on

        def do_GET(self):
            nonlocal openings, info
            port_number = self.server.server_address[1]
            # a foreign page could point its own name at 127.0.0.1
            if self.headers.get("Host") not in (f"127.0.0.1:{port_number}", f"localhost:{port_number}"):
                return self.send(403, {"error": "host"})
            # nor may it load this address and keep the engine busy
            if self.headers.get("Sec-Fetch-Site") not in (None, "same-origin", "none"):
                return self.send(403, {"error": "site"})
            url = urlsplit(self.path)
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            try:
                if url.path == "/":
                    return self.send(200, PAGE.read_text(encoding="utf-8"), "text/html")
                if url.path == "/api/info":
                    return self.send(200, info)
                if url.path == "/api/language":
                    language = query.get("lang", "")
                    if language not in i18n.LANGUAGES:
                        return self.send(400, {"error": "language"})
                    core.use_language(language)
                    openings, info = texts()
                    try:
                        core.save_setting("language", language)
                    except OSError as error:
                        return self.send(200, info | {"notSaved": tr("Not saved: {error}", error=error)})
                    return self.send(200, info)
                if url.path == "/api/position":
                    return self.send(200, position(source, openings, query.get("moves", ""),
                                                   query.get("fen", ""), other))
                if url.path == "/api/move":
                    board = board_at(query.get("moves", ""), query.get("fen", ""))
                    move = engine.read_move(board, query.get("q", "").strip())
                    if not move:
                        return self.send(400, {"error": tr("There is no such move here.")})
                    return self.send(200, {"uci": move.uci()})
                if url.path == "/api/rate":
                    board = board_at(query.get("moves", ""), query.get("fen", ""))
                    with rating:
                        results = rate(source, board, engine_command, movetime)
                        try:  # what fails at the start still gets its status code
                            return self.stream(next(results), results)
                        finally:
                            results.close()  # stops the engine
                if url.path == "/api/drill/start":
                    board = board_at(query.get("moves", ""), query.get("fen", ""))
                    book_moves(source, board)
                    with drilling:
                        while len(drills) >= DRILLS:
                            del drills[next(iter(drills))]
                        key = secrets.token_hex(8)
                        drills[key] = engine.Drill(source, board)
                    return self.send(200, view(board, openings)
                                     | {"id": key, "message": tr("Your move."), "done": False})
                if url.path == "/api/drill":
                    with drilling:
                        drill = drills.get(query.get("id", ""))
                        if not drill:
                            return self.send(400, {"error": "drill"})
                        message = answer(drill, query.get("q", "").strip())
                        return self.send(200, view(drill.board, openings)
                                         | {"id": query["id"], "message": message, "done": drill.done})
                if url.path == "/api/compare" and other:
                    return self.send(200, differences(source, other, depth))
                if url.path == "/api/search":
                    hits = core.search(query.get("q", ""), source, openings)[:200]
                    return self.send(200, [
                        {"eco": h.eco, "name": h.name, "line": core.line_text(h.moves), "inBook": h.in_book,
                         "moves": [m.uci() for m in h.moves], "fen": h.board.fen()} for h in hits])
            except (ValueError, core.BookError) as error:
                return self.send(400, {"error": str(error)})
            except Exception as error:  # otherwise the browser only says "load failed"
                what = f"{type(error).__name__} {error}".strip()
                return self.send(500, {"error": tr("Something went wrong: {error}", error=what)})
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
          other: core.Source | None = None, depth: int = analysis.DEPTH,
          engine_command: list[str] | None = None, movetime: float = MOVETIME) -> None:
    check_port(port)
    webview = None
    if window:
        try:
            import webview
        except ImportError as error:
            raise core.BookError(tr('--window needs pywebview: pip install "bkx[window]"')) from error
    try:
        httpd = make_server(source, port, theme, other, depth, engine_command, movetime)
    except OSError as error:
        raise core.BookError(tr("Port {port} is not free: {error}", port=port, error=error)) from error
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    with httpd:
        if webview:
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
