"""BookXP itself on the home page: the Textual interface, drawn into xterm.js by Pyodide.

demo.js sets PAGE (a JavaScript object) and the language before it imports this module.
"""
import asyncio
import base64
import io
import os

os.environ.update(TERM='xterm-256color', COLORTERM='truecolor', BKX_CONFIG='/tmp/bkx.json')

from textual import events  # noqa: E402
from textual._xterm_parser import XTermParser  # noqa: E402
from textual.driver import Driver  # noqa: E402
from textual.geometry import Size  # noqa: E402
from textual.widgets import Static  # noqa: E402

from bkx import app as bkx_app  # noqa: E402
from bkx import core, i18n  # noqa: E402

PAGE = None


class PageDriver(Driver):
    """The terminal is on the web page: output goes to it, its input comes in through feed()."""

    def __init__(self, app, **options):
        super().__init__(app, **options)
        self.parser = XTermParser(debug=False)

    def write(self, data):
        PAGE.write(data)

    def start_application_mode(self):
        global driver
        driver = self
        # alternate screen, mouse reports, hidden cursor, bracketed paste
        self.write('\x1b[?1049h\x1b[?1000h\x1b[?1003h\x1b[?1006h\x1b[?25l\x1b[?2004h')
        self.resize(PAGE.cols(), PAGE.rows())

    def disable_input(self):
        pass

    def stop_application_mode(self):
        self.write('\x1b[?2004l\x1b[?1006l\x1b[?1003l\x1b[?1000l\x1b[?25h\x1b[?1049l')

    def resize(self, columns, lines):
        self._size = (columns, lines)  # App.size asks the driver
        size = Size(columns, lines)
        self.send_message(events.Resize(size, size))

    def feed(self, data):
        for event in self.parser.feed(data):
            self.process_message(event)

    def tick(self):  # a lone Escape is only known after a pause
        for event in self.parser.tick():
            self.process_message(event)


class Picture(Static):
    """Stands where the board picture belongs; the page lays the picture over these cells."""
    image = None


driver = None


class PageApp(bkx_app.BkxApp):
    def action_engine(self):  # a web page cannot start an engine
        self.notify('Die Engine gibt es nur im installierten Programm.' if i18n.language() == 'de'
                    else 'The engine needs the installed program.', severity='warning')


def watch(app):
    """Tells the page where the board is and what it looks like."""
    last = [None, None, None, None]
    app.call_after_refresh(lambda: app.screen.query_one('#main').scroll_home(animate=False))

    def look():
        driver.tick()
        # xterm.js draws Textual's header sign one cell narrower than Textual counts it
        for icon in app.screen_stack[0].query('HeaderIcon'):
            if icon.icon != '○':
                icon.icon = '○'
        main, place, seen, hole, picture = app.screen_stack[0], None, (), (0, 0, 0, 0), None
        # the dialog for practising has a board of its own
        screen = app.screen if app.screen.query(Picture) else main
        found = screen.query(Picture)
        if found and found.first().image is not None:
            widget = found.first()
            region, picture = widget.region, widget.image
            # in a narrow window the panels scroll: show the part that is inside them
            frame = main.query_one('#main').region if screen is main else screen.query_one('.dialog').region
            part = region.intersection(frame)
            if part.area:
                place = (region.x, region.y, region.width, region.height)
                seen = (part.x, part.y, part.width, part.height)
        if screen is not app.screen:  # a dialog in front: leave room for it, or nothing
            dialog = app.screen.query('.dialog')
            if dialog:
                region = dialog.first().region
                hole = (region.x, region.y, region.width, region.height)
            else:
                place = None
        if picture is not last[1] and picture is not None:
            out = io.BytesIO()
            picture.save(out, 'PNG')
            PAGE.picture('data:image/png;base64,' + base64.b64encode(out.getvalue()).decode())
            last[1] = picture
        if (place, seen, hole) != (last[0], last[2], last[3]):
            PAGE.place(*(place or (0, 0, 0, 0)), *(seen if place else (0, 0, 0, 0)), *hole)
            last[0], last[2], last[3] = place, seen, hole

    app.set_interval(0.05, look)


async def main(language):
    core.use_language(language)
    source = core.open_source('/demo/sample.bin')
    while True:  # "q" ends the program; here it starts again
        app = PageApp(source, images=(Picture, (PAGE.cell_width(), PAGE.cell_height())))
        app.driver_class = PageDriver
        app.call_later(watch, app)
        await app.run_async()
        core.use_language(core.load_setting('language') or language)


def start(language):
    asyncio.ensure_future(main(language))
