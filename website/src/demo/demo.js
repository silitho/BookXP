// The home page runs BookXP itself: Pyodide (Python in the browser) draws the Textual interface into
// xterm.js. Nothing is loaded before the visitor presses the button.
(() => {
  const box = document.getElementById('demo')
  if (!box) return
  const de = document.documentElement.lang === 'de', base = box.dataset.base, version = '?v=' + box.dataset.v
  const t = (german, english) => de ? german : english
  const button = box.querySelector('.go'), note = box.querySelector('.note'), holder = box.querySelector('.term')
  const picture = box.querySelector('.picture')

  const load = src => new Promise((done, failed) => {
    const script = document.createElement('script')
    script.src = src
    script.onload = done
    script.onerror = () => failed(new Error(src))
    document.head.append(script)
  })
  const bytes = async url => {
    const reply = await fetch(url)
    if (!reply.ok) throw new Error(url + ': ' + reply.status)
    return reply.arrayBuffer()
  }

  async function start() {
    button.disabled = true
    const step = text => { note.textContent = text }
    step(t('Lädt die Oberfläche …', 'Loading the interface …'))
    await load(base + 'vendor/xterm.js' + version)
    const term = new Terminal({
      fontSize: 13, fontFamily: 'ui-monospace, Menlo, Consolas, monospace', cursorBlink: false, cols: 100, rows: 34,
      theme: {background: '#121212', foreground: '#e0e0e0'},
    })
    box.classList.add('running')
    term.open(holder)
    const screen = holder.querySelector('.xterm-screen')
    screen.append(picture)
    const cell = () => [screen.offsetWidth / term.cols, screen.offsetHeight / term.rows]
    const fit = () => {
      const [width, height] = cell()
      const cols = Math.max(40, Math.floor((holder.clientWidth - 8) / width))
      const rows = Math.max(24, Math.floor((holder.clientHeight - 4) / height))
      if (cols !== term.cols || rows !== term.rows) term.resize(cols, rows)
    }
    fit()

    step(t('Lädt Python (etwa 10 MB) …', 'Loading Python (about 10 MB) …'))
    await load(base + 'vendor/pyodide/pyodide.js' + version)
    const py = await loadPyodide({indexURL: base + 'vendor/pyodide/'})
    step(t('Lädt BookXP …', 'Loading BookXP …'))
    const wheels = await (await fetch(base + 'vendor/pyodide/wheels.json' + version)).json()
    const here = new URL(base + 'vendor/pyodide/', location.href)
    await py.loadPackage(wheels.map(name => new URL(name, here).href), {messageCallback: () => {}})
    py.unpackArchive(await bytes(base + 'demo/bkx.zip' + version), 'zip', {extractDir: '/demo'})
    py.FS.writeFile('/demo/sample.bin', new Uint8Array(await bytes(base + 'demo/sample.bin' + version)))
    py.runPython("import sys; sys.path.insert(0, '/demo')")

    const demo = py.pyimport('demo')
    demo.PAGE = {
      write: data => term.write(data),
      cols: () => term.cols,
      rows: () => term.rows,
      cell_width: () => Math.round(cell()[0] * devicePixelRatio),
      cell_height: () => Math.round(cell()[1] * devicePixelRatio),
      picture: url => { picture.src = url },
      // where the board is, which part of it shows, and the dialog in front of it
      place: (x, y, w, h, seenX, seenY, seenW, seenH, holeX, holeY, holeW, holeH) => {
        const [width, height] = cell()
        const px = n => n + 'px'
        const corners = (cx, cy, cw, ch) => {
          const left = px((cx - x) * width), top = px((cy - y) * height)
          const right = px((cx - x + cw) * width), bottom = px((cy - y + ch) * height)
          return [`${left} ${top}`, `${right} ${top}`, `${right} ${bottom}`, `${left} ${bottom}`, `${left} ${top}`]
        }
        const shape = corners(seenX, seenY, seenW, seenH)
        if (holeW) shape.push(...corners(holeX, holeY, holeW, holeH), shape[0])
        Object.assign(picture.style, {display: w ? 'block' : 'none', left: px(x * width), top: px(y * height),
          width: px(w * width), height: px(h * height), clipPath: `polygon(evenodd, ${shape})`,
          filter: holeW ? 'brightness(.35)' : ''})
      },
    }
    demo.start(de ? 'de' : 'en')
    term.onData(data => demo.driver && demo.driver.feed(data))
    term.onResize(size => demo.driver && demo.driver.resize(size.cols, size.rows))
    addEventListener('resize', fit)
    // keys that the browser would take for scrolling stay in the terminal; Tab moves between the panels
    holder.addEventListener('wheel', e => e.preventDefault(), {passive: false})
    term.focus()
    note.textContent = ''
  }

  button.onclick = () => start().catch(error => {
    console.error(error)
    box.classList.remove('running')
    note.textContent = t('BookXP ließ sich in diesem Browser nicht starten.', 'BookXP could not be started in this browser.')
  })
})()
