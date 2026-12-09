# /// script
# requires-python = ">=3.11"
# dependencies = ["pyte>=0.8", "pillow>=10"]
# ///
"""Regenerate docs/subagents-conductor/demo.gif (at the repo root) from a real Claude Code session.

    uv run scripts/demo/make-demo.py              # from plugins/subagents-conductor: record, render, encode
    uv run scripts/demo/make-demo.py --from REC   # re-render a saved recording

Runs `claude --plugin-dir <this plugin>` in a virtual terminal (pyte), types a
prompt that starts three background agents, then clicks by what is on screen:
an agent's name, "back to main", one agent's stop button. It waits for the
stage to clear, draws every screen with a click highlight, and encodes the
GIF with ffmpeg. Each run is a live session: it costs tokens and its wording
differs from run to run.

shortcut: macOS font paths only, add Linux paths if anyone records elsewhere.
"""
import argparse, fcntl, gzip, json, os, pty, re, select, shutil, struct, subprocess, sys, tempfile, termios, threading, time
from pathlib import Path

import pyte
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
COLS, ROWS = 120, 48  # the stage gets under half the screen, and lanes cut off at the bottom take no clicks
VIEW = 30  # rows drawn: the bottom of the screen, where the prompt and the stage are
PROMPT = ("kick off 3 background agents in parallel: review hooks/register.tsx for bugs (sonnet), find terminal "
          "pixel-art tricks online (sonnet, low effort), and look for gaps in hooks/conductor.test.tsx (haiku)")
FPS, TARGET_S = 10, 40.0

# ---------------------------------------------------------------- recording

class Screen(pyte.Screen):
    """pyte has no faint (SGR 2); carry it in the unused blink flag, and answer terminal queries."""
    fd = None

    def select_graphic_rendition(self, *attrs, private=False):
        out, i = [], 0
        while i < len(attrs):
            a = attrs[i]
            if a in (38, 48) and i + 1 < len(attrs):  # a color's own arguments pass untouched: 2;r;g;b or 5;n
                n = 5 if attrs[i + 1] == 2 else 3
                out += attrs[i:i + n]
                i += n
                continue
            out += [5] if a == 2 else [a, 25] if a == 22 else [a]
            i += 1
        super().select_graphic_rendition(*out)

    def write_process_input(self, data):
        if self.fd is not None:
            os.write(self.fd, data.encode())


class Session:
    def __init__(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'ORCA'))}
        env.update(TERM='xterm-256color', COLORTERM='truecolor', COLUMNS=str(COLS), LINES=str(ROWS))
        # Only the conductor from this checkout: every installed plugin off.
        installed = json.loads((Path.home() / '.claude/settings.json').read_text()).get('enabledPlugins', {})
        settings = json.dumps({'enabledPlugins': {k: False for k in installed}})
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(REPO)
            # bypass so nothing stops for a permission ask; the edit tools withheld so the demo's agents only read
            os.execvpe('claude', ['claude', '--plugin-dir', str(REPO), '--settings', settings,
                                  '--permission-mode', 'bypassPermissions',
                                  '--disallowedTools', 'Edit,Write,NotebookEdit'], env)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack('HHHH', ROWS, COLS, 0, 0))
        self.screen = Screen(COLS, ROWS)
        self.screen.fd = self.fd
        self.stream = pyte.ByteStream(self.screen)
        self.lock = threading.Lock()
        self.t0 = time.time()
        self.chunks, self.events, self.alive = [], [], True  # raw output kept, so a render fix needs no new session
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        while self.alive:
            r, _, _ = select.select([self.fd], [], [], 0.05)
            if r:
                try:
                    data = os.read(self.fd, 65536)
                except OSError:
                    break
                if not data:
                    break
                with self.lock:
                    self.stream.feed(data)
                    self.chunks.append((time.time() - self.t0, data.decode('latin-1')))
        self.alive = False

    def lines(self):
        with self.lock:
            return list(self.screen.display)

    def mark(self, kind, **kw):
        self.events.append({'t': time.time() - self.t0, 'kind': kind, **kw})

    def send(self, s):
        os.write(self.fd, s.encode())

    def type(self, text, delay=0.02):
        for ch in text:
            self.send(ch)
            time.sleep(delay)

    def click(self, row, col, label):
        x, y = col + 1, row + 1
        self.send(f'\x1b[<35;{x};{y}M')  # hover first, as a real pointer would
        time.sleep(0.15)
        self.mark('click', row=row, col=col, label=label)
        self.send(f'\x1b[<0;{x};{y}M')
        time.sleep(0.08)
        self.send(f'\x1b[<0;{x};{y}m')
        time.sleep(1.3)  # then off the button, as the drawn pointer leaves: a resting hover would light it up
        self.send('\x1b[<35;1;1M')

    def click_until(self, target, done, what, tries=3):
        """Click target (row, col, label) until done: a click can be lost to a redraw, so look again and retry."""
        for _ in range(tries):
            y, x, label = self.wait(target, what)
            self.click(y, x + 2, label)
            end = time.time() + 3
            while time.time() < end:
                if done(self.lines()):
                    return
                time.sleep(0.2)
        sys.exit(f'{what}: clicked {tries} times, nothing happened')

    def wait(self, pred, what, timeout=240):
        end = time.time() + timeout
        while time.time() < end:
            hit = pred(self.lines())
            if hit:
                return hit
            if not self.alive:
                break
            time.sleep(0.2)
        dump = '\n'.join(l.rstrip() for l in self.lines())
        sys.exit(f'timed out waiting for {what}; screen:\n{dump}')

    def close(self):
        self.alive = False
        try:
            os.kill(self.pid, 9)
        except ProcessLookupError:
            pass


