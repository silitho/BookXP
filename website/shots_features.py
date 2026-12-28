#!/usr/bin/env python3
"""Make the pictures of the features page: .venv/bin/python website/shots_features.py BOOK.bin SECOND.bin ENGINE

They show the graphical view after some clicks, so Chrome is driven through its DevTools protocol
(with aiohttp, which comes with textual-serve). Needs Google Chrome (another one: CHROME=/path).
"""
import asyncio, base64, json, os, shutil, subprocess, sys, tempfile, urllib.request
from pathlib import Path
import aiohttp

HERE = Path(__file__).resolve().parent
IMG, PORT, DEBUG = HERE / 'src' / 'img', 8794, 9334
CHROME = os.environ.get('CHROME') or shutil.which('chromium') or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
book, second, engine = (str(Path(a).resolve()) for a in sys.argv[1:4])
tmp = Path(tempfile.mkdtemp())
env = {**os.environ, 'PYTHONPATH': str(HERE.parent / 'src'), 'BKX_CONFIG': str(tmp / 'config.json')}

# name: what to do on the page before the picture is taken
SHOTS = {
    'search': "$('q').value = 'najdorf'; $('search').requestSubmit();",
    'compare': "moves = ['e2e4', 'c7c5']; await show();",
    'engine': "moves = ['e2e4', 'c7c5', 'g1f3']; await show(); $('rate').click();",
    'practise': "$('practise').click(); await sleep(500); $('answer').value = 'e4'; $('try').requestSubmit();",
}


async def ready(url):
    for _ in range(100):
        try:
            return urllib.request.urlopen(url).read()
        except OSError:
            await asyncio.sleep(0.2)
    raise SystemExit('no answer from ' + url)


async def picture(http, name, action, lang):
    target = json.loads(urllib.request.urlopen(urllib.request.Request(
        f'http://127.0.0.1:{DEBUG}/json/new?about:blank', method='PUT')).read())
    async with http.ws_connect(target['webSocketDebuggerUrl'], max_msg_size=0) as ws:
        number = 0

        async def call(method, **params):
            nonlocal number
            number += 1
            await ws.send_json({'id': number, 'method': method, 'params': params})
            while True:
                reply = await ws.receive_json()
                if reply.get('id') == number:
                    if 'error' in reply or 'exceptionDetails' in reply.get('result', {}):
                        raise SystemExit(f'{name}: {reply}')
                    return reply['result']

        await call('Emulation.setDeviceMetricsOverride', width=1200, height=900, deviceScaleFactor=2, mobile=False)
        await call('Page.navigate', url=f'http://127.0.0.1:{PORT}/')
        await asyncio.sleep(1.5)
        await call('Runtime.evaluate', awaitPromise=True, expression=
                   f'(async () => {{ const sleep = ms => new Promise(r => setTimeout(r, ms)); {action} }})()')
        await asyncio.sleep(8 if name == 'engine' else 2)
        # only board and table, without the bar of buttons
        box = (await call('Runtime.evaluate', returnByValue=True, expression=
               "(() => { document.activeElement.blur();"
               " const top = document.querySelector('main').offsetTop;"
               " const bottom = Math.max(...[...document.querySelectorAll('#left, #right')].map(e => e.getBoundingClientRect().bottom));"
               " return [top, Math.min(bottom + 8, top + 710)]; })()"))['result']['value']
        data = await call('Page.captureScreenshot', clip={'x': 0, 'y': box[0], 'width': 1200, 'height': box[1] - box[0], 'scale': 1})
        (IMG / f'{name}-{lang}.png').write_bytes(base64.b64decode(data['data']))
    urllib.request.urlopen(f'http://127.0.0.1:{DEBUG}/json/close/{target["id"]}')


async def main():
    chrome = subprocess.Popen([CHROME, '--headless', '--disable-gpu', '--hide-scrollbars', f'--remote-debugging-port={DEBUG}',
                               f'--user-data-dir={tmp / "chrome"}'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        await ready(f'http://127.0.0.1:{DEBUG}/json/version')
        async with aiohttp.ClientSession() as http:
            for lang in ('en', 'de'):
                for name, action in SHOTS.items():
                    extra = ['--compare', second] if name == 'compare' else ['--engine', engine] if name == 'engine' else []
                    server = subprocess.Popen([sys.executable, '-c', 'import sys; from bkx.cli import main; sys.exit(main())',
                                               book, '--gui', '--port', str(PORT), '--lang', lang, *extra],
                                              env=env, stdout=subprocess.DEVNULL)
                    try:
                        await ready(f'http://127.0.0.1:{PORT}/api/info')
                        await picture(http, name, action, lang)
                    finally:
                        server.terminate()
                        server.wait()
    finally:
        chrome.terminate()
        chrome.wait()


asyncio.run(main())
