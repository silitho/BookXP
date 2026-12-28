"""SPEC 3 and 4: English and German opening names."""
import chess
import pytest
from textual.widgets import OptionList

from bkx import analysis, cli, core
from bkx.app import BkxApp
from test_app import run
from test_core import after, make_bin


@pytest.mark.parametrize("english,german", [
    ("Ruy Lopez", "Spanische Partie"),
    ("Sicilian Defense: Najdorf Variation", "Sizilianische Verteidigung: Najdorf-Variante"),
    ("Queen's Gambit Declined: Exchange Variation", "Abgelehntes Damengambit: Abtauschvariante"),
    ("Italian Game: Classical Variation", "Italienische Partie: Klassische Variante"),
])
def test_german_names(english, german):
    found = [o for o in core.Openings.load("de").entries if o.english == english]
    assert found and {o.name for o in found} == {german}


def test_moves_in_names_have_german_letters():
    names = [o.name for o in core.Openings.load("de").entries]
    assert any("mit Sf3" in n for n in names)
    assert not any("mit Nf3" in n for n in names)


def test_names_follow_the_language():
    board = after("e4", "e5", "Nf3", "Nc6", "Bb5")
    assert core.Openings.load().name(board) == ("C60", "Ruy Lopez")
    core.save_setting("language", "de")
    core.use_language(None)
    assert core.Openings.load().name(board) == ("C60", "Spanische Partie")
    core.use_language("en")
    assert core.Openings.load().name(board) == ("C60", "Ruy Lopez")
    core.use_language("en", names="de")
    assert core.Openings.load().name(board) == ("C60", "Spanische Partie")


@pytest.fixture()
def book(tmp_path):
    return core.open_source(make_bin(tmp_path / "a.bin", [
        (chess.Board(), "e2e4", 1), (after("e4"), "e7e5", 1)]))


@pytest.mark.parametrize("language", ["de", "en"])
@pytest.mark.parametrize("query", ["spanische berliner", "ruy berlin"])
def test_search_in_both_languages(book, language, query):
    assert core.search(query, book, core.Openings.load(language))


def test_option_names(book, capsys):
    assert cli.main([str(book.path), "--stats", "--print", "--names", "de"]) == 0
    out = capsys.readouterr().out
    assert "Königsbauernspiel" in out and "positions with moves" in out
    assert cli.main([str(book.path), "--stats", "--print"]) == 0
    assert "King's Pawn Game" in capsys.readouterr().out
