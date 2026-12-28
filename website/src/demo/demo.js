// The home page runs BookXP itself: Pyodide (Python in the browser) draws the Textual interface into
// xterm.js. Nothing is loaded before the visitor presses the button.
(() => {
  const box = document.getElementById('demo')
  if (!box) return
  const de = document.documentElement.lang === 'de', base = box.dataset.base, version = '?v=' + box.dataset.v
  const t = (german, english) => de ? german : english
  let term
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
    term = new Terminal({
      fontSize: 13, fontFamily: 'ui-monospace, Menlo, Consolas, monospace', cursorBlink: false, cols: 100, rows: 34,
      theme: {background: '#121212', foreground: '#e0e0e0'},
    })
    box.classList.add('running')
    term.open(holder)
    const screen = holder.querySelector('.xterm-screen')
    screen.append(picture)
    let size = [8, 16]
    const cell = () => {
      if (screen.offsetWidth) size = [screen.offsetWidth / term.cols, screen.offsetHeight / term.rows]
      return size
    }
    const fit = () => {
      if (!holder.isConnected) return  // another page is shown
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

  // Once started, the program stays: the other pages of the site are then shown in place of this one,
  // without loading anew, and on the way back the running terminal is put where it belongs.
  let keeping = false
  async function visit(url, push) {
    let page
    try {
      const reply = await fetch(url)
      if (!reply.ok) throw new Error(reply.status)
      page = new DOMParser().parseFromString(await reply.text(), 'text/html')
    } catch {
      location.href = url
      return
    }
    if (push) history.pushState(null, '', url)
    document.title = page.title
    const nodes = [...page.body.childNodes].map(node => document.adoptNode(node))
    document.body.replaceChildren(...nodes)
    const place = document.getElementById('demo')
    if (place) {
      place.replaceWith(box)
      term.refresh(0, term.rows - 1)
      dispatchEvent(new Event('resize'))
    }
    const hash = new URL(url, location.href).hash
    const target = hash && document.getElementById(hash.slice(1))
    if (target) target.scrollIntoView({behavior: 'instant'})
    else scrollTo({top: 0, behavior: 'instant'})
  }
  function keep() {
    if (keeping) return
    keeping = true
    const folder = url => url.pathname.slice(0, url.pathname.lastIndexOf('/') + 1)
    const home = folder(new URL(location.href))
    // pages of this language only: the other language starts the program in that language
    const ours = url => url.origin === location.origin && folder(url) === home && /(\.html|\/)$/.test(url.pathname)
    let shown = location.pathname
    addEventListener('click', event => {
      const link = event.target.closest?.('a[href]')
      if (!link || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || link.target) return
      const url = new URL(link.href)
      if (!ours(url) || (url.pathname === location.pathname && url.hash)) return
      event.preventDefault()
      shown = url.pathname
      visit(url.href, true)
    })
    addEventListener('popstate', () => {
      if (location.pathname === shown) return  // only the anchor changed
      shown = location.pathname
      if (ours(new URL(location.href))) visit(location.href, false)
      else location.reload()
    })
  }

  button.onclick = () => start().then(keep).catch(error => {
    console.error(error)
    box.classList.remove('running')
    note.textContent = t('BookXP ließ sich in diesem Browser nicht starten.', 'BookXP could not be started in this browser.')
  })
})()
