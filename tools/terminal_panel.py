"""Reusable macOS-style terminal panel for 2D explainer Reels and Shorts.

Typewriter commands, line-by-line output, red/green highlights, 34-character wrap.
Copied from /workspace/shorts-template/2d-explainer-template/approved-short-terminal-nov30/
(approved Nov 30, 2026) and extended for render_2d_reel.py (InstaAuto Instagram/Facebook Reels,
user request Nov 30, 2026): repo font, command highlight, explicit output start time.
Draws only with PIL primitives: no image files are opened.
"""
from __future__ import annotations

import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

_HERE = os.path.dirname(os.path.abspath(__file__))
JB = os.path.join(_HERE, 'fonts', 'JetBrainsMono-Variable.ttf')
if not os.path.exists(JB):
    JB = '/usr/share/fonts/truetype/sand-box/google/JetBrains Mono/JetBrainsMono-VariableFont_wght.ttf'

# Palette (same family as the 2D Shorts template)
AMBER = (255, 200, 87)
GREEN = (61, 220, 151)
RED = (230, 57, 70)
WHITE = (255, 255, 255)
TERM_BG = (22, 22, 26)
TITLEBAR_BG = (38, 38, 44)
TITLEBAR_FG = (168, 168, 176)
DOT_RED, DOT_YELLOW, DOT_GREEN = (255, 95, 86), (255, 189, 46), (39, 201, 63)
PROMPT = (80, 200, 190)
CMD = (245, 245, 247)
OUT = (196, 196, 204)
HDR = (132, 132, 142)
MUTED = (96, 96, 108)
PULSE_RED = (255, 90, 90)

MAX_COLS = 34
FONT_SIZE = 36
LINE_H = 48
CPS = 24.0
LINE_DELAY = 0.10
TITLEBAR_H = 52
PAD_X, PAD_Y = 28, 22
WIN_W, WIN_H = 1000, 820
DEFAULT_TITLE = 'prod-cluster  —  zsh  —  kubectl'

HL_COLORS = {
    'red': PULSE_RED,
    'error': PULSE_RED,
    'green': GREEN,
    'ok': GREEN,
    'success': GREEN,
    'amber': AMBER,
}

_jb: dict = {}


def FJ(size, weight=600):
    k = (size, weight)
    if k not in _jb:
        f = ImageFont.truetype(JB, size)
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        _jb[k] = f
    return _jb[k]


def wrap_cols(text, max_cols=MAX_COLS, hanging=0):
    """Wrap text to max_cols characters. Continuation lines start with `hanging` spaces.

    Lines that already fit are left unchanged, including leading spaces.
    Newlines in `text` are treated as hard breaks. A single token longer than
    max_cols is hard-split. Returns a list of lines, each <= max_cols.
    """
    out = []
    hang = ' ' * max(0, hanging)
    hang_w = len(hang)
    for raw in str(text).split('\n'):
        if len(raw) <= max_cols:
            out.append(raw)
            continue
        words = raw.split(' ')
        # preserve leading spaces as an initial indent on the first line
        lead = 0
        while words and words[0] == '':
            lead += 1
            words.pop(0)
        first_indent = ' ' * lead
        cur = first_indent
        first = True
        for w in words:
            token = w
            prefix = cur if cur else (first_indent if first else hang)
            # space between words, unless this is the start of the line
            starter = prefix if prefix.endswith(' ') or prefix == '' or first and prefix == first_indent and not cur.strip() else prefix + (' ' if prefix and not prefix.endswith(' ') and token else '')
            # rebuild more simply
            if cur == first_indent and not cur.strip() and first:
                piece = first_indent + token
            elif cur == '':
                piece = (hang if not first else first_indent) + token
            else:
                piece = cur + (' ' if not cur.endswith(' ') else '') + token
            if len(piece) <= max_cols:
                cur = piece
            else:
                if cur.strip() or cur == first_indent and cur.strip():
                    if cur != first_indent or cur.strip():
                        out.append(cur.rstrip() if False else cur)
                # token itself may be longer than the remaining width
                room = max_cols - (hang_w if not first or out else lead)
                if room < 1:
                    room = max_cols
                buf = token
                # first attempt: if the token alone with indent fits on a new line
                start = first_indent if first and not out else hang
                while buf:
                    if len(start + buf) <= max_cols:
                        cur = start + buf
                        buf = ''
                    else:
                        take = max_cols - len(start)
                        if take < 1:
                            take = max_cols
                            start = ''
                        out.append(start + buf[:take])
                        buf = buf[take:]
                        start = hang
                        cur = start
                        first = False
                first = False
                continue
            first = False
        if cur != '' or not out:
            out.append(cur)
    return [ln[:max_cols] if len(ln) > max_cols else ln for ln in out]


