#!/usr/bin/env python3
"""Build the pages of the GitHub wiki from help.md and help_de.md.

usage: python3 website/wiki.py <folder>

Writes one page per section and language, the home pages Home and Startseite, _Sidebar and _Footer
into <folder> (a clone of BookXP.wiki.git). Pages of an earlier run that are no longer needed are
removed; pages that somebody else wrote stay. .github/workflows/wiki.yml publishes the result.
"""
import re, sys
from pathlib import Path
from helpdoc import sections

REPO = 'https://github.com/silitho/BookXP'
WIKI = f'{REPO}/wiki'
SITE = 'https://silitho.github.io/BookXP/'
MARK = '<!-- Generated from help.md by website/wiki.py. Changes made here are overwritten. -->\n\n'


def page_name(title):
    """File name of a page; GitHub shows it as the title, with spaces for the hyphens."""
    return re.sub(r'[^\w\- ]', '', title).replace('--', '').replace(' ', '-')


english, german = sections()
names = [page_name(t) for t, _ in english]
# a title that is the same in both languages gets "DE"
names_de = [n + '-DE' if n in names else n for n in (page_name(t) for t, _ in german)]
if len(set(names + names_de)) != 2 * len(names):
    sys.exit('two sections have the same page name')


def contents(parts, pages):
    return ''.join(f'- [{title}]({WIKI}/{page})\n' for (title, _), page in zip(parts, pages))


pages = {}
for (_, text), (_, text_de), en, de in zip(english, german, names, names_de):
    pages[en] = f'[Deutsch]({WIKI}/{de})\n\n{text.strip()}\n'
    pages[de] = f'[Startseite]({WIKI}/Startseite) · [English]({WIKI}/{en})\n\n{text_de.strip()}\n'
pages['Home'] = f'''# BookXP Help

[Deutsche Übersetzung]({WIKI}/Startseite)

BookXP (Book Explorer) is a small tool to browse chess opening books: Polyglot, PGN and EPD.
[Download]({SITE}download.html) · [Website]({SITE})

{contents(english, names)}'''
pages['Startseite'] = f'''# BookXP-Hilfe

[English original]({WIKI})

BookXP (Book Explorer) ist ein kleines Werkzeug zum Ansehen von Schach-Eröffnungsbüchern: Polyglot,
PGN und EPD. [Herunterladen]({SITE}de/download.html) · [Webseite]({SITE}de/)

{contents(german, names_de)}'''
# GitHub has one sidebar for the whole wiki: English, with a link to the German translation.
pages['_Sidebar'] = f'**[Home]({WIKI})** · **[Deutsche Übersetzung]({WIKI}/Startseite)**\n\n' + contents(english, names)
pages['_Footer'] = (f'[help.md]({REPO}/blob/main/help.md) · [help_de.md]({REPO}/blob/main/help_de.md) · '
                    f'[Releases]({REPO}/releases) · [GitHub Issues]({REPO}/issues) · [Website]({SITE})\n')

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for old in out.glob('*.md'):
    if old.read_text().startswith(MARK):
        old.unlink()
for name, text in pages.items():
    (out / f'{name}.md').write_text(MARK + text)
print(len(pages), 'pages')
