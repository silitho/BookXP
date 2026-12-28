"""German forms of the English opening names of lichess chess-openings (SPEC 3).

The data stays English; names are translated part by part: whole names from a
table, everything else by the kind of line (Variation, Defense, Attack, ...).
Names of persons and places that are not in a table stay as they are.
"""
from __future__ import annotations

import re

WHOLE = {
    "Alekhine Defense": "Aljechin-Verteidigung",
    "Benko Gambit": "Wolga-Gambit",
    "Benko Gambit Accepted": "Angenommenes Wolga-Gambit",
    "Benko Gambit Declined": "Abgelehntes Wolga-Gambit",
    "Bishop's Gambit": "Läufergambit",
    "Bishop's Opening": "Läuferspiel",
    "Blackmar-Diemer Gambit Accepted": "Angenommenes Blackmar-Diemer-Gambit",
    "Blackmar-Diemer Gambit Declined": "Abgelehntes Blackmar-Diemer-Gambit",
    "Bogo-Indian Defense": "Bogoindische Verteidigung",
    "Catalan Opening": "Katalanische Eröffnung",
    "Center Game": "Zentrumsspiel",
    "Center Game Accepted": "Angenommenes Zentrumsspiel",
    "Closed": "Geschlossene Variante",
    "Danish Gambit": "Nordisches Gambit",
    "Danish Gambit Accepted": "Angenommenes Nordisches Gambit",
    "Danish Gambit Declined": "Abgelehntes Nordisches Gambit",
    "Dutch Defense": "Holländische Verteidigung",
    "Elephant Gambit": "Elefantengambit",
    "English Defense": "Englische Verteidigung",
    "Englund Gambit Declined": "Abgelehntes Englund-Gambit",
    "Four Knights Game": "Vierspringerspiel",
    "Four Knights Variation": "Vierspringervariante",
    "Four Pawns Attack": "Vierbauernangriff",
    "Grünfeld Defense": "Grünfeld-Indische Verteidigung",
    "Indian Defense": "Indische Verteidigung",
    "Italian Game": "Italienische Partie",
    "King's English Variation": "Königsenglische Variante",
    "King's Gambit": "Königsgambit",
    "King's Gambit Accepted": "Angenommenes Königsgambit",
    "King's Gambit Declined": "Abgelehntes Königsgambit",
    "King's Indian Attack": "Königsindischer Angriff",
    "King's Indian Defense": "Königsindische Verteidigung",
    "King's Knight Opening": "Königsspringerspiel",
    "King's Pawn Game": "Königsbauernspiel",
    "King's Pawn Opening": "Königsbauerneröffnung",
    "Latvian Gambit": "Lettisches Gambit",
    "Latvian Gambit Accepted": "Angenommenes Lettisches Gambit",
    "Main Line": "Hauptvariante",
    "Modern Defense": "Moderne Verteidigung",
    "Nimzo-Indian Defense": "Nimzoindische Verteidigung",
    "Nimzo-Larsen Attack": "Nimzowitsch-Larsen-Angriff",
    "Old Indian Defense": "Altindische Verteidigung",
    "Open": "Offene Variante",
    "Petrov's Defense": "Russische Verteidigung",
    "Queen's Gambit": "Damengambit",
    "Queen's Gambit Accepted": "Angenommenes Damengambit",
    "Queen's Gambit Declined": "Abgelehntes Damengambit",
    "Queen's Indian Accelerated": "Beschleunigtes Damenindisch",
    "Queen's Indian Defense": "Damenindische Verteidigung",
    "Queen's Pawn Game": "Damenbauernspiel",
    "Ruy Lopez": "Spanische Partie",
    "Semi-Slav Defense": "Halbslawische Verteidigung",
    "Semi-Slav Defense Accepted": "Angenommene Halbslawische Verteidigung",
    "Slav Defense": "Slawische Verteidigung",
    "Three Knights Opening": "Dreispringerspiel",
    "Three Knights Variation": "Dreispringervariante",
    "Two Knights Defense": "Zweispringerspiel im Nachzug",
    "Two Knights Variation": "Zweispringervariante",
    "Two Knights": "Zweispringerspiel",
    "Three Knights": "Dreispringerspiel",
    "Poisoned Pawn Variation": "Variante mit dem vergifteten Bauern",
    "Poisoned Pawn Accepted": "Vergifteter Bauer angenommen",
    "Poisoned Pawn Variation Declined": "Variante mit dem vergifteten Bauern abgelehnt",
    "Pawn Sacrifice": "Bauernopfer",
    "Double Pawn Sacrifice": "Doppeltes Bauernopfer",
    "Bishop Sacrifice": "Läuferopfer",
    "Delayed Bishop Sacrifice": "Verzögertes Läuferopfer",
    "Queen's Pawn": "Damenbauer",
    "Queen's Knight": "Damenspringer",
}

# several words that are one part of a German compound
PHRASES = {
    "King's Knight's": "Königsspringer", "King's Knight": "Königsspringer",
    "King's Bishop": "Königsläufer", "Queen's Knight": "Damenspringer",
    "King's Pawn": "Königsbauern", "Two Knights": "Zweispringer",
    "Three Knights": "Dreispringer", "Four Knights": "Vierspringer",
    "Two Pawns": "Zweibauern", "Three Pawns": "Dreibauern", "Three Pawn": "Dreibauern",
    "Four Pawns": "Vierbauern", "Six Pawns": "Sechsbauern", "Pawn Sacrifice": "Bauernopfer",
    "Bishop Sacrifice": "Läuferopfer", "Knight Sacrifice": "Springeropfer",
    "Bishop's": "Läufer",
}

