#!/usr/bin/env python3
"""Make the screenshots of the website: .venv/bin/python website/shots.py BOOK.bin

Needs Google Chrome (another one: CHROME=/path). BKX_CONFIG points into an
empty folder, so that your own settings stay out of the pictures.
"""
import asyncio, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMG, PORT = HERE / 'src' / 'img', 8793
CHROME = os.environ.get('CHROME') or shutil.which('chromium') or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
book = Path(sys.argv[1]).resolve()
tmp = Path(tempfile.mkdtemp())
os.environ['BKX_CONFIG'] = str(tmp / 'config.json')
sys.path.insert(0, str(HERE.parent / 'src'))


def shot(url, name, width, height):
    subprocess.run([CHROME, '--headless', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=2', '--default-background-color=00000000',
                    f'--user-data-dir={tmp / name}', f'--window-size={width},{height}', '--virtual-time-budget=4000',
                    f'--screenshot={IMG / name}.png', url], check=True, capture_output=True, timeout=90)


async def terminal(lang):
    from bkx import cli, core, i18n
    from bkx.app import BkxApp
    i18n.set_language(lang)
    app = BkxApp(core.open_source(book))
    async with app.run_test(size=(120, 32)) as pilot:
        for _ in range(3):
            await pilot.press('enter')
        await pilot.pause(1)
        app.save_screenshot(f'{lang}.svg', str(tmp))
    # without the empty margin around the window, so that the picture lines up with the text
    svg = (tmp / f'{lang}.svg').read_text()
    x, y, w, h = map(float, re.search(r'<rect fill="[^"]*" stroke="[^"]*" stroke-width="1" x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="8"', svg).groups())
    width, height = round(w), round(h)
    svg = re.sub(r'viewBox="[^"]*"', f'viewBox="{x} {y} {w} {h}" width="{width}" height="{height}"', svg, count=1)
    (tmp / f'{lang}.svg').write_text(svg)
    shot((tmp / f'{lang}.svg').as_uri(), f'terminal-{lang}', width, height)


for lang in ('en', 'de'):
    if sys.argv[2:] == ['terminal']:
        asyncio.run(terminal(lang))
        continue
    server = subprocess.Popen([sys.executable, '-c', 'import sys; from bkx.cli import main; sys.exit(main())', str(book), '--gui', '--port', str(PORT), '--lang', lang],
                              env={**os.environ, 'PYTHONPATH': str(HERE.parent / 'src')}, stdout=subprocess.DEVNULL)
    try:
        for _ in range(50):
            time.sleep(0.2)
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{PORT}/api/info')
                break
            except OSError:
                pass
        shot(f'http://127.0.0.1:{PORT}/', f'gui-{lang}', 1280, 720)
    finally:
        server.terminate()
        server.wait()
    asyncio.run(terminal(lang))
