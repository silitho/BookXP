"""Old book against new book in an SPRT match run by BenchLab (SPEC 17).

BookXP only prepares and starts the match; playing and judging is BenchLab's job.
The engine must know the UCI options OwnBook and MainBookFile (SiCE does).
"""
from __future__ import annotations

import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import chess

from . import core, tools
from .i18n import tr

SERIOUS = ("not sorted", "duplicate")  # the engine would not find or weigh moves as meant


def _script(folder: str | None) -> Path:
    folder = folder or core.load_setting("benchlab") or str(Path.home() / "benchlab")
    script = Path(folder).expanduser() / "sprt" / "sprt.py"
    if not script.is_file():
        raise core.BookError(tr("BenchLab not found ({script}). Give it with --benchlab FOLDER.", script=script))
    return script


def _openings(new: Path) -> Path:
    """The only start position: both books are used from the first move on."""
    path = new.with_name(new.stem + "-start.epd")
    text = chess.Board().epd() + "\n"
    if not path.exists():
        path.write_text(text, encoding="utf-8")
    elif path.read_text(encoding="utf-8") != text:
        raise core.BookError(tr("The file already exists: {path}", path=path))
    return path


def command(old: Path, new: Path, engine: str, script: Path, openings: Path, python: str) -> list[str]:
    def options(side, book):
        return [f"--{side}-option", "OwnBook=true", f"--{side}-option", f"MainBookFile={book.resolve()}"]

    return [python, str(script), "start", "--new", engine, "--base", engine,
            *options("new", new), *options("base", old),
            "--openings", str(openings.resolve()), "--name", f"book-{new.stem}",
            "--title", tr("Book {new} against {old}", new=new.name, old=old.name)]


def sprt(old: core.Source, new: core.Source, engine: str | None, benchlab: str | None, run: bool) -> int:
    """Checks both books, then prints the BenchLab command and, if asked, runs it."""
    for book in (old, new):
        if type(book) is not core.PolyglotSource or book.data_path != book.path:
            raise core.BookError(tr("An SPRT needs two .bin books."))
        found = [f.kind for f in tools.check(book)]
        if any(kind in found for kind in SERIOUS):
            raise core.BookError(tr("{name} is faulty, clean it first (--clean).", name=book.path.name))
        print(tr("{name}: {entries} entries, {findings} findings",
                 name=book.path.name, entries=book.entries, findings=len(found)))
    engine = engine or core.load_setting("engine") or shutil.which("sice")
    if not engine or not Path(engine).is_file():
        raise core.BookError(tr("No engine. Give one with --engine PATH."))
    script = _script(benchlab)
    # the single file of BookXP has no Python that could run BenchLab
    python = shutil.which("python3") if getattr(sys, "frozen", False) else sys.executable
    if not python:
        raise core.BookError(tr("BenchLab needs python3 on the search path."))
    line = command(old.path, new.path, str(Path(engine).resolve()), script, _openings(new.path), python)
    print(shlex.join(line))
    if not run:
        print(tr("Start it with --start, from the folder in which BenchLab should keep the runs."))
        return 0
    return subprocess.run(line).returncode
