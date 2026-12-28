"""The help files split into sections, for the website and the wiki."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sections():
    """(English, German), each a list of (title, Markdown). The first section is the key table;
    every paragraph of the help that starts with a bold label is a section of its own."""
    def read(name, first):
        text = (ROOT / name).read_text().split('\n', 1)[1]
        parts = re.split(r'(?m)^\*\*(.+?):\*\* ', text)
        return [(first, parts[0])] + list(zip(parts[1::2], parts[2::2]))
    english, german = read('help.md', 'Keys'), read('help_de.md', 'Tasten')
    if len(english) != len(german):
        raise SystemExit('help.md and help_de.md have different sections')
    return english, german