def check_widths(*lines, max_cols=MAX_COLS):
    """Raise ValueError if any line is longer than max_cols."""
    flat = []
    for item in lines:
        if isinstance(item, (list, tuple)):
            flat.extend(item)
        else:
            flat.append(item)
    bad = [s for s in flat if len(s) > max_cols]
    if bad:
        raise ValueError(f'line over {max_cols} chars: {bad!r}')
    return True


def height_for(nlines, extra=40):
    """Window height that fits n terminal rows with padding."""
    return TITLEBAR_H + PAD_Y + nlines * LINE_H + extra


def typed(text, t, t0, cps=CPS):
    """Typewriter: return (shown, done, done_at)."""
    if t < t0:
        return '', False, t0
    n = min(len(text), max(0, int((t - t0) * cps)))
    done = n >= len(text)
    done_at = t0 + (len(text) / cps if text else 0)
    return text[:n], done, done_at


def appear_n(nlines, t, t0, delay=LINE_DELAY):
    """Reveal nlines one by one starting at t0. Return (visible_count, done, done_at)."""
    if t < t0:
        return 0, False, t0
    n = min(nlines, int((t - t0) / delay) + 1)
    done = n >= nlines
    done_at = t0 + max(0, nlines - 1) * delay
    return n, done, done_at


def pulse(t, period=1.15):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / period)


def _hl_color(spec):
    if spec is None:
        return None
    if isinstance(spec, str):
        return HL_COLORS[spec]
    if isinstance(spec, (tuple, list)) and len(spec) >= 3:
        return tuple(spec[:3])
    if isinstance(spec, tuple) and len(spec) == 1 and isinstance(spec[0], tuple):
        return spec[0]
    return spec


def term_window_chrome(h=None, w=None, title=DEFAULT_TITLE):
    """Empty dark macOS terminal chrome (traffic lights + title bar)."""
    h = h or WIN_H
    w = w or WIN_W
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((8, 12, w - 2, h - 2), radius=22, fill=(0, 0, 0, 130))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 8, h - 10), radius=18, fill=TERM_BG + (255,), outline=(58, 58, 68, 255), width=2)
    tb = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(tb)
    td.rounded_rectangle((0, 0, w - 8, h - 10), radius=18, fill=TITLEBAR_BG + (255,))
    td.rectangle((0, 28, w - 8, h - 10), fill=TERM_BG + (255,))
    td.rectangle((0, 18, w - 8, TITLEBAR_H), fill=TITLEBAR_BG + (255,))
    im.alpha_composite(tb)
    d = ImageDraw.Draw(im)
    for i, col in enumerate((DOT_RED, DOT_YELLOW, DOT_GREEN)):
        cx = 28 + i * 28
        cy = TITLEBAR_H // 2
        d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=col + (255,))
    tf = FJ(20, 500)
    tw = tf.getlength(title)
    d.text(((w - 8 - tw) / 2, (TITLEBAR_H - 20) / 2 - 1), title, font=tf, fill=TITLEBAR_FG + (255,))
    return im


def draw_terminal(rows, t, h=None, w=None, title=DEFAULT_TITLE):
    """Paint a list of row dicts into a terminal window.

    Each row: {parts: [(text, color, weight)], highlight?: bool, hl_color?: RGB, cursor?: bool}
    Highlights are composited onto the dark window first, then text is drawn on top
    so the key line stays readable when the panel is viewed on its own.
    """
    h = h or WIN_H
    w = w or WIN_W
    im = term_window_chrome(h, w, title=title)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    font = FJ(FONT_SIZE, 600)
    font_b = FJ(FONT_SIZE, 700)
    x0 = PAD_X
    y = TITLEBAR_H + PAD_Y
    for row in rows:
        parts = row.get('parts') or []
        if row.get('highlight'):
            col = _hl_color(row.get('hl_color')) or AMBER
            a = 55 + int(40 * pulse(t))
            y1 = y - 4
            y2 = y + LINE_H - 8
            textw = sum(FJ(FONT_SIZE, p[2] if len(p) > 2 else 600).getlength(p[0]) for p in parts)
            od.rounded_rectangle((x0 - 8, y1, min(w - 20, x0 + textw + 16), y2), 10, fill=col + (a,), outline=col + (220,), width=2)
        y += LINE_H
        if y > h - 30:
            break
    im.alpha_composite(overlay)
    d = ImageDraw.Draw(im, 'RGBA')
    y = TITLEBAR_H + PAD_Y
    cursor_on = (int(t * 2) % 2) == 0  # 2 Hz blink
    for row in rows:
        parts = row.get('parts') or []
        x = x0
        for part in parts:
            txt, col, weight = part[0], part[1], part[2] if len(part) > 2 else 600
            f = font_b if weight >= 700 else font
            d.text((x, y), txt, font=f, fill=col + ((255,) if len(col) == 3 else ()))
            x += f.getlength(txt)
        if row.get('cursor') and cursor_on:
            ch = int(FONT_SIZE * 0.9)
            d.rectangle((x + 2, y + 4, x + 2 + 18, y + 4 + ch), fill=CMD + (255,))
        y += LINE_H
        if y > h - 30:
            break
    return im