# noun: (German, ending of an adjective before it)
NOUNS = {
    "Variation": ("Variante", "e"), "Variations": ("Varianten", "e"),
    "Defense": ("Verteidigung", "e"), "Attack": ("Angriff", "er"),
    "Gambit": ("Gambit", "es"), "Countergambit": ("Gegengambit", "es"),
    "Counterattack": ("Gegenangriff", "er"), "Line": ("Abspiel", "es"),
    "System": ("System", "es"), "Opening": ("Eröffnung", "e"),
    "Game": ("Partie", "e"), "Trap": ("Falle", "e"), "Formation": ("Aufbau", "er"),
}

ADJECTIVES = {
    "Accelerated": "beschleunigt", "Australian": "australisch", "Austrian": "österreichisch",
    "Baltic": "baltisch", "Central": "zentral", "Classical": "klassisch", "Closed": "geschlossen",
    "Czech": "tschechisch", "Delayed": "verzögert", "Dutch": "holländisch", "Early": "früh",
    "Eastern": "östlich", "English": "englisch", "French": "französisch", "Hungarian": "ungarisch",
    "Italian": "italienisch", "Mexican": "mexikanisch", "Modern": "modern", "Norwegian": "norwegisch",
    "Old": "alt", "Open": "offen", "Orthodox": "orthodox", "Polish": "polnisch",
    "Portuguese": "portugiesisch", "Positional": "positionell", "Quiet": "ruhig",
    "Russian": "russisch", "Scandinavian": "skandinavisch", "Scotch": "schottisch",
    "Siberian": "sibirisch", "Sicilian": "sizilianisch", "Slav": "slawisch", "Spanish": "spanisch",
    "Symmetrical": "symmetrisch", "Traditional": "traditionell", "Western": "westlich",
    "Yugoslav": "jugoslawisch", "Normal": "normal", "Double": "doppelt",
    "King's-Indian": "königsindisch", "Queen's-Indian": "damenindisch",
}

# place names with an indeclinable adjective
PLACES = {
    "Amsterdam": "Amsterdamer", "Berlin": "Berliner", "Carlsbad": "Karlsbader", "Dresden": "Dresdner",
    "Leningrad": "Leningrader", "London": "Londoner", "Meran": "Meraner", "Moscow": "Moskauer",
    "Paris": "Pariser", "Vienna": "Wiener", "Zurich": "Züricher",
}

# words that form one German word with the noun
COMPOUND = {
    "Advance": "Vorstoß", "Exchange": "Abtausch", "Endgame": "Endspiel", "Main": "Haupt",
    "Retreat": "Rückzugs", "Wing": "Flügel",
}

SUFFIXES = {"Accepted": "angenommen", "Declined": "abgelehnt", "Deferred": "verzögert",
            "Reversed": "im Anzug"}

_MOVE = re.compile(r"(?:\d+\.+)?(?:[KQRBN][a-h1-8x]*[a-h][1-8]|[a-h](?:x[a-h])?[1-8]|O-O(?:-O)?)[+#]?")
_PIECES = str.maketrans("QRBN", "DTLS")


def _segment(text: str) -> str:
    if text in WHOLE:
        return WHOLE[text]
    text = text.replace("King's Indian", "King's-Indian").replace("Queen's Indian", "Queen's-Indian")
    for phrase, joined in PHRASES.items():
        text = text.replace(phrase, "_" + joined)
    words = text.split()
    if not words:
        return text
    if words[0] in ("with", "without", "and"):
        first = {"with": "mit", "without": "ohne", "and": "und"}[words[0]]
        rest = words[1:]
        if rest and rest[-1] in NOUNS:
            return f"{first} {_segment(' '.join(rest))}"
        return " ".join([first, *(_word(w) for w in rest)])
    if words[0] == "Reversed" and len(words) == 2 and words[1] in ADJECTIVES:
        return f"{ADJECTIVES[words[1]].capitalize()} im Anzug"
    if len(words) > 1 and words[-1] in SUFFIXES:
        return f"{_segment(' '.join(words[:-1]))} {SUFFIXES[words[-1]]}"
    if words[-1] not in NOUNS:
        return " ".join(_word(w.lstrip("_")) for w in words)
    noun, ending = NOUNS[words[-1]]
    front, compound, names = [], "", []
    for word in words[:-1]:
        if word in ADJECTIVES:
            front.append((ADJECTIVES[word] + ending).capitalize())
        elif word in PLACES:
            front.append(PLACES[word])
        elif word in COMPOUND or word.startswith("_"):
            part = COMPOUND.get(word) or word[1:]
            compound += part if not compound else part.lower()
        else:
            names.append(_word(word))
    if names:
        noun = "-".join([*([compound] if compound else []), *names, noun])
    elif compound:
        noun = compound + noun.lower()
    return " ".join([*front, noun])


def _word(word: str) -> str:
    return word.translate(_PIECES) if _MOVE.fullmatch(word) else word


def german(name: str) -> str:
    """'Sicilian Defense: Najdorf Variation' -> 'Sizilianische Verteidigung: Najdorf-Variante'"""
    return ": ".join(", ".join(_segment(s) for s in part.split(", ")) for part in name.split(": "))