CHIP = re.compile(r'● (working|waiting|stuck|zombie|done|failed|killed)\b')
NAME = re.compile(r'([A-Za-z0-9][^●▀▄█▌▐]*?)\s{2}● (working|waiting|stuck|zombie)\b')


def stage_rows(lines):
    return [(y, l) for y, l in enumerate(lines) if CHIP.search(l)]


def find(lines, needle):
    for y, l in enumerate(lines):
        x = l.find(needle)
        if x >= 0:
            return y, x
    return None


def record(out: Path):
    s = Session()
    try:
        ready = s.wait(lambda ls: find(ls, 'bypass permissions') or find(ls, 'trust this folder'), 'the prompt', 60)
        if 'trust' in s.lines()[ready[0]]:
            sys.exit(f'Claude Code does not trust {REPO} yet: run `claude` there once, accept, then re-run this.')
        time.sleep(1.5)
        s.mark('start')
        s.type(PROMPT)
        time.sleep(0.6)
        s.send('\r')
        s.wait(lambda ls: len(stage_rows(ls)) >= 3, 'three agents on stage')
        s.wait(lambda ls: find(ls, 'Waiting for'), 'main to go idle')  # a click while main streams is dropped
        time.sleep(3)  # let them get going: actions, tokens, a shout

        def working_name(ls):
            for y, l in enumerate(ls):
                m = NAME.search(l)
                if m:
                    return y, m.start(1), m.group(1).strip()
        s.click_until(working_name, lambda ls: find(ls, 'back to main'), 'an agent name')
        time.sleep(4)
        def back_button(ls):
            hit = find(ls, 'back to main')
            return hit and (*hit, 'back to main')
        s.click_until(back_button, lambda ls: not find(ls, 'back to main') and stage_rows(ls), 'back to main')
        time.sleep(2.5)

        stops = lambda ls: [(y, l.find('✖ stop'), 'stop') for y, l in enumerate(ls) if '✖ stop' in l and 'stop all' not in l]
        n = len(stops(s.lines()))
        s.click_until(lambda ls: (stops(ls) or [None])[-1], lambda ls: len(stops(ls)) < n, 'a stop button')
        s.wait(lambda ls: not stage_rows(ls) and not find(ls, 'click a name'), 'the stage to clear', 600)
        time.sleep(3)
        s.mark('end')
    finally:
        s.close()
        with gzip.open(out, 'wt') as f:  # kept on failure too, to see what went wrong
            json.dump({'cols': COLS, 'rows': ROWS, 'chunks': s.chunks, 'events': s.events}, f)
    return out

