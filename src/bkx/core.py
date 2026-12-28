"""Books, opening names, search and settings. No user interface in here."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import pickle
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path

import chess
import chess.pgn
import chess.polyglot

from . import i18n, names
from .i18n import tr

THEMES = {  # light square, dark square, last move
    "blau": ("#7d98ad", "#4f6b83", "#8a7a2e"),
    "holz": ("#8c7a62", "#66533f", "#4f7a4a"),
    "gruen": ("#8a9b70", "#5b7343", "#a8862c"),
    "grau": ("#909090", "#646464", "#3f74a8"),
}
DEFAULT_THEME = "blau"
THEME_ALIASES = {"blue": "blau", "wood": "holz", "green": "gruen", "gray": "grau"}
_GERMAN = str.maketrans("QRBN", "DTLS")
_ENGLISH = str.maketrans("DTLS", "QRBN")


class BookError(Exception):
    """A file cannot be opened as a book."""


@dataclass
class BookMove:
    move: chess.Move
    percent: float
    weight: int = 0
    games: int = 0
    white: int = 0
    draws: int = 0
    black: int = 0


def key(board: chess.Board) -> str:
    """Identifies a position including transpositions."""
    return board.epd()


# --- notation ----------------------------------------------------------------

START_KEY = key(chess.Board())


def san(board: chess.Board, move: chess.Move) -> str:
    """SAN with the piece letters of the current language."""
    text = board.san(move)
    return text.translate(_GERMAN) if i18n.language() == "de" else text


def line_text(moves, start: chess.Board | None = None) -> str:
    """Numbered move list. Accepts moves or UCI."""
    board = (start or chess.Board()).copy()
    parts = []
    for i, move in enumerate(moves):
        if isinstance(move, str):
            move = chess.Move.from_uci(move)
        text = san(board, move)
        if board.turn == chess.WHITE:
            text = f"{board.fullmove_number}.{text}"
        elif i == 0:
            text = f"{board.fullmove_number}…{text}"
        parts.append(text)
        board.push(move)
    return " ".join(parts)


def parse_line(text: str) -> list[chess.Move] | None:
    """Moves from the initial position, or None if the text is not a line."""
    tokens = re.sub(r"\d+\s*(\.+|…)", " ", text).split()
    board = chess.Board()
    for token in tokens:
        token = token.replace("0-0-0", "O-O-O").replace("0-0", "O-O")
        for candidate in (token, token.translate(_ENGLISH)):
            try:
                board.push_san(candidate)
                break
            except ValueError:
                continue
        else:
            return None
    return list(board.move_stack) or None


def parse_start(text: str) -> chess.Board:
    """A position given as FEN or as a line from the initial position."""
    if "/" in text:
        try:
            return parse_position(text)
        except ValueError as error:
            raise BookError(tr("Invalid FEN: {text}", text=text)) from error
    moves = parse_line(text)
    if moves is None:
        raise BookError(tr("Not a valid line of moves: {text}", text=text))
    board = chess.Board()
    for move in moves:
        board.push(move)
    return board


# --- reading PGN -------------------------------------------------------------

_HEADER = re.compile(r'\[(\w+)\s+"((?:[^"\\]|\\.)*)"\]')
_NOISE = re.compile(r"\{[^}]*\}|;[^\n]*|([()])")
_TOKEN = re.compile(r"[^\s.]+")
_RESULTS = {"1-0", "0-1", "1/2-1/2", "*"}


def pgn_games(path):
    """(headers, move text) of every game, without reading the whole file at once."""
    headers: dict[str, str] = {}
    lines: list[str] = []
    in_comment = False
    with open(path, encoding="utf-8-sig", errors="replace") as handle:
        for line in handle:
            if not in_comment:
                if line.startswith("%"):
                    continue
                if line.startswith("["):
                    match = _HEADER.match(line)
                    if match:
                        if lines:
                            yield headers, "".join(lines)
                            headers, lines = {}, []
                        headers[match[1]] = match[2]
                        continue
                if not line.strip():
                    continue
            lines.append(line)
            if in_comment or "{" in line:
                in_comment = _comment_open(line, in_comment)
    if headers or lines:
        yield headers, "".join(lines)


def _comment_open(line: str, inside: bool) -> bool:
    for char in line:
        if inside:
            inside = char != "}"
        elif char == "{":
            inside = True
        elif char == ";":
            break
    return inside


def mainline_tokens(movetext: str):
    """SAN tokens of the main line: no comments, variations, numbers or NAGs."""
    if "(" in movetext or "{" in movetext or ";" in movetext:
        depth, keep, last = 0, [], 0
        for match in _NOISE.finditer(movetext):
            if not depth:
                keep.append(movetext[last:match.start()])
            last = match.end()
            if match[1] == "(":
                depth += 1
            elif match[1] == ")":
                depth = max(0, depth - 1)
        if not depth:
            keep.append(movetext[last:])
        movetext = " ".join(keep)
    for match in _TOKEN.finditer(movetext):
        token = match[0].rstrip("+#!?-")
        if not token:
            if match[0].startswith("--"):
                yield "--"
            continue
        if token in _RESULTS:
            return
        if token.isdigit() or token.startswith("$"):
            continue
        if token[0] == "0":
            token = token.replace("0", "O")
        yield token


CACHE_FROM = 2_000_000  # bytes; smaller PGN files are read fast enough


def cache_file(path: Path, max_ply: int) -> Path:
    folder = os.environ.get("BKX_CACHE")
    folder = Path(folder) if folder else Path.home() / ".cache" / "bkx"
    info = path.stat()
    what = f"2|{path.resolve()}|{info.st_size}|{info.st_mtime_ns}|{max_ply}"
    return folder / (hashlib.sha1(what.encode()).hexdigest() + ".pickle")


# --- sources -----------------------------------------------------------------

class Source:
    kind = ""

    def __init__(self, path: Path):
        self.path = path

    def moves(self, board: chess.Board) -> list[BookMove]:
        raise NotImplementedError

    def contains(self, board: chess.Board) -> bool:
        return bool(self.moves(board))

    def summary(self) -> str:
        return ""


class PolyglotSource(Source):
    kind = "Polyglot"

    def __init__(self, path: Path, data_path: Path | None = None):
        super().__init__(path)
        self.data_path = data_path or path  # differs for converted books
        size = self.data_path.stat().st_size
        if size % 16:
            raise BookError(tr("{name} is not a Polyglot file (size is not a multiple of 16).", name=path.name))
        self.entries = size // 16
        self.reader = chess.polyglot.open_reader(self.data_path)

    def moves(self, board):
        # minimum_weight=0 keeps entries that carry no weight
        found = list(self.reader.find_all(board, minimum_weight=0))
        total = sum(e.weight for e in found)
        return [BookMove(e.move, 100 * e.weight / total if total else 0, weight=e.weight)
                for e in sorted(found, key=lambda e: -e.weight)]

    def summary(self):
        return tr("{n} entries", n=self.entries)


class PgnSource(Source):
    kind = "PGN"

    def __init__(self, path: Path, max_ply: int = 40, progress=None):
        super().__init__(path)
        self.max_ply = max_ply
        self.games = 0
        self.own_start = 0  # games that do not begin in the initial position
        self.starts: dict[str, str] = {}  # position key -> FEN of those beginnings
        self.table: dict[str, dict[chess.Move, list[int]]] = {}
        # One node per position: (board, {move text: (move, next node)}).
        # A move that was seen before costs two dictionary lookups; only new
        # ones are read by python-chess. That is what makes openings fast.
        cache = cache_file(path, max_ply) if path.stat().st_size >= CACHE_FROM else None
        if cache and self._load(cache):
            return
        nodes: dict[str, tuple] = {}
        for headers, movetext in pgn_games(path):
            self._add(nodes, headers, movetext, max_ply)
            if progress and self.games % 1000 == 0:
                progress(self.games)
        if cache:
            self._save(cache)

    def _load(self, cache: Path) -> bool:
        try:
            with open(cache, "rb") as handle:
                self.games, self.own_start, self.starts, self.table = pickle.load(handle)
            return True
        except Exception:  # no cache or a damaged one: read the PGN again
            self.games, self.own_start, self.starts, self.table = 0, 0, {}, {}
            return False

    def _save(self, cache: Path) -> None:
        try:
            cache.parent.mkdir(parents=True, exist_ok=True)
            part = cache.with_suffix(".part")
            with open(part, "wb") as handle:
                pickle.dump((self.games, self.own_start, self.starts, self.table), handle, pickle.HIGHEST_PROTOCOL)
            part.replace(cache)
        except OSError:
            pass  # the cache is only a shortcut

    def _node(self, nodes, board):
        k = key(board)
        node = nodes.get(k)
        if node is None:
            node = nodes[k] = (board, {}, k)
        return node

    def _add(self, nodes, headers, movetext, max_ply):
        try:
            start = chess.Board(headers["FEN"]) if "FEN" in headers else chess.Board()
        except ValueError:
            return
        self.games += 1
        result = {"1-0": 1, "1/2-1/2": 2, "0-1": 3}.get(headers.get("Result"))
        node = self._node(nodes, start)
        if node[2] != START_KEY:
            self.own_start += 1
            self.starts.setdefault(node[2], start.fen())
        ply = 0
        for token in mainline_tokens(movetext):
            if ply >= max_ply:
                break
            board, children, k = node
            step = children.get(token)
            if step is None:
                try:
                    move = board.parse_san(token)
                except ValueError:
                    break
                if not move:  # null move
                    break
                after = board.copy(stack=False)
                after.push(move)
                step = children[token] = (move, self._node(nodes, after))
            move, node = step
            stats = self.table.setdefault(k, {}).get(move)
            if stats is None:
                stats = self.table[k][move] = [0, 0, 0, 0]
            stats[0] += 1
            if result:
                stats[result] += 1
            ply += 1

    def start_boards(self) -> list[chess.Board]:
        """The initial position and every other position a game begins in."""
        return [chess.Board(), *(chess.Board(fen) for fen in self.starts.values())]

    def moves(self, board):
        found = self.table.get(key(board), {})
        total = sum(s[0] for s in found.values())
        return [BookMove(m, 100 * s[0] / total, games=s[0], white=s[1], draws=s[2], black=s[3])
                for m, s in sorted(found.items(), key=lambda item: -item[1][0])]

    def summary(self):
        return tr("{n} games", n=self.games)


class EpdSource(Source):
    kind = "EPD"

    def __init__(self, path: Path):
        super().__init__(path)
        self.positions: list[chess.Board] = []
        self.skipped = 0
        with open(path, encoding="utf-8-sig", errors="replace") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    board = parse_position(line)
                except ValueError:
                    self.skipped += 1
                    continue
                self.positions.append(board)
        self.keys = {key(b) for b in self.positions}

    def moves(self, board):
        found = []
        child = board.copy(stack=False)
        for move in board.legal_moves:
            child.push(move)
            if key(child) in self.keys:
                found.append(BookMove(move, 0))
            child.pop()
        return found

    def contains(self, board):
        return key(board) in self.keys

    def summary(self):
        text = tr("{n} positions", n=len(self.positions))
        return f"{text}, {tr('{n} lines skipped', n=self.skipped)}" if self.skipped else text


def parse_position(text: str) -> chess.Board:
    """A board from a FEN or EPD line. Raises ValueError."""
    fields = text.split()
    if len(fields) < 4:
        raise ValueError("too few fields")
    counters = fields[4:6] if len(fields) >= 6 and fields[4].isdigit() and fields[5].isdigit() else ["0", "1"]
    board = chess.Board(" ".join(fields[:4] + counters))
    if board.king(chess.WHITE) is None or board.king(chess.BLACK) is None:
        raise ValueError("king missing")
    return board


CONVERTED = (".ctg", ".abk", ".obk")


def _converted(path: Path) -> PolyglotSource:
    """CTG, ABK and OBK books, turned into Polyglot by jja (SPEC 15)."""
    jja = load_setting("jja") or shutil.which("jja")
    if not jja:
        raise BookError(tr("{suffix} books need jja (github.com/silitho/jja/releases).", suffix=path.suffix.lower()))
    folder = tempfile.TemporaryDirectory(prefix="bkx-")
    target = Path(folder.name) / "book.bin"
    try:
        # jja drops CTG moves of weight 0 unless told to keep them
        keep = ["-0"] if path.suffix.lower() == ".ctg" else []
        run = subprocess.run([jja, "edit", *keep, str(path.resolve()), "-o", str(target)],
                             capture_output=True, text=True, errors="replace", timeout=900)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise BookError(tr("Cannot run jja: {error}", error=error)) from error
    if run.returncode or not target.is_file():
        raise BookError(tr("jja cannot read {name}.", name=path.name))
    source = PolyglotSource(path, target)
    source.kind = f"{path.suffix[1:].upper()} via jja"
    source.folder = folder  # removed together with the source
    return source


def open_source(path, max_ply: int = 40, progress=None) -> Source:
    path = Path(path)
    if not path.is_file():
        raise BookError(tr("File not found: {path}", path=path))
    suffix = path.suffix.lower()
    try:
        if suffix == ".bin":
            return PolyglotSource(path)
        if suffix == ".pgn":
            return PgnSource(path, max_ply, progress)
        if suffix == ".epd":
            return EpdSource(path)
        if suffix in CONVERTED:
            return _converted(path)
    except OSError as error:
        raise BookError(tr("Cannot read {name}: {error}", name=path.name, error=error)) from error
    raise BookError(tr("Unknown file type of {name}: expected .bin, .pgn, .epd, .ctg, .abk or .obk.", name=path.name))


# --- opening names -----------------------------------------------------------

@dataclass
class Opening:
    eco: str
    name: str  # in the language of this collection
    moves: list[chess.Move]
    board: chess.Board
    english: str = ""
    german: str = ""


_language_for_this_run: str | None = None
_names_for_this_run: str | None = None


def use_language(language: str | None, names: str | None = None) -> None:
    """Sets the language for this run; None means the saved one, else English.
    names overrides the language of the opening names only."""
    global _language_for_this_run, _names_for_this_run
    _language_for_this_run, _names_for_this_run = language, names
    i18n.set_language(language or load_setting("language") or i18n.DEFAULT)


def load_names() -> str:
    """The language of the opening names."""
    return _names_for_this_run if _names_for_this_run in i18n.LANGUAGES else i18n.language()


class Openings:
    _cache: "dict[str, Openings]" = {}

    def __init__(self, entries: list[Opening]):
        self.entries = entries
        self.by_key = {key(o.board): o for o in entries}

    @classmethod
    def load(cls, language: str | None = None) -> "Openings":
        language = language or load_names()
        if language not in cls._cache:
            if language == "de":
                entries = [replace(o, name=o.german) for o in cls.load("en").entries]
            else:
                entries = cls._read()
            cls._cache[language] = cls(entries)
        return cls._cache[language]

    @staticmethod
    def _read() -> list[Opening]:
        entries = []
        for letter in "abcde":
            text = (Path(__file__).parent / "data" / f"{letter}.tsv").read_text(encoding="utf-8")
            for row in csv.DictReader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE):
                board = chess.Board()
                for token in row["pgn"].split():
                    if not token.endswith("."):
                        board.push_san(token)
                entries.append(Opening(row["eco"], row["name"], list(board.move_stack), board,
                                       row["name"], names.german(row["name"])))
        return entries

    def name(self, board: chess.Board) -> tuple[str, str] | None:
        """ECO and name of the position or of the last named one before it."""
        probe = board.copy()
        while True:
            found = self.by_key.get(key(probe))
            if found:
                return found.eco, found.name
            if not probe.move_stack:
                return None
            probe.pop()


# --- search ------------------------------------------------------------------

@dataclass
class Hit:
    eco: str
    name: str
    moves: list[chess.Move]
    board: chess.Board
    in_book: bool


def search(query: str, source: Source, openings: Openings) -> list[Hit]:
    query = query.strip()
    if not query:
        return []

    def hit(board, moves, eco="", name=""):
        return Hit(eco, name, moves, board, source.contains(board))

    if "/" in query:
        try:
            board = parse_position(query)
        except ValueError:
            return []
        found = openings.by_key.get(key(board))
        return [hit(board, [], found.eco if found else "", found.name if found else "")]

    if re.fullmatch(r"[A-Ea-e]\d\d", query):
        return [hit(o.board, o.moves, o.eco, o.name) for o in openings.entries if o.eco == query.upper()]

    moves = parse_line(query)
    if moves:
        board = chess.Board()
        for move in moves:
            board.push(move)
        eco, name = openings.name(board) or ("", "")
        return [hit(board, moves, eco, name)]

    words = query.casefold().split()
    return [hit(o.board, o.moves, o.eco, o.name) for o in openings.entries
            if any(all(w in text.casefold() for w in words) for text in (o.german, o.english))]


# --- settings ----------------------------------------------------------------

def config_path() -> Path:
    override = os.environ.get("BKX_CONFIG")
    return Path(override) if override else Path.home() / ".config" / "bkx" / "config.json"


def _settings() -> dict:
    try:
        data = json.loads(config_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def load_setting(name: str):
    value = _settings().get(name)
    return value if isinstance(value, str) else None


def save_setting(name: str, value: str) -> None:
    path = config_path()
    data = _settings()
    data[name] = value
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data) + "\n", encoding="utf-8")


def load_theme() -> str:
    theme = load_setting("theme")
    return theme if theme in THEMES else DEFAULT_THEME


def save_theme(theme: str) -> None:
    save_setting("theme", theme)
