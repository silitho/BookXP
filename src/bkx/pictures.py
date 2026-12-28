"""Figures as pictures, in terminals that can show them (SPEC 5).

The drawn figures of the other terminals are in app.py."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import chess

from . import core

PIECES = Path(__file__).parent / "data" / "pieces"  # made by tools/make_pieces.py


def capable(environment=None) -> bool:
    """iTerm2, Ghostty and kitty. Apple's Terminal cannot show pictures."""
    env = os.environ if environment is None else environment
    return (env.get("TERM_PROGRAM") in ("iTerm.app", "ghostty")
            or env.get("TERM") in ("xterm-kitty", "xterm-ghostty"))


def load():
    """(widget class, cell size in pixels) or None. Asks the terminal, so call it
    before the interface takes over the keyboard."""
    if not (capable() and sys.__stdout__ and sys.__stdout__.isatty()):
        return None
    try:
        from textual_image import renderable
        from textual_image._terminal import get_cell_size
        from textual_image.widget import Image
    except (ImportError, OSError):
        return None  # Python before 3.12, or not installed
    if renderable.Image not in (renderable.SixelImage, renderable.TGPImage):
        return None
    cell = get_cell_size()
    return Image, (cell.width, cell.height)


def board_image(board: chess.Board, theme: str, flipped: bool, side: int):
    """The board without coordinates as a picture of side x side pixels."""
    from PIL import Image, ImageDraw

    light, dark, last = core.THEMES[theme]
    marked = {board.peek().from_square, board.peek().to_square} if board.move_stack else set()
    picture = Image.new("RGB", (side, side))
    draw = ImageDraw.Draw(picture)
    edge = [round(i * side / 8) for i in range(9)]
    figures = {}
    for square in chess.SQUARES:
        file, rank = chess.square_file(square), chess.square_rank(square)
        x, y = (7 - file, rank) if flipped else (file, 7 - rank)
        back = last if square in marked else (light if (file + rank) % 2 else dark)
        draw.rectangle((edge[x], edge[y], edge[x + 1] - 1, edge[y + 1] - 1), fill=back)
        piece = board.piece_at(square)
        if piece:
            name = ("w" if piece.color else "b") + piece.symbol().lower()
            size = (edge[x + 1] - edge[x], edge[y + 1] - edge[y])
            if (name, size) not in figures:
                with Image.open(PIECES / f"{name}.png") as figure:
                    figures[name, size] = figure.convert("RGBA").resize(size, Image.LANCZOS)
            picture.paste(figures[name, size], (edge[x], edge[y]), figures[name, size])
    return picture