# ---------------------------------------------------------------- rendering

BG, FG = (37, 40, 52), (216, 222, 233)
ANSI = {'black': (40, 42, 54), 'red': (224, 82, 90), 'green': (123, 201, 111), 'brown': (229, 165, 10),
        'yellow': (229, 192, 123), 'blue': (97, 175, 239), 'magenta': (198, 120, 221), 'cyan': (86, 194, 214),
        'white': (216, 222, 233), 'brightblack': (110, 118, 140), 'brightred': (240, 113, 120),
        'brightgreen': (152, 224, 140), 'brightyellow': (240, 210, 140), 'brightblue': (130, 195, 250),
        'brightmagenta': (215, 150, 235), 'brightcyan': (120, 215, 230), 'brightwhite': (255, 255, 255)}
ACCENT = (255, 204, 64)
CW, CH, FS = 10, 22, 16.5
FONTS = '/System/Library/Fonts'
REG = ImageFont.truetype(f'{FONTS}/Menlo.ttc', FS, index=0)
BOLD = ImageFont.truetype(f'{FONTS}/Menlo.ttc', FS, index=1)
FALLBACK = [ImageFont.truetype(p, FS) for p in (f'{FONTS}/Apple Symbols.ttf', '/Library/Fonts/Arial Unicode.ttf') if os.path.exists(p)]
EMOJI = ImageFont.truetype(f'{FONTS}/Apple Color Emoji.ttc', 160)  # the only size its bitmaps come in
# Block and quadrant elements as (top-left, top-right, bottom-left, bottom-right), drawn as rectangles so the pixel art has no seams.
QUAD = {'▀': '1100', '▄': '0011', '█': '1111', '▌': '1010', '▐': '0101', '▘': '1000', '▝': '0100', '▖': '0010',
        '▗': '0001', '▛': '1110', '▜': '1101', '▙': '1011', '▟': '0111', '▚': '1001', '▞': '0110'}


SUBST = {'⏺': '●', '⏵': '▶'}  # no macOS font here has these: closest look-alikes


def color(c, default):
    if c == 'default':
        return default
    if c in ANSI:
        return ANSI[c]
    if re.fullmatch(r'[0-9a-fA-F]{6}', c):
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return default


_missing = {}


def font_for(ch, bold):
    f = BOLD if bold else REG
    for cand in [f, *FALLBACK]:
        key = (id(cand), ch)
        if key not in _missing:
            # Pillow has no glyph lookup: a glyph that draws like an unassigned code point is missing.
            _missing[key] = cand.getmask(ch).getbbox() == cand.getmask('\U000F0000').getbbox() and ch.strip() != ''
        if not _missing[key]:
            return cand
    return f


_emoji = {}


def emoji(ch):
    if ch not in _emoji:
        im = Image.new('RGBA', (200, 200))
        ImageDraw.Draw(im).text((0, 0), ch, font=EMOJI, embedded_color=True)
        box = im.getbbox()
        _emoji[ch] = im.crop(box).resize((CH - 4, CH - 4), Image.LANCZOS) if box else None
    return _emoji[ch]


def is_emoji(ch):
    return len(ch) >= 1 and (ord(ch[0]) >= 0x1F000 or ch[0] in '✅⏳⌛⚡⭐')


HOME = str(Path.home())


def tilde(row):
    """The recorder's home folder drawn as ~, so the GIF never shows whose machine made it."""
    row, short = list(row), len(os.path.dirname(HOME)) + 2  # '/Users/' plus a letter of the name
    i = 0
    while i < len(row):
        for home in (HOME, HOME.replace('/', '-')):  # the folder, and the dashed name Claude Code gives its project folders
            n = 0
            while n < len(home) and i + n < len(row) and row[i + n][0] == home[n]:
                n += 1
            # the whole of it, or its start cut short by '…', a wrap or the row's end
            if n == len(home) or (n >= short and (i + n == len(row) or not (row[i + n][0].isalnum() or row[i + n][0] in '-_.'))):
                row[i:i + n] = [('~', *row[i][1:])]
                row += [(' ', 'default', 'default', False, False, False)] * (n - 1)
                break
        i += 1
    return row


