"""Command line."""
from __future__ import annotations

import argparse
import contextlib
import os
import shlex
import sys

from . import __version__, analysis, core, engine, i18n, match, tools, web
from .i18n import tr


@contextlib.contextmanager
def argparse_words():
    """argparse looks its own words up in gettext; we answer from our table."""
    original = argparse._, argparse.ngettext
    argparse._ = tr
    argparse.ngettext = lambda one, many, n: tr(one if n == 1 else many)
    try:
        yield
    finally:
        argparse._, argparse.ngettext = original


def main(argv: list[str] | None = None) -> int:
    # the language comes first: the help and the messages depend on it
    early = argparse.ArgumentParser(add_help=False)
    early.add_argument("--lang", nargs="?")
    early.add_argument("--names", nargs="?")
    first = early.parse_known_args(argv)[0]
    core.use_language(first.lang if first.lang in i18n.LANGUAGES else None, first.names)
    with argparse_words():
        args = arguments(argv)
    return run(args, argv)


def arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="bkx", description=tr("Browse chess opening books in the terminal."),
                                     add_help=False)
    parser._positionals.title = tr("positional arguments")
    parser._optionals.title = tr("options")
    parser.add_argument("-h", "--help", action="help", help=tr("show this help and exit"))
    parser.add_argument("file", metavar=tr("file"),
                        help=tr("book or positions: .bin, .pgn, .epd (with jja: .ctg, .abk, .obk)"))
    parser.add_argument("--lang", choices=i18n.LANGUAGES, help=tr("language for this run (default: saved setting, else English)"))
    parser.add_argument("--names", choices=i18n.LANGUAGES, help=tr("language of the opening names only, for this run"))
    parser.add_argument("--theme", type=lambda name: core.THEME_ALIASES.get(name, name), choices=core.THEMES,
                        metavar="{%s}" % ",".join(core.THEME_ALIASES), help=tr("board colour for this run"))
    parser.add_argument("--ply", type=int, default=40, help=tr("depth when reading PGN (default 40)"))
    parser.add_argument("--compare", metavar=tr("BOOK"), help=tr("compare with a second book"))
    parser.add_argument("--gaps", metavar="PGN", help=tr("find gaps against games"))
    parser.add_argument("--stats", action="store_true", help=tr("statistics"))
    parser.add_argument("--depth", type=int, default=analysis.DEPTH, help=tr("depth of the evaluation in plies"))
    parser.add_argument("--min-games", type=int, help=tr("smallest number of games for a gap (5) or --versus (2)"))
    parser.add_argument("--versus", nargs="?", const="new", metavar="NAME",
                        help=tr("openings where this engine (default: new) scores strikingly"))
    parser.add_argument("--sprt", metavar=tr("NEW.bin"), help=tr("SPRT in BenchLab: NEW.bin against the opened book"))
    parser.add_argument("--benchlab", metavar=tr("FOLDER"), help=tr("folder of BenchLab (else setting, ~/benchlab)"))
    parser.add_argument("--start", action="store_true", dest="run_sprt", help=tr("also start the SPRT"))
    parser.add_argument("--check", action="store_true", help=tr("check for faults"))
    parser.add_argument("--clean", metavar=tr("NEW"), help=tr("write a cleaned copy"))
    parser.add_argument("--export", metavar=tr("NEW"), help=tr("write the tree as .bin, .pgn or .epd"))
    parser.add_argument("--from", metavar=tr("MOVES|FEN"), dest="start_from", help=tr("export from this position"))
    parser.add_argument("--min-share", type=float, default=0, help=tr("do not export moves below this share (%%)"))
    parser.add_argument("--merge", metavar=tr("BOOK"), help=tr("second .bin book to add for --export"))
    parser.add_argument("--engine", metavar=tr("PATH"), help=tr("UCI engine for rating"))
    parser.add_argument("--movetime", type=float, help=tr("seconds per move for the engine (default 0.5, graphical view 0.2)"))
    parser.add_argument("--eval", action="store_true", dest="evaluate", help=tr("find weak book moves"))
    parser.add_argument("--positions", type=int, default=100, help=tr("positions for --eval"))
    parser.add_argument("--tune", metavar="PGN", help=tr("adjust weights from games, with --export"))
    parser.add_argument("--print", action="store_true", dest="plain", help=tr("print as text"))
    parser.add_argument("--web", action="store_true", help=tr("show in the browser (textual-serve)"))
    parser.add_argument("--gui", action="store_true", help=tr("graphical view in the browser"))
    parser.add_argument("--window", action="store_true", help=tr("graphical view in its own window"))
    parser.add_argument("--port", type=int, default=8000, help=tr("port for --web and --gui"))
    parser.add_argument("--version", action="version", version=f"BookXP {__version__}",
                        help=tr("show the version and exit"))
    args = parser.parse_args(argv)
    if args.plain and not (args.compare or args.gaps or args.stats or args.check or args.evaluate or args.versus):
        parser.error(tr("--print needs --compare, --gaps, --stats, --versus, --check or --eval"))
    if (args.run_sprt or args.benchlab) and not args.sprt:
        parser.error(tr("--start and --benchlab need --sprt"))
    if (args.merge or args.tune) and not args.export:
        parser.error(tr("--merge and --tune need --export"))
    return args