class Beat:
    """One terminal beat: type a command, then reveal the output line by line.

    command: str or list of lines (wrapped argv; the first line is typed after '$  ')
    output:  list of output lines (will be width-checked; pass wrap_cols(...) if needed)
    highlights: {output_index: 'red'|'green'|RGB}  — 0-based index into `output`
    """

    def __init__(self, command, output=None, highlights=None, cps=CPS, delay=LINE_DELAY,
                 out_gap=0.12, title=DEFAULT_TITLE, height=None, cmd_highlight=None):
        if isinstance(command, str):
            command = [command]
        self.command = list(command)
        self.output = list(output or [])
        self.highlights = dict(highlights or {})
        self.cps = cps
        self.delay = delay
        self.out_gap = out_gap
        self.title = title
        self.cmd_highlight = cmd_highlight   # e.g. 'green' for the fix command, shown once it is typed
        n = 1 + max(0, len(self.command) - 1) + len(self.output)
        self.height = height or height_for(n)
        check_widths(*self.command, *self.output)

    def rows(self, t, t0, out_at=None):
        """Visible rows at time t, with this beat starting at t0.

        out_at: absolute time the output starts (default: right after the command is typed).
        """
        rows = []
        first = self.command[0]
        shown, done, done_at = typed(first, t, t0, self.cps)
        cur = (not done) and (t >= t0)
        chl = _hl_color(self.cmd_highlight) if (done and self.cmd_highlight) else None
        rows.append({'parts': [('$  ', PROMPT, 700), (shown, CMD, 700 if chl else 600)], 'cursor': cur,
                     'highlight': chl is not None, 'hl_color': chl or AMBER})
        if not done:
            return rows
        for extra in self.command[1:]:
            text = extra if extra.startswith(' ') else '   ' + extra
            rows.append({'parts': [(text, CMD, 700 if chl else 600)], 'highlight': chl is not None, 'hl_color': chl or AMBER})
        n, _odone, _ = appear_n(len(self.output), t, done_at + self.out_gap if out_at is None else out_at, self.delay)
        for i, line in enumerate(self.output[:n]):
            spec = self.highlights.get(i)
            color = OUT
            weight = 600
            hl = None
            if spec is not None:
                hl = _hl_color(spec)
                color = hl
                weight = 700
            rows.append({
                'parts': [(line, color, weight)],
                'highlight': spec is not None,
                'hl_color': hl or AMBER,
            })
        return rows

    def render(self, t, t0, h=None, out_at=None):
        """RGBA image of this beat at time t (t0 = command start)."""
        return draw_terminal(self.rows(t, t0, out_at), t, h=h or self.height, title=self.title)


if __name__ == '__main__':
    import os, sys
    # Demo still: a completed describe-style beat, for a quick module render check.
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, 'out', 'module-still.png')
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    beat = Beat(
        command=['kubectl describe pod web-7d9f8-x2n'],
        output=[
            'Events:',
            '  Normal   Pulling  Pulling image',
            '                  "nginx:lates"',
            '  Warning  Failed   Failed to pull',
            '                  "nginx:lates":',
            '                  not found',
            '  Warning  Failed   Error:',
            '                  ErrImagePull',
            '  Warning  Failed   Error:',
            '                  ImagePullBackOff',
        ],
        highlights={2: 'red', 4: 'red', 7: 'red', 9: 'red'},
        cps=26, delay=0.06, out_gap=0.08, height=740,
    )
    # far enough in the future that typing + output are complete
    beat.render(30.0, 0.0).save(out)
    print('wrote', out)
