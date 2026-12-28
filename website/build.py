#!/usr/bin/env python3
"""Build the BookXP website.

usage: python3 website/build.py [--release 0.10.3 --date 2026-12-28]

Writes the site for GitHub Pages to website/site/ (English at the root, German in de/). The
documentation page comes from help.md and help_de.md. --release and --date name the release that
the download buttons point to; .github/workflows/pages.yml passes the latest one. Needs the
Python package "markdown-it-py" (in .venv, it comes with Textual).
"""
import argparse, hashlib, html, json, re, shutil, zipfile
from pathlib import Path
from markdown_it import MarkdownIt
from helpdoc import sections
import fetch_runtime

HERE = Path(__file__).resolve().parent
SRC, ROOT, OUT = HERE / 'src', HERE.parent, HERE / 'site'
REPO = 'https://github.com/silitho/BookXP'
cli = argparse.ArgumentParser()
cli.add_argument('--release', default='0.10.3')
cli.add_argument('--date', default='2026-12-28')
args = cli.parse_args()
RELEASE = args.release.removeprefix('v')
MONTHS = {'de': 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(),
          'en': 'January February March April May June July August September October November December'.split()}
PAGES = {'home': ('BookXP', 'BookXP'), 'features': ('BookXP: Funktionen', 'BookXP features'),
         'download': ('BookXP herunterladen', 'Download BookXP'), 'docs': ('BookXP: Anleitung', 'BookXP documentation'),
         'about': ('Über BookXP', 'About BookXP')}
NAV = [('features', 'Funktionen', 'Features'), ('download', 'Download', 'Download'), ('docs', 'Anleitung', 'Docs'), ('about', 'Über', 'About')]
DESC = ('Schach-Eröffnungsbücher ansehen: Polyglot, PGN und EPD, im Terminal und im Browser. Kostenlos und quelloffen.',
        'Look into chess opening books: Polyglot, PGN and EPD, in the terminal and in the browser. Free and open source.')

pieces = {}
exec((SRC / 'pieces.py').read_text(), pieces)
md = MarkdownIt('commonmark').enable('table')


def slug(text):
    return re.sub(r'[^\w]+', '-', text.lower()).strip('-')


def docs(lang):
    """Contents and text of the documentation page; the German page uses the anchors of the English one."""
    english, german = sections()
    toc, body = '', ''
    for (name, _), (title, text) in zip(english, german if lang == 'de' else english):
        anchor, title = slug(name), md.renderInline(title)
        toc += f'<a href="#{anchor}">{title}</a>'
        body += f'<h2 id="{anchor}">{title}</h2>' + md.render(text)
    body = body.replace('<table>', '<div class="scroll"><table>').replace('</table>', '</table></div>').replace('<pre>', '<pre tabindex="0">')
    head = 'Anleitung' if lang == 'de' else 'Documentation'
    return (f'<header class="band dark hero sub page">{{{{nav}}}}<h1>{head}</h1></header>\n'
            f'<section class="band docs"><aside class="toc">{toc}</aside><div class="prose">{body}</div></section>\n')


def fragments(lang):
    de = lang == 'de'
    cards = [('n', ('Klein', 'Small'), ('Ein Werkzeug für eine Aufgabe, ohne Datenbank und ohne Konto.', 'One tool for one job, with no database and no account.')),
             ('b', ('Schonend', 'Careful'), ('Ändert nie eine geöffnete Datei.', 'Never changes a file you open.')),
             ('r', ('Ohne Python', 'No Python needed'), ('Auf dem Mac reicht eine Datei von etwa 20 MB.', 'On a Mac, one file of about 20 MB is enough.')),
             ('q', ('Vielseitig', 'Versatile'), ('Polyglot, PGN, EPD und mit jja auch CTG, ABK und OBK.', 'Polyglot, PGN, EPD and, with jja, CTG, ABK and OBK.')),
             ('p', ('Zum Lernen', 'For learning'), ('Linien üben und sehen, wie die Eröffnung heißt.', 'Practise lines and see what the opening is called.')),
             ('k', ('Frei', 'Free'), ('Kostenlos unter der GPL-3, mit offenem Quellcode.', 'Free of charge under GPL-3, with open source code.'))]
    i = 0 if de else 1
    y, m, d = map(int, args.date.split('-'))
    base = f'{REPO}/releases/download/v{RELEASE}/bkx-{RELEASE}-macos-arm64.tar.gz'
    return {
        'cards': ''.join(f'<div><svg viewBox="12 6 76 84" aria-hidden="true">{pieces["pc"][k]}</svg><h3>{t[i]}</h3><p>{p[i]}</p></div>' for k, t, p in cards),
        'dl': f'<a href="{base}"><b>macOS</b><span>Apple Silicon · Version {RELEASE}</span></a>'
              f'<a href="{base}.sha256"><b>{"Prüfsumme" if de else "Checksum"}</b><span>SHA-256</span></a>',
        'release': RELEASE, 'repo': REPO, 'lang': lang,
        'date': f'{d}. {MONTHS[lang][m - 1]} {y}' if de else f'{d} {MONTHS[lang][m - 1]} {y}',
    }


