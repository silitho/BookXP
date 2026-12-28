#!/usr/bin/env python3
"""Draws the figures of src/bkx/data/web.html as PNG files for terminals that show images.
Run it after the figures there were changed. Needs Google Chrome."""
import json, re, subprocess, sys, tempfile
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "src" / "bkx" / "data"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SIZE = 240

page = (DATA / "web.html").read_text(encoding="utf-8")
pieces = json.loads(re.search(r"const PIECES = (\{.*?\});\n", page).group(1))
style = "\n".join(line for line in page.splitlines() if line.startswith((".w", ".b{")))
with tempfile.TemporaryDirectory() as work:
    for colour in "wb":
        for piece, shape in pieces.items():
            html = Path(work) / "piece.html"
            html.write_text(f"<!doctype html><style>{style}html,body{{margin:0;background:transparent}}svg{{display:block}}</style>"
                            f'<svg width="{SIZE}" height="{SIZE}" viewBox="0 0 100 100" class="{colour}">{shape}</svg>', encoding="utf-8")
            subprocess.run([sys.argv[1] if len(sys.argv) > 1 else CHROME, "--headless", "--disable-gpu",
                            f"--user-data-dir={work}/profile", "--force-device-scale-factor=1",
                            "--default-background-color=00000000", f"--window-size={SIZE},{SIZE}",
                            f"--screenshot={DATA / 'pieces' / (colour + piece + '.png')}", html.as_uri()],
                           check=True, capture_output=True, timeout=60)
print("12 figures written")