def draw_screen(rows):
    im = Image.new('RGB', (COLS * CW, ROWS * CH), BG)
    d = ImageDraw.Draw(im)
    for y, row in enumerate(map(tilde, rows)):
        assert Path(HOME).name not in ''.join(c[0] for c in row), 'the username would be drawn: extend tilde()'
        for x, (ch, fg, bg, bold, dim, rev) in enumerate(row):
            f, b = color(fg, FG), color(bg, BG)
            if rev:
                f, b = b, f
            if dim:
                f = tuple((a + c) // 2 for a, c in zip(f, b))
            px, py = x * CW, y * CH
            if b != BG:
                d.rectangle([px, py, px + CW - 1, py + CH - 1], fill=b)
            if not ch or ch == ' ':
                continue
            if ch in QUAD:
                hw, hh = CW // 2, CH // 2
                for i, on in enumerate(QUAD[ch]):
                    if on == '1':
                        qx, qy = px + (i % 2) * hw, py + (i // 2) * hh
                        d.rectangle([qx, qy, qx + (CW - hw if i % 2 else hw) - 1, qy + (CH - hh if i // 2 else hh) - 1], fill=f)
            elif is_emoji(ch):
                e = emoji(ch)
                if e:
                    im.paste(e, (px, py + 2), e)
            else:
                ch = SUBST.get(ch, ch)
                d.text((px, py + 2), ch, font=font_for(ch, bold), fill=f)
    return im


def timeline(rec):
    """Real-time instant for each output frame: 1x around clicks, sped up elsewhere."""
    ev = {e['kind']: e['t'] for e in rec['events'] if e['kind'] != 'click'}
    clicks = [e['t'] for e in rec['events'] if e['kind'] == 'click']
    start, end = ev['start'] - 0.8, ev.get('end', rec['chunks'][-1][0])  # a failed run has no end: show all of it
    slow = [(c - 1.2, c + 2.4) for c in clicks]
    slow_len = sum(b - a for a, b in slow)
    fast_len = (end - start) - slow_len
    k = max(1.0, fast_len / max(TARGET_S - slow_len - 2.5, 5))
    ts, t = [], start
    while t < end:
        ts.append(t)
        t += (1.0 if any(a <= t < b for a, b in slow) else k) / FPS
    ts += [end] * int(2.5 * FPS)  # hold the cleared stage
    return ts, k


CLICK_FX = 1.4  # seconds the pointer, ring and zoom stay after a click


def overlay(im, t, rec, top):
    """Pointer, pulse ring and a short zoom around each click."""
    for e in rec['events']:
        if e['kind'] != 'click':
            continue
        dt = t - e['t']
        if not -0.9 <= dt <= CLICK_FX:
            continue
        cx, cy = e['col'] * CW + CW // 2, (e['row'] - top) * CH + CH // 2
        # quick ramps, steady hold: a zoom that changes every frame redraws every pixel and bloats the GIF
        z = 1 + 0.4 * _bump(dt, -0.6, -0.35, 1.0, 1.25)
        if z > 1.001:
            w, h = im.size
            cw_, ch_ = w / z, h / z
            x0 = min(max(cx - cw_ / 2, 0), w - cw_)
            y0 = min(max(cy - ch_ / 2, 0), h - ch_)
            im = im.crop((int(x0), int(y0), int(x0 + cw_), int(y0 + ch_))).resize((w, h), Image.BILINEAR)
            cx, cy = (cx - x0) * z, (cy - y0) * z
        ov = Image.new('RGBA', im.size)
        d = ImageDraw.Draw(ov)
        if 0 <= dt <= 1.0:
            for k in (0, 0.25):
                p = dt - k
                if 0 <= p <= 0.75:
                    r = 8 + 46 * p
                    a = int(230 * (1 - p / 0.75))
                    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ACCENT + (a,), width=4)
            d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=ACCENT + (int(140 * max(0, 1 - dt)),))
        # arrow pointer, tip on the click
        s = 1.4
        arrow = [(0, 0), (0, 17), (4.5, 13), (7.5, 20), (10, 19), (7, 12), (12.5, 12)]
        pts = [(cx + px * s, cy + py * s) for px, py in arrow]
        d.polygon(pts, fill=(255, 255, 255, 255), outline=(20, 20, 20, 255))
        im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    return im


def _bump(t, a, b, c, d):
    if t <= a or t >= d:
        return 0.0
    if t < b:
        x = (t - a) / (b - a)
    elif t <= c:
        return 1.0
    else:
        x = (d - t) / (d - c)
    return x * x * (3 - 2 * x)


def render(rec, gif: Path):
    global COLS, ROWS
    COLS, ROWS = rec['cols'], rec['rows']
    chunks = rec['chunks']
    screen = Screen(COLS, ROWS)
    stream = pyte.ByteStream(screen)
    ts, k = timeline(rec)
    tmp = Path(tempfile.mkdtemp(prefix='conductor-demo-'))
    # a click that swaps the whole screen holds the old one until its effect ends, so the ring stays on what was clicked;
    # a stop click only changes its own lane
    holds = [(e['t'], e['t'] + CLICK_FX) for e in rec['events'] if e['kind'] == 'click' and e['label'] != 'stop']
    im, j = None, 0
    for i, t in enumerate(ts):
        upto = next((a for a, b in holds if a <= t < b), t)
        while j < len(chunks) and chunks[j][0] <= upto:
            stream.feed(chunks[j][1].encode('latin-1'))
            j += 1
        if im is None or screen.dirty:
            rows = [[(c.data, c.fg, c.bg, c.bold, c.blink, c.reverse) for c in (screen.buffer[y][x] for x in range(COLS))] for y in range(ROWS)]
            top = ROWS - VIEW
            im = draw_screen(rows).crop((0, top * CH, COLS * CW, ROWS * CH))
            screen.dirty.clear()
        overlay(im, t, rec, top).save(tmp / f'f{i:05d}.png')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(tmp / 'f%05d.png'),
                    '-vf', 'split[a][b];[a]palettegen=max_colors=64:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle',
                    str(gif)], check=True)
    shutil.rmtree(tmp)
    print(f'{gif}: {len(ts) / FPS:.1f}s, {gif.stat().st_size / 1e6:.2f} MB, idle sped up {k:.1f}x')


def selftest():
    sc = Screen(3, 1)
    pyte.ByteStream(sc).feed(b'\x1b[38;2;255;0;2;2mA\x1b[22mB\x1b[48;5;2mC')
    a, b, c = (sc.buffer[0][x] for x in range(3))
    assert (a.fg, a.blink, b.fg, b.blink, c.bg) == ('ff0002', True, 'ff0002', False, '00cd00'), (a, b, c)
    cell = lambda ch: (ch, 'default', 'default', False, False, False)
    row = tilde([cell(ch) for ch in f'x {HOME}/git y'])
    assert ''.join(c[0] for c in row).rstrip() == 'x ~/git y' and len(row) == len(HOME) + 8, row
    row = tilde([cell(ch) for ch in f'a {HOME[:-3]}… b'])  # a path the stage cut short still names the user
    assert ''.join(c[0] for c in row).rstrip() == 'a ~… b', row
    dashed = HOME.replace('/', '-')
    for text, want in ((f'{HOME[:-3]}', '~'), (f'tmp/{dashed}-git', 'tmp/~-git'), (f'{HOME[:-1]}X', f'{HOME[:-1]}X')):
        row = tilde([cell(ch) for ch in text])  # cut at the row's end; a project folder's dashed name; someone else's
        assert ''.join(c[0] for c in row).rstrip() == want, (text, row)


def main():
    selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='src', type=Path, help='a recording saved by an earlier run')
    ap.add_argument('--out', type=Path, default=REPO.parents[1] / 'docs/subagents-conductor/demo.gif')
    a = ap.parse_args()
    src = a.src or record(Path(tempfile.gettempdir()) / 'conductor-demo.json.gz')
    print('recording:', src)
    with gzip.open(src, 'rt') as f:
        render(json.load(f), a.out)


if __name__ == '__main__':
    main()