def nav(page, lang):
    up = '../' if lang == 'de' else ''
    links = ''.join(f'<a href="{{{{u:{k}}}}}"{" aria-current=page" if k == page else ""}>[[{a}||{b}]]</a>' for k, a, b in NAV)
    other, name = ('en', 'English') if lang == 'de' else ('de', 'Deutsch')
    target = f'{"../" if lang == "de" else "de/"}{{{{u:{page}}}}}'
    return (f'<nav><a class="logo" href="{{{{u:home}}}}"><img src="{up}favicon.svg" alt="">BookXP</a>{links}'
            f'<a id="sw" lang="{other}" href="{target}">{name}</a></nav>')


def build():
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / 'de').mkdir(parents=True)
    for f in ('style.css', 'favicon.svg'):
        shutil.copy(SRC / f, OUT / f)
    for folder in ('img', 'demo', 'vendor'):
        shutil.copytree(SRC / folder, OUT / folder)
    # BookXP for the terminal on the home page: the program, Python and its packages
    cache, runtime = fetch_runtime.fetch(), OUT / 'vendor' / 'pyodide'
    runtime.mkdir()
    for name in fetch_runtime.RUNTIME + list(fetch_runtime.WHEELS):
        shutil.copy2(cache / name, runtime / name)
    (runtime / 'wheels.json').write_text(json.dumps(list(fetch_runtime.WHEELS)))
    with zipfile.ZipFile(OUT / 'demo' / 'bkx.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((ROOT / 'src' / 'bkx').rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts and path.name != 'web.html':
                archive.write(path, path.relative_to(ROOT / 'src'))
    with zipfile.ZipFile(OUT / 'demo' / 'bkx.zip', 'a', zipfile.ZIP_DEFLATED) as archive:
        archive.write(SRC / 'demo' / 'demo.py', 'demo.py')
    (OUT / 'demo' / 'demo.py').unlink()
    (OUT / '.nojekyll').touch()
    fname = lambda p: 'index.html' if p == 'home' else p + '.html'
    # a changed file gets a new address, so that no browser pairs a new page with an old stylesheet
    stamp = lambda *names: hashlib.sha256(b''.join((OUT / n).read_bytes() for n in names)).hexdigest()[:8]
    stamps = {name: stamp(name) for name in ('style.css', 'demo/demo.js', 'vendor/xterm.css')}
    program = stamp('demo/bkx.zip', 'demo/demo.js', 'demo/sample.bin', 'vendor/pyodide/wheels.json')
    for i, lang in enumerate(('de', 'en')):
        up, frag = '../' if lang == 'de' else '', fragments(lang)
        for page, titles in PAGES.items():
            text = docs(lang) if page == 'docs' else (SRC / f'{page}.html').read_text()
            text = text.replace('{{nav}}', nav(page, lang)) + (SRC / 'footer.html').read_text()
            text = re.sub(r'(?s)\[\[(.*?)\|\|(.*?)\]\]', r'\1' if lang == 'de' else r'\2', text)
            text = text.replace('{{img}}', up + 'img/').replace('{{up}}', up)
            text = re.sub(r'\{\{(\w+)\}\}', lambda m: frag.get(m[1], m[0]), text)
            text = re.sub(r'\{\{u:(\w+)\}\}', lambda m: fname(m[1]), text)
            alt = f'<link rel="alternate" hreflang="{"en" if lang == "de" else "de"}" href="{"../" if lang == "de" else "de/"}{fname(page)}">'
            text = text.replace('data-base=', f'data-v="{program}" data-base=')
            for name in ('demo/demo.js', 'vendor/xterm.css'):
                text = text.replace(f'{up}{name}"', f'{up}{name}?v={stamps[name]}"')
            (OUT / ('de' if lang == 'de' else '') / fname(page)).write_text(
                f'<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8"><title>{titles[i]}</title>\n'
                f'<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{html.escape(DESC[i])}">{alt}\n'
                f'<link rel="icon" type="image/svg+xml" href="{up}favicon.svg"><link rel="stylesheet" href="{up}style.css?v={stamps['style.css']}"></head><body>\n{text}</body></html>\n')


build()
print('built', RELEASE)