def run(args: argparse.Namespace, argv: list[str] | None) -> int:
    try:
        if args.web:
            return serve(args, argv if argv is not None else sys.argv[1:])
        source = core.open_source(args.file, max_ply=args.ply, progress=progress)
        if args.sprt:
            other = core.open_source(args.sprt)
            return match.sprt(source, other, args.engine, args.benchlab, args.run_sprt)
        if args.clean:
            print(tools.clean(source, args.clean))
            return 0
        if args.export:
            if args.tune:
                games = core.open_source(args.tune, max_ply=args.ply, progress=progress)
                print(tools.tune(source, games, args.export))
            elif args.merge:
                print(tools.merge(source, core.open_source(args.merge), args.export))
            else:
                start = core.parse_start(args.start_from) if args.start_from else None
                print(tools.export(source, args.export, start, args.depth, args.min_share))
            return 0
        if args.gui or args.window:
            other = core.open_source(args.compare, max_ply=args.ply) if args.compare else None
            web.serve(source, args.port, args.theme, args.window, other, args.depth,
                      [args.engine] if args.engine else None, args.movetime or web.MOVETIME)
            return 0
        other = core.open_source(args.compare, max_ply=args.ply) if args.compare else None
        report = None
        if args.gaps:
            games = core.open_source(args.gaps, max_ply=max(args.ply, args.depth), progress=progress)
            report = analysis.gaps_report(source, games, args.min_games or 5, args.depth)
        elif other:
            report = analysis.compare_report(source, other, args.depth)
        elif args.versus:
            report = analysis.versus_report(source, args.versus, args.min_games or analysis.VERSUS_GAMES)
        elif args.stats:
            report = analysis.stats_report(source, args.depth)
        elif args.check:
            report = tools.check_report(source)
        elif args.evaluate:
            report = engine.eval_report(source, engine.command(args.engine), args.movetime or 0.5, args.positions)
    except core.BookError as error:
        print(f"bkx: {error}", file=sys.stderr)
        return 2
    if sys.stderr.isatty():
        print("\r\033[K", end="", file=sys.stderr)
    if args.plain:
        try:
            print(report.title)
            for row in [report.columns, *report.rows]:
                print("\t".join(row))
            sys.stdout.flush()
        except BrokenPipeError:  # e.g. piped into head
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    from . import pictures
    from .app import BkxApp

    BkxApp(source, args.theme, other=other, report=report, images=pictures.load(), movetime=args.movetime or 0.5,
           engine_command=[args.engine] if args.engine else None).run()
    return 0


def progress(games: int) -> None:
    if sys.stderr.isatty():
        print("\r" + tr("{n} games read …", n=games), end="", file=sys.stderr, flush=True)


def serve(args, argv) -> int:
    core.open_source(args.file, max_ply=1)  # report bad files before starting
    web.check_port(args.port)
    try:
        from textual_serve.server import Server
    except ImportError:
        print("bkx: " + tr('--web needs textual-serve: pip install "bkx[web]"'), file=sys.stderr)
        return 2
    rest, skip = [], False
    for arg in argv:  # pass everything on except the web options
        if skip or arg == "--web" or arg.startswith("--port="):
            skip = False
        elif arg == "--port":
            skip = True
        else:
            rest.append(arg)
    module = [] if getattr(sys, "frozen", False) else ["-m", "bkx"]
    command = [sys.executable, *module, *rest]
    Server(shlex.join(command), host="127.0.0.1", port=args.port, title=f"BookXP {__version__}").serve()
    return 0
