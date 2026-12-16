"""K4Coding Academy isometric scene engine. Copied from /workspace/k4a/iso.py (Dec 16 2026) for the isometric Reel template; adapter at the bottom.

Used by k2d.py only when a scene panel is ('iso', {...}) AND the template flag
K2D_TEMPLATE is 'isometric' or 'mix'. The default 2D template never imports this.
Flat vector only: every object is drawn with PIL polygons/ellipses, no image files.
Scene types: datacenter, cluster, metric, pipeline (see TEMPLATES.md).
"""
import math, os
from PIL import Image, ImageDraw
from iso_base import *

SS = 2                      # supersampling for clean anti-aliased edges
C30 = math.cos(math.radians(30))
TEAL = (38, 178, 150); NAVY = (24, 44, 84); SLATE = (52, 74, 118); VIO = (120, 92, 220)
REDC = (230, 57, 70); GRN = (61, 220, 151); AMB = (255, 200, 87); BLU = (60, 120, 230)

def shade(c, f): return tuple(max(0, min(255, int(v * f))) for v in c[:3])
def mixc(a, b, k): k = clamp(k); return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))

_bg = {}
def background(top, bot):
    k = (top, bot)
    if k not in _bg:
        g = Image.new('RGBA', (1, H))
        for y in range(H): g.putpixel((0, y), mixc(top, bot, y / H) + (255,))
        _bg[k] = g.resize((W, H))
    return _bg[k].copy()

class Stage:
    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox * SS, oy * SS, s * SS
        self.im = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im, 'RGBA'); self.q = []; self.labels = []; self.over = []
    def P(self, x, y, z=0.0): return (self.ox + (x - y) * C30 * self.s, self.oy + (x + y) * 0.5 * self.s - z * self.s)
    def P1(self, x, y, z=0.0): p = self.P(x, y, z); return (p[0] / SS, p[1] / SS)
    def add(self, depth, fn): self.q.append((depth, len(self.q), fn))
    def flush(self):
        for _, _, fn in sorted(self.q, key=lambda e: (e[0], e[1])): fn()
        self.q = []
    def poly(self, pts, fill): self.d.polygon([self.P(*p) for p in pts], fill=fill)
    def line(self, a, b, fill, w=2): self.d.line([self.P(*a), self.P(*b)], fill=fill, width=int(w * SS))
    # ---- primitives
    def box(self, x, y, z, w, dp, h, col, a=255, edge=True):
        top = [(x, y, z + h), (x + w, y, z + h), (x + w, y + dp, z + h), (x, y + dp, z + h)]
        lf = [(x, y + dp, z), (x + w, y + dp, z), (x + w, y + dp, z + h), (x, y + dp, z + h)]
        rf = [(x + w, y, z), (x + w, y + dp, z), (x + w, y + dp, z + h), (x + w, y, z + h)]
        self.poly(lf, col + (a,)); self.poly(rf, shade(col, 0.68) + (a,)); self.poly(top, shade(col, 1.22) + (a,))
        if edge:
            e = shade(col, 1.55) + (min(255, a),)
            self.line((x, y + dp, z + h), (x + w, y + dp, z + h), e, 2); self.line((x + w, y, z + h), (x + w, y + dp, z + h), e, 2)
            self.line((x + w, y + dp, z), (x + w, y + dp, z + h), e, 1.5)
    def floor(self, x0, y0, x1, y1, col=NAVY, grid=1.0):
        self.box(x0, y0, -0.35, x1 - x0, y1 - y0, 0.35, col, edge=True)
        g = shade(col, 1.6) + (90,)
        xx = x0 + grid
        while xx < x1 - 1e-6: self.line((xx, y0, 0), (xx, y1, 0), g, 1); xx += grid
        yy = y0 + grid
        while yy < y1 - 1e-6: self.line((x0, yy, 0), (x1, yy, 0), g, 1); yy += grid
    def server(self, x, y, t, col=TEAL, h=2.2, bad=0.0, seed=0):
        c = mixc(col, REDC, bad)
        self.box(x, y, 0, 1, 1, h, shade(c, 0.85))
        n = 5
        for k in range(n):
            z = 0.25 + k * (h - 0.4) / n
            self.line((x + 0.08, y + 1, z), (x + 0.92, y + 1, z), shade(c, 0.45) + (255,), 3)
            self.line((x + 1, y + 0.08, z), (x + 1, y + 0.92, z), shade(c, 0.35) + (255,), 3)
            for j in range(3):
                on = math.sin(t * (5 + j * 1.7 + seed) + k * 1.3 + j) > -0.2
                lc = (REDC if bad > 0.5 else GRN) if on else shade(c, 0.5)
                px, py = self.P(x + 0.62 + j * 0.11, y + 1, z + 0.17); r = 0.045 * self.s
                self.d.ellipse([px - r, py - r, px + r, py + r], fill=lc + (255,))
    def db(self, cx, cy, t, col=BLU, r=0.75, h=1.6, bad=0.0):
        c = mixc(col, REDC, bad * 0.6); a = 1.2247 * r * self.s; b = 0.7071 * r * self.s
        bx, by = self.P(cx, cy, 0); tx_, ty = self.P(cx, cy, h)
        self.d.ellipse([bx - a, by - b, bx + a, by + b], fill=shade(c, 0.6) + (255,))
        self.d.rectangle([bx - a, ty, bx + a, by], fill=shade(c, 0.8) + (255,))
        self.d.rectangle([bx, ty, bx + a, by], fill=shade(c, 0.66) + (255,))
        for k in (1, 2):
            yy = by - (by - ty) * k / 3
            self.d.arc([bx - a, yy - b, bx + a, yy + b], 0, 180, fill=shade(c, 1.4) + (255,), width=int(3 * SS))
        self.d.ellipse([tx_ - a, ty - b, tx_ + a, ty + b], fill=shade(c, 1.25) + (255,), outline=shade(c, 1.6) + (255,), width=int(2 * SS))
    def monitor(self, x, y, t, col=SLATE, scr=(80, 200, 255), bad=0.0):
        self.box(x + 0.3, y + 0.35, 0, 0.4, 0.3, 0.12, shade(col, 0.9))
        self.box(x + 0.45, y + 0.45, 0.12, 0.1, 0.1, 0.45, shade(col, 0.8), edge=False)
        z0, z1 = 0.5, 1.25; yy = y + 0.55
        self.poly([(x, yy, z0), (x + 1, yy, z0), (x + 1, yy, z1), (x, yy, z1)], shade(col, 1.1) + (255,))
        sc = mixc(scr, REDC, bad)
        if bad > 0.5 and math.sin(t * 14) < 0: sc = shade(sc, 0.55)
        self.poly([(x + 0.07, yy + 0.01, z0 + 0.07), (x + 0.93, yy + 0.01, z0 + 0.07), (x + 0.93, yy + 0.01, z1 - 0.07), (x + 0.07, yy + 0.01, z1 - 0.07)], sc + (255,))
    def lb(self, x, y, t, col=VIO):
        self.box(x, y, 0, 1.6, 1.4, 0.55, col)
        z = 0.56; cx, cy = x + 0.8, y + 0.7
        for s_ in (-1, 1):
            self.line((cx - 0.5, cy + s_ * 0.25, z), (cx + 0.5, cy + s_ * 0.25, z), (255, 255, 255, 230), 4)
            tip = cx + 0.55 * s_
            self.poly([(tip, cy + s_ * 0.25, z), (tip - 0.18 * s_, cy + s_ * 0.25 - 0.13, z), (tip - 0.18 * s_, cy + s_ * 0.25 + 0.13, z)], (255, 255, 255, 230))
    def pod(self, x, y, t, col=TEAL, bad=0.0, z=0.0, size=0.7):
        jit = math.sin(t * 40) * 0.04 * bad
        c = mixc(col, REDC, bad)
        self.box(x + jit, y, z, size, size, size, c)
        px, py = self.P(x + jit + size / 2, y + size / 2, z + size); r = 0.17 * self.s
        pts = [(px + r * math.cos(math.radians(60 * k + 30)) * 1.2, py + r * math.sin(math.radians(60 * k + 30)) * 0.62) for k in range(6)]
        self.d.polygon(pts, outline=(255, 255, 255, 235), width=int(3 * SS))
    def packet(self, x, y, z, col, a=255, size=0.24):
        px, py = self.P(x, y, z + size / 2); r = 0.42 * self.s
        self.d.ellipse([px - r, py - r * 0.75, px + r, py + r * 0.75], fill=col + (int(60 * a / 255),))
        self.box(x - size / 2, y - size / 2, z, size, size, size, col, a=a, edge=False)
    def path(self, pts, col=(150, 190, 255), a=80):
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]; L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / 0.25))
            for k in range(0, n, 2):
                self.line((x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, 0.02), (x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n, 0.02), col + (a,), 3)
    def label(self, x, y, z, text, col, t, at=0.0, fg=None, align=None):
        self.labels.append((self.P1(x, y, z), text, col, at, fg, align))

def along(pts, u):
    seg = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    L = sum(seg); d = clamp(u) * L
    for i, s_ in enumerate(seg):
        if d <= s_ or i == len(seg) - 1:
            k = d / s_ if s_ else 0; return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k)
        d -= s_

def flow(st, pts, t, col, speed=0.9, n=3, z=0.25, stop=None, bad=0.0):
    st.add(-1, lambda: st.path(pts))
    for k in range(n):
        u = (t * speed + k / n) % 1.0
        if stop is not None and bad > 0.5 and u > stop: continue
        x, y = along(pts, u); cc = mixc(col, REDC, bad)
        st.add(x + y + 0.01, lambda x=x, y=y, cc=cc: st.packet(x, y, z, cc))

def billboard(c, st, x0, x1, y, z0, z1, text, t, at, flash=True):
    """Vertical red banner standing in the iso world, text sheared onto its plane."""
    if t < at: return
    p = back((t - at) / 0.35)
    s = st.s / SS; wpx = (x1 - x0) * s; hpx = (z1 - z0) * s * p
    fnt = F('Black', 54)
    while fnt.getlength(text) > wpx - 40 and fnt.size > 22: fnt = F('Black', fnt.size - 2)
    pl = Image.new('RGBA', (int(wpx), max(2, int(hpx))), (0, 0, 0, 0)); d = ImageDraw.Draw(pl)
    lit = (not flash) or math.sin((t - at) * 11) > -0.35
    bg = REDC if lit else shade(REDC, 0.62)
    d.rounded_rectangle([0, 0, pl.width - 1, pl.height - 1], 18, fill=bg + (255,), outline=(255, 230, 230, 255), width=5)
    tl = text_layer(text, fnt, (255, 255, 255)); pl.alpha_composite(tl, (int((pl.width - tl.width) / 2), max(0, int((pl.height - tl.height) / 2))))
    ow, oh = int(wpx * C30) + 2, int(pl.height + 0.5 * wpx) + 2
    sh = pl.transform((ow, oh), Image.AFFINE, (1 / C30, 0, 0, -0.5 / C30, 1, 0), resample=Image.BICUBIC)
    px, py = st.P1(x0, y, z1 - (z1 - z0) * (1 - p) / 2)
    c.alpha_composite(sh, (int(px), int(py)))

# ---------------- scene builders
def sc_datacenter(st, sp, t, c):
    fail = bad_of(t, sp)
    st.add(-10, lambda: st.floor(-0.6, -0.6, 9.8, 4.9))
    ys = [0.0, 1.7, 3.4]
    for i, y in enumerate(ys):
        st.add(0 + y + 0.5, lambda y=y: st.monitor(0, y, t, bad=fail))
        st.add(5.8 + y + 1, lambda y=y, i=i: st.server(5.8, y, t, bad=clamp(fail * 1.4 - i * 0.2), seed=i))
    st.add(2.6 + 1.2 + 1, lambda: st.lb(2.6, 1.2, t))
    st.add(8.6 + 2.0, lambda: st.db(8.6, 2.0, t, bad=fail))
    for i, y in enumerate(ys):
        flow(st, [(0.6, y + 0.6), (2.6, 1.9)], t + i * 0.2, GRN, 0.8, 2)
        flow(st, [(4.2, 1.9), (5.8, y + 0.5)], t + i * 0.33, GRN, 1.1, 2, stop=0.7, bad=fail)
        if fail < 0.5: flow(st, [(6.8, y + 0.5), (8.0, 2.0)], t + i * 0.27, (120, 200, 255), 1.0, 2)
    st.label(1.4, 3.0, 1.5, 'USERS', CYAN, t, 0.3)
    st.label(3.4, 1.9, 0.9, 'LOAD BALANCER', VIOLET, t, 0.45)
    st.label(6.3, 0.0, 2.75, sp.get('svc', 'CHECKOUT'), REDC if fail > 0.5 else GRN, t, 0.6, fg=WHITE if fail > 0.5 else None)
    st.label(8.6, 2.0, 2.1, 'DATABASE', CYAN, t, 0.75)
    if fail > 0.5:
        for i, y in enumerate(ys):
            st.over.append(('x', st.P1(5.8, y + 0.5, 1.2), t - sp['fail_at'] - i * 0.12))
    bb = sp.get('banner')
    if bb and fix_of(t, sp) < 0.5:
        st.over.append(('bill', (2.0, 6.8, -0.6, 2.85, 3.9), bb[0], bb[1]))
        if len(bb) > 3: st.over.append(('bill', (2.0, 6.8, -0.6, 2.85, 3.9), bb[2], bb[3]))

def sc_cluster(st, sp, t, c):
    crash = sp.get('crash_at', 99)
    st.add(-10, lambda: st.floor(-0.6, -0.6, 8.6, 5.0, col=(26, 52, 104)))
    st.add(-9, lambda: st.box(0.2, 0.2, 0, 3.4, 4.2, 0.18, (44, 84, 150)))
    st.add(-9, lambda: st.box(4.4, 0.2, 0, 3.4, 4.2, 0.18, (44, 84, 150)))
    n_bad = 0
    for node, x0 in enumerate((0.2, 4.4)):
        for j in range(3):
            k = node * 3 + j; at = crash + k * 0.16; b = clamp((t - at) / 0.25) * (1 - clamp((t - sp.get('fix_at', 99) - k * 0.12) / 0.25)); n_bad += b > 0.5
            px, py = x0 + 0.45 + (j % 2) * 1.5, 0.6 + j * 1.25
            pop = back((t - 0.15 - k * 0.07) / 0.4)
            if pop <= 0.01: continue
            st.add(px + py + 1, lambda px=px, py=py, b=b, pop=pop: st.pod(px, py, t, bad=b, z=0.18 + (1 - pop) * 1.5, size=0.9))
            if b > 0.5: st.over.append(('ring', st.P1(px + 0.45, py + 0.45, 1.6), t - at))
    st.add(-0.5, lambda: st.lb(-0.4, 5.4 - 0.2, t, col=(80, 70, 180)) if False else None)
    flow(st, [(3.9, 4.9), (3.9, 2.4), (1.4, 2.4)], t, GRN if n_bad < 3 else REDC, 0.9, 3, stop=0.8, bad=1.0 if n_bad >= 3 else 0)
    flow(st, [(3.9, 4.9), (3.9, 2.4), (5.6, 2.4)], t + 0.4, GRN if n_bad < 3 else REDC, 0.9, 3, stop=0.8, bad=1.0 if n_bad >= 3 else 0)
    st.label(1.9, 4.6, 0.2, 'NODE 1', CYAN, t, 0.2); st.label(6.1, 4.6, 0.2, 'NODE 2', CYAN, t, 0.3)
    ready = 6 - n_bad
    st.label(8.4, 2.4, 0.3, f"{sp.get('svc','checkout')}   {ready}/6 READY", GRN if ready == 6 else REDC, t, 0.4, fg=WHITE if ready < 6 else None)
    if n_bad >= 3: st.label(3.6, 0.6, 3.4, sp.get('status', 'CrashLoopBackOff'), REDC, t, crash + 0.4, fg=WHITE)

def sc_metric(st, sp, t, c):
    drop = sp.get('drop_at', 99); n = 9
    st.add(-10, lambda: st.floor(-0.6, -0.6, n * 0.9 + 0.4, 1.7))
    base = [2.6, 2.8, 2.5, 2.9, 2.7, 3.0, 2.8, 2.9, 2.7]
    for i in range(n):
        g = eo3((t - 0.1 - i * 0.05) / 0.45)
        k = (clamp((t - drop - (i - 4) * 0.07) / 0.25) * (1 - clamp((t - sp.get('fix_at', 99) - (i - 4) * 0.07) / 0.25))) if i >= 4 else 0
        h = max(0.08, (base[i] * (1 - k) + 0.12 * k) * g + 0.02 * math.sin(t * 3 + i))
        col = REDC if k > 0.2 else GRN
        st.add(i * 0.9 + 0.6, lambda i=i, h=h, col=col: st.box(i * 0.9, 0.5, 0, 0.62, 0.62, h, col))
    st.label(n * 0.45, 0.5, 3.7, sp.get('metric', 'ORDERS / MIN'), CYAN, t, 0.2)
    if t > drop + 0.1 and fix_of(t, sp) < 0.5:
        st.label(n * 0.9 - 0.2, 0.5, 4.2, sp.get('delta', '-98%'), REDC, t, drop + 0.1, fg=WHITE)
        st.over.append(('arrow', st.P1(n * 0.9 - 1.6, 0.5, 3.6), t - drop))

PIPE_KINDS = ('user', 'lb', 'server', 'db', 'pod')
def _sc_pipeline_v1(st, sp, t, c):
    nodes = sp['nodes']; gap = 2.2; L = (len(nodes) - 1) * gap
    st.add(-10, lambda: st.floor(-0.6, -0.6, L + 1.8, 2.0))
    for i, (kind, lab, col) in enumerate(nodes):
        x = i * gap; bad = clamp((t - sp.get('fail_at', 99)) / 0.3) if i == sp.get('fail_idx', -1) else 0
        fn = {'user': lambda x=x, b=bad: st.monitor(x, 0.2, t, bad=b), 'lb': lambda x=x: st.lb(x - 0.3, 0.0, t),
              'server': lambda x=x, b=bad: st.server(x, 0.2, t, h=1.8, bad=b), 'db': lambda x=x, b=bad: st.db(x + 0.5, 0.7, t, r=0.6, h=1.3, bad=b),
              'pod': lambda x=x, b=bad: st.pod(x + 0.1, 0.3, t, bad=b, size=0.8)}[kind]
        st.add(x + 1.2, fn); st.label(x + 0.5, 0.7, 2.4, lab, C2(col), t, 0.2 + i * 0.12)
        if i: flow(st, [((i - 1) * gap + 1.0, 0.7), (x, 0.7)], t + i * 0.3, GRN, 0.9, 2)

def C2(c): return {'red': REDC, 'green': GRN, 'amber': AMB, 'cyan': CYAN, 'violet': VIOLET}.get(c, c) if isinstance(c, str) else c

LAYOUT = {  # type: (builder, origin x, origin y, px per unit)
    'datacenter': (sc_datacenter, 1000, 365, 84),
    'cluster': (sc_cluster, 1040, 360, 80),
    'metric': (sc_metric, 990, 500, 88),
    'pipeline': (_sc_pipeline_v1, 760, 560, 78),
}

def draw_over(c, st, t):
    d = ImageDraw.Draw(c, 'RGBA')
    for o in st.over:
        if o[0] == 'bill':
            x0, x1, y, z0, z1 = o[1]; billboard(c, st, x0, x1, y, z0, z1, o[2], t, o[3])
        elif o[0] == 'x':
            (x, y), lt = o[1], o[2]
            if lt <= 0: continue
            q = back(lt / 0.3) * 26; d.line([(x - q, y - q), (x + q, y + q)], fill=WHITE + (255,), width=9); d.line([(x - q, y + q), (x + q, y - q)], fill=WHITE + (255,), width=9)
            d.line([(x - q, y - q), (x + q, y + q)], fill=REDC + (255,), width=5); d.line([(x - q, y + q), (x + q, y - q)], fill=REDC + (255,), width=5)
        elif o[0] == 'ring':
            (x, y), lt = o[1], o[2]
            if lt <= 0: continue
            a0 = (lt * 540) % 360; r = 26
            d.arc([x - r, y - r * 0.8, x + r, y + r * 0.8], a0, a0 + 280, fill=REDC + (255,), width=7)
        elif o[0] == 'check':
            (x, y), lt = o[1], o[2]
            if lt <= 0: continue
            q = back(lt / 0.3) * 26
            for w_, cc_ in ((14, WHITE), (8, GRN)): d.line([(x - q, y), (x - q * .3, y + q * .7), (x + q, y - q * .7)], fill=cc_ + (255,), width=w_)
        elif o[0] == 'dash': draw_dash(c, st, *o[1:])
        elif o[0] == 'arrowr':
            (x, y), lt = o[1], o[2]
            if lt <= 0: continue
            p = eo3(lt / 0.4) * 70; d.line([(x - p, y), (x + p, y)], fill=GRN + (255,), width=20); d.polygon([(x + p - 6, y - 40), (x + p - 6, y + 40), (x + p + 44, y)], fill=GRN + (255,))
        elif o[0] == 'arrow':
            (x, y), lt = o[1], o[2]
            if lt <= 0: continue
            p = eo3(lt / 0.5); y1 = y + 230 * p
            d.line([(x, y), (x, y1)], fill=REDC + (255,), width=22); d.polygon([(x - 44, y1 - 10), (x + 44, y1 - 10), (x, y1 + 50)], fill=REDC + (255,))
    for (x, y), text, col, at, fg, align in st.labels:
        q = back((t - at) / 0.35)
        if q <= 0.01: continue
        pl = pill(text, F('ExtraBold', 30), fg or (20, 30, 45), col + (255,), padx=22, pady=8)
        paste_t(c, pl, x + (pl.width / 2 + 6 if align == 'l' else 0), y - (30 if align != 'l' else 0), q)

def header(c, s, t, tx):
    paste_t(c, tx['tag'], 90 + tx['tag'].width / 2, 95, back((t - 0.1) / 0.35))
    wp = eo3((t - 0.2) / 0.5); hd = tx['head']
    if wp > 0: c.alpha_composite(hd.crop((0, 0, max(1, int(hd.width * wp)), hd.height)), (90, 160))
    if tx['sub']:
        sa = clamp((t - 0.6) / 0.4); sy = 160 + hd.height + 2
        paste_t(c, tx['sub'], 90 + tx['sub'].width / 2, sy + tx['sub'].height / 2 + (1 - sa) * 12, 1, 0, sa)

def render(s, t, idx, tx):
    sp = dict(s['panel'][1], _dur=s['t1'] - s['t0']); typ = sp['type']
    if typ in REG:
        fn, extf = REG[typ]; ox, oy, sc = fit(extf(sp))
    else: fn, ox, oy, sc = LAYOUT[typ]
    push = 1.0 + 0.025 * clamp(t / max(0.5, s['t1'] - s['t0']))        # slow camera push-in
    ox = ox + sp.get('dx', 0); oy = oy + sp.get('dy', 0)
    c = background((10, 20, 44), (22, 40, 78))
    st = Stage(ox, oy, sc * push * sp.get('zoom', 1.0)); fn(st, sp, t, c); st.flush()
    stage = st.im.reduce(SS)   # 2x box-filter supersample (fast)
    p = eo3(t / 0.45)
    if p < 1:
        a = stage.getchannel('A').point(lambda v: int(v * p)); stage.putalpha(a)
    c.alpha_composite(stage, (0, int((1 - p) * 50)))
    draw_over(c, st, t)
    header(c, s, t, tx)
    return c

# =====================================================================
# Extended scene types (Dec 16): shared state helpers, decals, new builders.
# State model for every type: normal -> fail_at (red, X, blocked packets) -> fix_at (green, FIXED pill).
# =====================================================================
def bad_of(t, sp):
    f = clamp((t - sp.get('fail_at', 99)) / 0.3); x = clamp((t - sp.get('fix_at', 99)) / 0.3); return f * (1 - x)
def fix_of(t, sp): return clamp((t - sp.get('fix_at', 99)) / 0.3)
def state_pill(st, sp, t, x, y, z):
    if fix_of(t, sp) > 0.5: st.label(x, y, z, sp.get('fixed_label', 'FIXED'), GRN, t, sp.get('fix_at', 99))
    elif bad_of(t, sp) > 0.5 and sp.get('fail_label'): st.label(x, y, z, sp['fail_label'], REDC, t, sp['fail_at'], fg=WHITE)
def xmark_at(st, sp, t, x, y, z, delay=0.0):
    if bad_of(t, sp) > 0.5: st.over.append(('x', st.P1(x, y, z), t - sp.get('fail_at', 99) - delay))
def checkmark_at(st, sp, t, x, y, z, delay=0.0):
    if fix_of(t, sp) > 0.5: st.over.append(('check', st.P1(x, y, z), t - sp.get('fix_at', 99) - delay))
def ccol(base, sp, t, k=1.0):
    b = bad_of(t, sp); return mixc(base, REDC, clamp(b * k))

def circ3(cx, cy, z, r, n=18, a0=0.0): return [(cx + r * math.cos(a0 + 2 * math.pi * k / n), cy + r * math.sin(a0 + 2 * math.pi * k / n), z) for k in range(n)]
def top_gear(st, cx, cy, z, r, col=(255, 255, 255), hole=(40, 60, 100)):
    pts = []
    for k in range(24):
        a = math.pi * k / 12; rr = r if (k // 1) % 2 == 0 else r * 0.74; pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a), z))
    st.poly(pts, col + (255,)); st.poly(circ3(cx, cy, z, r * 0.32, 14), hole + (255,))
def top_shield(st, cx, cy, z, r, col=(255, 255, 255)):
    st.poly([(cx - r * .7, cy - r * .8, z), (cx + r * .7, cy - r * .8, z), (cx + r * .7, cy + r * .1, z), (cx, cy + r * .9, z), (cx - r * .7, cy + r * .1, z)], col + (255,))
def top_arrow(st, cx, cy, z, r, col=(255, 255, 255), dx=1.0):
    st.poly([(cx - r * dx, cy - r * .25, z), (cx, cy - r * .25, z), (cx, cy - r * .7, z), (cx + r * dx * .9, cy, z), (cx, cy + r * .7, z), (cx, cy + r * .25, z), (cx - r * dx, cy + r * .25, z)], col + (255,))
def top_check(st, cx, cy, z, r, col=(255, 255, 255)):
    st.line((cx - r * .7, cy, z), (cx - r * .15, cy + r * .6, z), col + (255,), 6); st.line((cx - r * .15, cy + r * .6, z), (cx + r * .8, cy - r * .6, z), col + (255,), 6)
def top_commit(st, cx, cy, z, r, col=(255, 255, 255)):
    st.poly(circ3(cx, cy, z, r, 16), col + (255,)); st.poly(circ3(cx, cy, z, r * 0.5, 14), (40, 60, 100, 255)); st.line((cx - r * 1.4, cy, z), (cx - r, cy, z), col + (255,), 5); st.line((cx + r, cy, z), (cx + r * 1.4, cy, z), col + (255,), 5)
def left_decal(st, x, y, z, pts2, col):  # on the +y face: (u along x, v up)
    st.poly([(x + u, y, z + v) for u, v in pts2], col + (255,))
def bell(st, x, y, z, size, col, t, ring=0.0):
    px, py = st.P(x, y, z); r = size * st.s
    sway = math.sin(t * 22) * 0.12 * ring; ox = px + sway * r
    st.d.pieslice([ox - r, py - r * 1.1, ox + r, py + r * 0.9], 180, 360, fill=col + (255,))
    st.d.polygon([(ox - r, py - r * .1), (ox + r, py - r * .1), (ox + r * 1.35, py + r * .75), (ox - r * 1.35, py + r * .75)], fill=col + (255,))
    st.d.ellipse([ox - r * .28, py + r * .78, ox + r * .28, py + r * 1.3], fill=shade(col, 0.8) + (255,))
    if ring > 0:
        for k in range(3):
            ph = (t * 1.8 + k / 3) % 1.0; rr = r * (1.4 + ph * 1.6); a = int(200 * (1 - ph) * ring)
            st.d.arc([px - rr, py - rr * 0.8, px + rr, py + rr * 0.8], 200, 340, fill=REDC + (a,), width=int(5 * SS))
            st.d.arc([px - rr, py - rr * 0.8, px + rr, py + rr * 0.8], 20, 160, fill=REDC + (a,), width=int(5 * SS))
def cloud_shape(st, x, y, z, size, col=(210, 228, 255)):
    px, py = st.P(x, y, z); r = size * st.s
    for dx, dy, rr in ((-0.9, 0.2, .65), (-.2, -.35, .85), (.7, -.05, .7), (1.35, .3, .5), (.2, .3, .8)):
        st.d.ellipse([px + (dx - rr) * r, py + (dy - rr) * r, px + (dx + rr) * r, py + (dy + rr) * r], fill=col + (255,))
    st.d.rectangle([px - 1.5 * r, py + .3 * r, px + 1.85 * r, py + .95 * r], fill=col + (255,))
def person(st, x, y, t, col=(255, 200, 87), calm=1.0):
    st.box(x, y, 0, 0.5, 0.4, 0.75, col)
    px, py = st.P(x + 0.25, y + 0.2, 0.75 + 0.3 + math.sin(t * 3) * 0.02 * (1 - calm)); r = 0.26 * st.s
    st.d.ellipse([px - r, py - r, px + r, py + r], fill=(255, 224, 189, 255), outline=shade(col, 0.6) + (255,), width=int(2 * SS))
def wall(st, x, y, z, w, dp, h, col, t=0.0):
    st.box(x, y, z, w, dp, h, col)
    rows = max(2, int(h / 0.4))
    for k in range(1, rows):
        zz = z + k * h / rows; st.line((x, y + dp, zz), (x + w, y + dp, zz), shade(col, 0.55) + (255,), 2)
        off = 0.0 if k % 2 else 0.45
        xx = x + off + 0.45
        while xx < x + w - 0.1: st.line((xx, y + dp, zz - h / rows), (xx, y + dp, zz), shade(col, 0.55) + (255,), 2); xx += 0.9
def hdd(st, x, y, z, w, dp, h, t, col=SLATE, bad=0.0, seed=0):
    c = mixc(col, REDC, bad); st.box(x, y, z, w, dp, h, c)
    on = math.sin(t * 7 + seed) > -0.3
    px, py = st.P(x + 0.18, y + dp, z + h * 0.5); r = 0.07 * st.s
    st.d.ellipse([px - r, py - r, px + r, py + r], fill=((REDC if bad > 0.5 else GRN) if on else shade(c, .5)) + (255,))
    st.line((x + 0.5, y + dp, z + h * .5), (x + w - 0.2, y + dp, z + h * .5), shade(c, .5) + (255,), 3)

def place_left_plane(c, st, pl, x0, y, ztop):
    s = st.s / SS; w = pl.width
    ow, oh = int(w * C30) + 2, int(pl.height + 0.5 * w) + 2
    sh = pl.transform((ow, oh), Image.AFFINE, (1 / C30, 0, 0, -0.5 / C30, 1, 0), resample=Image.BICUBIC)
    px, py = st.P1(x0, y, ztop); c.alpha_composite(sh, (int(px), int(py)))

# ---------------- CI/CD
def sc_cicd(st, sp, t, c):
    stages = sp.get('stages') or [('COMMIT', 'git'), ('BUILD', 'gear'), ('TEST', 'check'), ('SCAN', 'shield'), ('DEPLOY', 'arrow')]
    gap = 2.5; n = len(stages); fi = sp.get('fail_idx', -1); b = bad_of(t, sp); fx = fix_of(t, sp); L = (n - 1) * gap
    st.add(-10, lambda: st.floor(-0.9, -0.5, L + 2.3, 2.7))
    xs0, xs1 = -0.5, L + 1.5
    for i, (lab, kind) in enumerate(stages):
        x = i * gap; pop = back((t - 0.1 - i * 0.12) / 0.4)
        if pop <= 0.02: continue
        failed = (i == fi and b > 0.5); grey = (fi >= 0 and i > fi and b > 0.5)
        col = REDC if failed else (shade(SLATE, 1.0) if grey else (GRN if (fx > 0.5 and fi >= 0) else TEAL))
        if kind == 'git': col = col if (failed or grey or fx > 0.5) else VIO
        def draw(x=x, col=col, kind=kind, pop=pop, failed=failed):
            z = (1 - pop) * 1.5; st.box(x, 0.3, z, 1.5, 1.5, 0.9, col); zt = z + 0.91; cx, cy = x + 0.75, 1.05
            {'git': lambda: top_commit(st, cx, cy, zt, 0.28), 'gear': lambda: top_gear(st, cx, cy, zt, 0.42, hole=shade(col, .6)),
             'check': lambda: top_check(st, cx, cy, zt, 0.4), 'shield': lambda: top_shield(st, cx, cy, zt, 0.42), 'arrow': lambda: top_arrow(st, cx, cy, zt, 0.42, dx=0.9)}.get(kind, lambda: top_gear(st, cx, cy, zt, 0.4))()
        st.add(x + 1.8, draw)
        st.label(x + 0.75, 1.05, 1.9 + (i % 2) * 0.8, lab, REDC if failed else (GRN if (fx > 0.5 and fi >= 0) else CYAN), t, 0.25 + i * 0.12, fg=WHITE if failed else None)
        if failed: st.over.append(('x', st.P1(x + 0.75, 1.9, 0.5), t - sp.get('fail_at', 99)))
    path = [(xs0, 1.05), (xs1, 1.05)]
    stop = None
    if fi >= 0 and b > 0.5: stop = (fi * gap - 0.4 - xs0) / (xs1 - xs0)
    flow(st, path, t, (255, 255, 255), 0.55, 4, z=0.95, stop=stop, bad=b)
    if fi >= 0 and b > 0.5:
        st.add(fi * gap + 0.2, lambda: st.packet(fi * gap - 0.2 + math.sin(t * 20) * 0.03, 1.05, 0.95, REDC))
    state_pill(st, sp, t, L / 2 + 0.7, 2.7, 0.4)

# ---------------- Network / VPC / firewall
def sc_network(st, sp, t, c):
    b = bad_of(t, sp); fx = fix_of(t, sp); breach = sp.get('mode', 'block') == 'breach'
    labs = sp.get('labels', {})
    st.add(-10, lambda: st.floor(-3.0, -0.6, 10.6, 5.2, col=(20, 38, 76)))
    st.add(-9, lambda: st.box(3.2, 0.0, 0, 6.8, 4.6, 0.12, (36, 70, 128)))
    st.add(-8, lambda: st.box(3.5, 0.3, 0.12, 2.9, 4.0, 0.1, (50, 110, 130)))
    st.add(-8, lambda: st.box(6.8, 0.3, 0.12, 2.9, 4.0, 0.1, (86, 70, 140)))
    wcol = (255, 140, 60) if b < 0.5 or breach else REDC
    st.add(2.2 + 4.6 + 1, lambda: wall(st, 2.3, 0.0, 0, 0.5, 1.9, 1.6, (255, 140, 60), t))
    st.add(2.3 + 4.6 + 1, lambda: wall(st, 2.3, 3.0, 0, 0.5, 1.6, 1.6, (255, 140, 60), t))
    st.add(0.5, lambda: cloud_shape(st, -1.5, 2.0, 1.3, 0.55))
    st.add(5.2 + 1.5, lambda: st.lb(3.8, 1.4, t))
    st.add(7.2 + 0.8, lambda: st.server(7.1, 0.7, t, bad=b if breach else 0, h=1.8))
    st.add(8.6 + 3.0, lambda: st.db(9.0, 3.0, t, bad=b if breach else 0, r=0.6, h=1.3))
    gate = [(-0.6, 2.45), (2.5, 2.45), (4.4, 2.0)]
    mal = [(-0.6, 1.0), (2.2, 1.0)]
    legit_ok = (b < 0.5) or breach
    if legit_ok:
        flow(st, gate, t, GRN, 0.7, 3); flow(st, [(5.2, 1.9), (7.1, 1.1)], t, GRN, 0.9, 2); flow(st, [(8.2, 1.2), (9.2, 3.2)], t + 0.3, (120, 200, 255), 0.9, 2)
    else: flow(st, gate, t, REDC, 0.7, 3, stop=0.5, bad=1.0)
    for k in range(2):
        u = (t * 0.7 + k * 0.5) % 1.0
        if breach and b > 0.5:
            x, y = along([(-0.6, 1.0), (2.5, 1.0), (4.6, 3.0), (7.2, 1.4), (9.0, 3.2)], u); st.add(x + y + .01, lambda x=x, y=y: st.packet(x, y, 0.25, REDC))
        else:
            x, y = along(mal, min(1.0, u * 1.0)); 
            if u < 0.85: st.add(x + y + .01, lambda x=x, y=y: st.packet(x, y, 0.25, REDC))
            else: st.over.append(('x', st.P1(2.2, 1.0, 0.8), (u - 0.85) * 3))
    st.label(-1.5, 2.0, 1.8, labs.get('internet', 'INTERNET'), CYAN, t, 0.2)
    st.label(2.55, 0.0, 2.2, labs.get('fw', 'FIREWALL'), AMB if b < 0.5 else REDC, t, 0.35, fg=None if b < 0.5 else WHITE)
    st.label(4.7, 4.3, 0.4, labs.get('pub', 'PUBLIC SUBNET'), (90, 200, 190), t, 0.5)
    st.label(8.2, 4.3, 0.4, labs.get('priv', 'PRIVATE SUBNET'), (170, 140, 255), t, 0.6)
    st.label(6.6, -0.5, 0.2, labs.get('vpc', 'VPC  10.0.0.0/16'), CYAN, t, 0.7)
    if b > 0.5 and not breach: xmark_at(st, sp, t, 2.55, 2.45, 0.9)
    if b > 0.5 and breach: xmark_at(st, sp, t, 9.0, 3.0, 1.0)
    state_pill(st, sp, t, 2.55, 3.4, 2.6)

# ---------------- Storage / volumes
def sc_storage(st, sp, t, c):
    b = bad_of(t, sp); fx = fix_of(t, sp); fa = sp.get('fail_at', 99)
    f0, f1 = sp.get('start_fill', 0.3), sp.get('full_fill', 1.0)
    fill = f0 + (f1 - f0) * clamp(t / max(0.5, min(fa, 6)))
    if 'fail_at' not in sp: fill = f0 + 0.3 * clamp(t / 6)
    fill = min(fill, 1.0)
    if fx > 0: fill = fill * (1 - fx) + sp.get('fixed_fill', 0.45) * fx
    st.add(-10, lambda: st.floor(-0.8, -0.5, 11.0, 3.4))
    st.add(0.5 + 1.5, lambda: st.pod(0.4, 0.9, t, bad=0, size=0.9))
    st.add(3.0 + 1.0, lambda: st.box(3.0, 0.8, 0, 1.2, 1.2, 0.2, (120, 92, 220)))
    st.add(5.0 + 1.0, lambda: st.db(5.9, 1.4, t, r=0.6, h=0.4, col=(200, 120, 230)))
    n = 3 + (1 if fx > 0.3 else 0)
    for k in range(n):
        z0 = k * 0.62; drop = 0.0 if k < 3 else (1 - back((t - sp.get('fix_at', 99) - 0.2) / 0.5)) * 2.5
        st.add(7.6 + 1.2 + k * 0.01, lambda k=k, z0=z0, drop=drop: hdd(st, 7.4, 0.8, z0 + drop, 2.0, 1.4, 0.5, t, bad=b, seed=k))
    gc = REDC if fill > 0.92 else (AMB if fill > 0.75 else GRN)
    st.add(10.0 + 1.0, lambda: st.box(9.8, 1.0, 0, 0.6, 0.6, 3.4, (36, 52, 86)))
    st.add(10.0 + 1.1, lambda: st.box(9.84, 1.04, 0.05, 0.52, 0.52, max(0.05, 3.3 * fill), gc))
    flow(st, [(1.4, 1.35), (3.0, 1.4), (5.3, 1.4), (7.3, 1.5)], t, (255, 255, 255), 0.7, 3, stop=0.8, bad=b)
    st.label(0.85, 1.35, 1.6, sp.get('pod', 'DB POD'), CYAN, t, 0.2)
    st.label(3.6, 1.4, 0.8, 'PVC', VIOLET, t, 0.35); st.label(5.9, 1.4, 2.2, 'PV', (200, 120, 230), t, 0.45)
    st.label(8.4, 2.6, 0.1, sp.get('disk', 'DISK  10Gi'), REDC if b > 0.5 else CYAN, t, 0.55, fg=WHITE if b > 0.5 else None)
    st.label(10.1, 1.3, 4.0, f"{int(fill * 100)}%", gc, t, 0.6, fg=WHITE if gc == REDC else None)
    xmark_at(st, sp, t, 8.4, 2.2, 1.0)
    state_pill(st, sp, t, 8.4, 2.4, 3.4)

# ---------------- Monitoring dashboard
def sc_dashboard(st, sp, t, c):
    b = bad_of(t, sp); fx = fix_of(t, sp); dur = sp.get('_dur', 8.0); thr = sp.get('threshold', 0.62)
    st.add(-10, lambda: st.floor(-0.8, -0.4, 8.8, 3.6))
    st.add(0.5, lambda: st.box(0.5, 0.0, 0, 7.0, 0.3, 0.25, (40, 56, 92)))
    st.add(9.9, lambda: st.server(7.8, 2.2, t, bad=b, h=1.8))
    st.add(2.0 + 3.4 + 1, lambda: st.server(1.0, 2.5, t, bad=0, h=1.4, seed=2))
    st.over.append(('dash', sp, t, dur, b, fx, thr))
    if b > 0.5:
        st.add(9.9 + 3, lambda: bell(st, 8.3, 2.7, 3.0, 0.32, REDC, t, ring=1.0))
    st.label(4.0, 3.3, 0.4, sp.get('service', 'CHECKOUT API'), CYAN, t, 0.2)
    state_pill(st, sp, t, 8.3, 2.7, 3.9)

def value_at(sp, tau):
    fa = sp.get('fail_at', 99); fi = sp.get('fix_at', 99)
    base = 0.30 + 0.04 * math.sin(tau * 2.7) + 0.02 * math.sin(tau * 6.1)
    up = clamp((tau - fa) / 0.8); dn = clamp((tau - fi) / 0.8); spike = sp.get('peak', 0.92) - 0.30
    return base + spike * up * (1 - dn) * (1 + 0.04 * math.sin(tau * 9))
def draw_dash(c, st, sp, t, dur, b, fx, thr):
    s = st.s / SS; wu = 7.0; wpx = int(wu * s); hpx = int(2.9 * s)
    pl = Image.new('RGBA', (wpx, hpx), (14, 22, 40, 255)); d = ImageDraw.Draw(pl, 'RGBA')
    d.rounded_rectangle([0, 0, wpx - 1, hpx - 1], 14, fill=(14, 22, 40, 255), outline=(120, 170, 255, 255), width=4)
    d.text((22, 12), sp.get('title', 'p99 LATENCY'), font=F('Bold', max(16, int(hpx * 0.1))), fill=(200, 215, 240, 255))
    gx0, gy0, gx1, gy1 = 22, int(hpx * 0.26), int(wpx * 0.72), int(hpx * 0.9)
    for k in range(5): d.line([(gx0, gy0 + (gy1 - gy0) * k / 4), (gx1, gy0 + (gy1 - gy0) * k / 4)], fill=(255, 255, 255, 28), width=1)
    ty = gy1 - (gy1 - gy0) * thr
    for x in range(gx0, gx1, 16): d.line([(x, ty), (x + 8, ty)], fill=(255, 200, 87, 230), width=3)
    pts = []; N = 90; cur = clamp(t / dur) if dur > 0 else 1.0
    for k in range(N + 1):
        u = k / N
        if u > cur: break
        v = value_at(sp, u * dur); pts.append((gx0 + (gx1 - gx0) * u, gy1 - (gy1 - gy0) * clamp(v, 0, 1)))
    lc = REDC if b > 0.5 else GRN
    if len(pts) > 1: d.line(pts, fill=lc + (255,), width=max(4, int(hpx * 0.014)), joint='curve')
    if pts: d.ellipse([pts[-1][0] - 9, pts[-1][1] - 9, pts[-1][0] + 9, pts[-1][1] + 9], fill=(255, 255, 255, 255))
    v = value_at(sp, t); tx0 = int(wpx * 0.78)
    for k, (lab, val) in enumerate([(sp.get('big', 'p99'), f"{int(v * 1000)} ms" if sp.get('unit', 'ms') == 'ms' else f"{int(v * 100)}%"), ('ERRORS', f"{int(2 + b * 60)}/s"), ('STATUS', 'ALERT' if b > 0.5 else 'OK')]):
        y0 = gy0 + k * int((gy1 - gy0) / 3); col = REDC if (b > 0.5 and k != 0) or (k == 0 and v > thr) else GRN
        d.rounded_rectangle([tx0, y0, wpx - 20, y0 + int((gy1 - gy0) / 3) - 12], 12, fill=(24, 36, 64, 255), outline=col + (255,), width=3)
        d.text((tx0 + 12, y0 + 6), lab, font=F('Bold', max(13, int(hpx * 0.07))), fill=(170, 190, 220, 255))
        d.text((tx0 + 12, y0 + int(hpx * 0.095)), val, font=F('ExtraBold', max(18, int(hpx * 0.115))), fill=col + (255,))
    p = back((t - 0.1) / 0.5)
    if p < 1: pl = pl.resize((wpx, max(2, int(hpx * clamp(p)))))
    place_left_plane(c, st, pl, 0.5, 0.0, 3.4 - (1 - clamp(p)) * 0.0)

# ---------------- Git branches
def sc_git(st, sp, t, c):
    b = bad_of(t, sp); fx = fix_of(t, sp); names = sp.get('names', ('main', 'feature/login'))
    ym, yf = 2.6, 0.6
    st.add(-10, lambda: st.floor(-0.6, -0.5, 10.6, 3.8))
    def rail(x0, y0, x1, y1, col):
        if y0 == y1: st.box(x0, y0 - 0.1, 0.0, x1 - x0, 0.2, 0.1, col, edge=False)
        else: st.box(x0 - 0.1, min(y0, y1), 0.0, 0.2, abs(y1 - y0), 0.1, col, edge=False)
    st.add(-5, lambda: rail(0.2, ym, 10.2, ym, (90, 130, 200)))
    st.add(-5, lambda: rail(3.0, yf, 7.4, yf, (150, 120, 230)))
    st.add(-5, lambda: rail(2.6, yf, 2.6, ym, (150, 120, 230)))
    st.add(-5, lambda: rail(7.4, yf, 7.4, ym, (150, 120, 230) if b < 0.5 else REDC))
    mains = [(1.0, 0), (2.6, 1), (5.2, 4), (8.6, 7)]; feats = [(3.6, 2), (4.8, 3), (6.0, 5)]
    for (x, k) in mains:
        pop = back((t - 0.1 - k * 0.22) / 0.35)
        if pop > 0.02: st.add(x + ym, lambda x=x, pop=pop: (st.box(x - 0.3, ym - 0.3, (1 - pop) * 1.2 + 0.1, 0.6, 0.6, 0.6, BLU if fx < 0.5 else GRN)))
    for (x, k) in feats:
        pop = back((t - 0.1 - k * 0.22) / 0.35)
        if pop > 0.02: st.add(x + yf, lambda x=x, pop=pop: st.box(x - 0.3, yf - 0.3, (1 - pop) * 1.2 + 0.1, 0.6, 0.6, 0.6, VIO if b < 0.5 else REDC))
    mx = 8.6; pop = back((t - 0.1 - 7 * 0.22) / 0.35)
    mcol = REDC if b > 0.5 else (GRN if fx > 0.5 else BLU)
    if pop > 0.02: st.add(mx + ym + 0.5, lambda: st.box(mx - 0.4, ym - 0.4, (1 - pop) * 1.2 + 0.1, 0.8, 0.8, 0.8, mcol))
    u = (t * 0.45) % 1.0; x, y = along([(3.0, yf), (7.4, yf), (7.4, ym), (8.6, ym)], u)
    if t > 1.8: st.add(x + y + 1, lambda: st.packet(x, y, 0.8, (255, 255, 255) if b < 0.5 else REDC))
    st.label(0.8, ym + 0.9, 0.2, names[0], CYAN, t, 0.2); st.label(4.6, yf - 0.9, 0.2, names[1], VIOLET, t, 0.3)
    st.label(mx, ym + 1.0, 1.0, sp.get('merge', 'MERGE'), mcol, t, 0.9, fg=WHITE if b > 0.5 else None)
    xmark_at(st, sp, t, mx, ym, 1.5)
    state_pill(st, sp, t, 7.4, 1.6, 1.9)

# ---------------- Cloud regions / failover
def sc_regions(st, sp, t, c):
    b = bad_of(t, sp); fx = fix_of(t, sp); regs = sp.get('regions', ['US-EAST', 'EU-WEST', 'AP-SOUTH']); pi = sp.get('primary', 0)
    pos = [(0.0, 0.0), (5.6, 0.0), (2.8, 4.8)]; cols = [(26, 56, 108), (40, 62, 120), (50, 66, 110)]
    st.add(-10, lambda: st.floor(-3.2, -0.6, 9.8, 8.8, col=(14, 28, 60), grid=1.4))
    for i, (x, y) in enumerate(pos[:len(regs)]):
        isbad = (i == pi and b > 0.5)
        st.add(x + y - 5, lambda x=x, y=y, i=i, isbad=isbad: st.box(x, y, 0, 3.8, 3.0, 0.2, REDC if isbad else cols[i]))
        for k in range(2):
            st.add(x + y + 1 + k, lambda x=x, y=y, k=k, i=i, isbad=isbad: st.server(x + 0.6 + k * 1.3, y + 0.5, t, h=1.6, bad=1.0 if isbad else 0, seed=i + k))
        st.add(x + y + 4.5, lambda x=x, y=y: st.db(x + 3.0, y + 1.9, t, r=0.5, h=1.0))
        st.label(x + 1.9, y + 0.3, 2.3, regs[i], REDC if isbad else CYAN, t, 0.2 + i * 0.12, fg=WHITE if isbad else None)
        if isbad: xmark_at(st, sp, t, x + 1.9, y + 3.0, 0.9)
    st.add(0.5, lambda: st.monitor(-2.6, 1.0, t))
    cents = [(x + 1.9, y + 1.5) for (x, y) in pos]
    tgt = sp.get('failover', (pi + 1) % len(regs))
    dst = tgt if b > 0.5 else pi
    flow(st, [(-1.8, 1.7), cents[dst]], t, GRN, 0.5, 3, z=0.35)
    for i in range(len(regs)):
        for j in range(i + 1, len(regs)):
            flow(st, [cents[i], cents[j]], t + i * 0.3 + j * 0.1, AMB, 0.35, 1, z=0.3)
    st.label(-2.1, 1.5, 1.6, 'USERS', CYAN, t, 0.3)
    state_pill(st, sp, t, cents[dst][0], cents[dst][1], 3.0) if (fix_of(t, sp) > 0.5) else (st.label(cents[dst][0], cents[dst][1], 3.0, sp.get('fail_label', 'FAILOVER'), AMB, t, sp.get('fail_at', 99)) if b > 0.5 else None)

# ---------------- Alert / pager
def sc_pager(st, sp, t, c):
    b = bad_of(t, sp); fx = fix_of(t, sp); ea = sp.get('escalate_at', sp.get('fail_at', 99) + 2.0)
    st.add(-10, lambda: st.floor(-0.8, -0.8, 11.2, 3.2))
    st.add(0.4 + 1.2, lambda: st.server(0.2, 0.3, t, bad=b, h=2.0))
    st.add(3.4 + 1.0 + 1, lambda: st.box(3.4, 0.2, 0, 1.5, 1.5, 1.0, ccol((120, 92, 220), sp, t, 0.0)))
    st.add(3.4 + 2.5, lambda: bell(st, 4.15, 0.95, 1.55, 0.3, AMB if b < 0.5 else REDC, t, ring=b))
    def pager(x, ring, ok):
        st.box(x, 0.4, 0, 0.8, 0.5, 1.3, SLATE)
        sc_ = GRN if ok else (REDC if ring > 0.5 and math.sin(t * 12) > -0.2 else (60, 70, 100))
        left_decal(st, x + 0.1, 0.9, 0.2, [(0, 0), (0.6, 0), (0.6, 0.85), (0, 0.85)], sc_)
        if ring > 0: bell(st, x + 0.4, 0.65, 1.9, 0.18, REDC, t, ring=ring)
    p1ring = b; p2 = clamp((t - ea) / 0.3) * (1 - fx)
    st.add(6.6 + 1.5, lambda: pager(6.6, p1ring, fx > 0.5))
    st.add(9.4 + 1.5, lambda: pager(9.4, p2, False))
    st.add(7.4 + 1.5, lambda: person(st, 7.6, 0.2, t, col=(255, 200, 87)))
    ac = REDC if b > 0.5 else AMB
    if b > 0.5 and fx < 0.5: flow(st, [(1.4, 1.0), (3.4, 1.0)], t, ac, 0.9, 3); flow(st, [(4.9, 1.0), (6.6, 1.0)], t, ac, 0.9, 3); flow(st, [(7.4, 1.0), (9.4, 1.0)], t, ac, 0.7, 2) if t > ea else None
    elif b < 0.5 and fx < 0.5: flow(st, [(1.4, 1.0), (3.4, 1.0)], t, GRN, 0.5, 1)
    st.label(0.7, 0.8, 2.7, sp.get('source', 'CHECKOUT'), REDC if b > 0.5 else GRN, t, 0.2, fg=WHITE if b > 0.5 else None)
    st.label(4.15, 0.95, 2.6, 'ALERTMANAGER', VIOLET, t, 0.35)
    st.label(7.0, 0.65, 2.9, sp.get('oncall', 'ON-CALL'), CYAN, t, 0.5); st.label(9.8, 0.65, 2.9, 'ESCALATION', AMB, t, 0.6)
    checkmark_at(st, sp, t, 7.0, 0.9, 0.8)
    state_pill(st, sp, t, 4.15, 1.0, 3.4) if fx > 0.5 else (st.label(4.15, 1.0, 3.4, sp.get('fail_label', 'PAGE FIRING'), REDC, t, sp.get('fail_at', 99), fg=WHITE) if b > 0.5 else None)

# ---------------- Layers (stack of slabs) and Compare
def sc_layers(st, sp, t, c):
    items = sp['items']; n = len(items); bi = sp.get('bad_idx', -1); b = bad_of(t, sp); fx = fix_of(t, sp)
    st.add(-10, lambda: st.floor(-0.6, -0.6, 5.0, 3.8))
    for k, (lab, col) in enumerate(items):
        drop = 1 - back((t - 0.15 - k * 0.45) / 0.45)
        if drop >= 0.98: continue
        isbad = (k == bi and b > 0.5); cc = REDC if isbad else (GRN if (k == bi and fx > 0.5) else C2(col))
        z0 = k * 1.0 + drop * 3.0
        st.add(4 + k, lambda z0=z0, cc=cc: st.box(0.0, 0.0, z0, 4.4, 3.2, 0.6, cc))
        st.label(4.5, 0.2, k * 1.0 + 0.45, lab, cc, t, 0.3 + k * 0.45, fg=WHITE if isbad else None, align='l')
    if bi >= 0: xmark_at(st, sp, t, 2.2, 3.2, bi + 0.3)
    state_pill(st, sp, t, 2.2, 1.6, n * 1.0 + 0.9)

def sc_compare(st, sp, t, c):
    (lt, lc, li), (rt, rc, ri) = sp['left'], sp['right']
    st.add(-10, lambda: st.floor(-0.8, -0.8, 11.0, 4.8))
    st.add(-9, lambda: st.box(0.0, 0.0, 0, 4.6, 4.0, 0.15, (96, 40, 56)))
    st.add(-9, lambda: st.box(5.8, 0.0, 0, 4.6, 4.0, 0.15, (22, 90, 76)))
    for side, (items, x0, col, good) in enumerate([(li, 0.0, REDC, False), (ri, 5.8, GRN, True)]):
        for k, it in enumerate(items[:3]):
            pop = back((t - 0.5 - k * 0.5 - side * 0.3) / 0.4)
            if pop <= 0.02: continue
            x, y = x0 + 0.5, 0.4 + k * 1.2; z = 0.15 + (1 - pop) * 1.5
            st.add(x + y + 1, lambda x=x, y=y, z=z, col=col: st.box(x, y, z, 1.0, 0.9, 0.8, col))
            st.label(x + 3.0, y + 0.4, 0.5, it, col, t, 0.5 + k * 0.5 + side * 0.3, fg=WHITE if not good else None)
    st.label(2.3, 4.6, 0.3, lt, REDC, t, 0.2, fg=WHITE); st.label(8.1, 4.6, 0.3, rt, GRN, t, 0.4)
    st.over.append(('arrowr', st.P1(5.2, 2.0, 1.2), t - 1.0))


# ---------------- Generic pipeline / API flow (extended node kinds)
def draw_node(st, kind, x, t, bad, sp, i=0):
    c0 = {'user': SLATE, 'gateway': VIO, 'shield': TEAL, 'build': TEAL, 'cache': (255, 140, 60)}.get(kind, TEAL)
    if kind == 'user': st.monitor(x, 0.2, t, bad=bad)
    elif kind == 'lb': st.lb(x - 0.3, 0.0, t)
    elif kind == 'server': st.server(x, 0.2, t, h=1.8, bad=bad, seed=i)
    elif kind == 'db': st.db(x + 0.5, 0.7, t, r=0.6, h=1.3, bad=bad)
    elif kind == 'cache': st.db(x + 0.5, 0.7, t, col=(255, 140, 60), r=0.5, h=0.9, bad=bad)
    elif kind == 'pod': st.pod(x + 0.1, 0.3, t, bad=bad, size=0.8)
    elif kind in ('gateway', 'shield', 'build'):
        cc = mixc(c0, REDC, bad); st.box(x, 0.2, 0, 1.2, 1.2, 1.0, cc); zt = 1.01
        {'gateway': lambda: top_arrow(st, x + .6, .8, zt, .38, dx=1.0), 'shield': lambda: top_shield(st, x + .6, .8, zt, .4), 'build': lambda: top_gear(st, x + .6, .8, zt, .4, hole=shade(cc, .6))}[kind]()
    elif kind == 'firewall': wall(st, x + 0.3, 0.0, 0, 0.5, 1.4, 1.5, mixc((255, 140, 60), REDC, bad), t)
    elif kind == 'disk':
        for k in range(2): hdd(st, x, 0.1, k * 0.62, 1.4, 1.2, 0.5, t, bad=bad, seed=k)
    elif kind == 'cloud': cloud_shape(st, x + 0.6, 0.7, 1.0, 0.5, mixc((210, 228, 255), REDC, bad))
    elif kind == 'pager':
        st.box(x + 0.2, 0.3, 0, 0.8, 0.5, 1.3, SLATE); left_decal(st, x + 0.3, 0.8, 0.2, [(0, 0), (0.6, 0), (0.6, 0.85), (0, 0.85)], REDC if bad > 0.5 else GRN)
    else: st.pod(x + 0.1, 0.3, t, bad=bad, size=0.8)

def sc_pipeline(st, sp, t, c):
    nodes = sp.get('nodes') or [('user', 'CLIENT', 'cyan'), ('gateway', 'API GATEWAY', 'violet'), ('server', 'ORDERS API', 'green'), ('db', 'DATABASE', 'cyan')]
    gap = sp.get('gap', 3.0); n = len(nodes); L = (n - 1) * gap; fi = sp.get('fail_idx', -1)
    b = bad_of(t, sp); fx = fix_of(t, sp); resp = sp.get('resp', False)
    st.add(-10, lambda: st.floor(-0.8, -0.8, L + 2.4, 2.3))
    for i, (kind, lab, col) in enumerate(nodes):
        x = i * gap; bad = b if i == fi else 0
        pop = back((t - 0.1 - i * 0.1) / 0.4)
        if pop <= 0.02: continue
        st.add(x + 1.2, lambda x=x, kind=kind, bad=bad, i=i: draw_node(st, kind, x, t, bad, sp, i))
        st.label(x + 0.6, 0.7, 3.5 - (i % 2) * 1.5, lab, REDC if bad > 0.5 else C2(col), t, 0.2 + i * 0.12, fg=WHITE if bad > 0.5 else None)
        if bad > 0.5: st.over.append(('x', st.P1(x + 0.6, 1.3, 1.0), t - sp.get('fail_at', 99)))
    for i in range(1, n):
        a, bx = (i - 1) * gap + 1.35, i * gap - 0.15
        if b > 0.5 and fi >= 0 and i > fi: continue
        if b > 0.5 and i == fi: flow(st, [(a, 0.7), (bx, 0.7)], t + i * 0.3, REDC, 0.9, 2, stop=0.75, bad=1.0)
        else: flow(st, [(a, 0.7), (bx, 0.7)], t + i * 0.3, GRN, 0.9, 2)
        if resp and not (b > 0.5 and fi >= 0 and i > fi):
            flow(st, [(bx, 1.15), (a, 1.15)], t + i * 0.17, REDC if b > 0.5 else (120, 200, 255), 0.9, 1)
    if resp:
        txt = sp.get('status', ('200 OK', '500 ERROR'))
        if t > 0.6: st.label(0.6, 2.1, 0.1, txt[1] if b > 0.5 else txt[0], REDC if b > 0.5 else GRN, t, 0.6 if b < 0.5 else sp.get('fail_at', 99), fg=WHITE if b > 0.5 else None)
    state_pill(st, sp, t, L / 2 + 0.6, 1.9, 0.3)

def _ext_pipeline(sp):
    nodes = sp.get('nodes') or [0] * 4; return (-0.8, -0.8, (len(nodes) - 1) * sp.get('gap', 3.0) + 2.4, 2.3, 3.8)

# ---------------- registry (auto-fit layout) + draw_over extensions
REG = {
    'cicd': (sc_cicd, lambda sp: (-0.9, -0.5, (len(sp.get('stages') or [0] * 5) - 1) * 2.5 + 2.3, 2.7, 3.0)),
    'network': (sc_network, lambda sp: (-3.0, -0.6, 10.6, 5.2, 3.2)),
    'storage': (sc_storage, lambda sp: (-0.8, -0.5, 11.0, 3.4, 4.0)),
    'dashboard': (sc_dashboard, lambda sp: (-0.8, -0.4, 9.6, 4.2, 3.6)),
    'git': (sc_git, lambda sp: (-0.6, -0.5, 10.6, 3.8, 2.2)),
    'regions': (sc_regions, lambda sp: (-3.2, -0.6, 9.8, 8.8, 3.2)),
    'pager': (sc_pager, lambda sp: (-0.8, -0.8, 11.2, 3.2, 3.4)),
    'layers': (sc_layers, lambda sp: (-0.6, -0.6, 5.0, 3.8, len(sp['items']) + 1.2)),
    'compare': (sc_compare, lambda sp: (-0.8, -0.8, 11.0, 4.8, 2.2)),
    'pipeline': (sc_pipeline, _ext_pipeline),
}
REG['api'] = (lambda st, sp, t, c: sc_pipeline(st, dict(sp, resp=True), t, c), _ext_pipeline)
ISO_TYPES = sorted(list(LAYOUT) + [k for k in REG if k not in LAYOUT])

def fit(ext):
    x0, y0, x1, y1, zm = ext; w = (x1 - x0) + (y1 - y0)
    s = min(1230 / (w * C30), 790 / (w * 0.5 + zm + 0.35), 118)
    ox = 1245 - ((x0 + x1) / 2 - (y0 + y1) / 2) * C30 * s
    top = (x0 + y0) * 0.5 - zm; bot = (x1 + y1) * 0.5 + 0.35
    return ox, 592 - ((top + bot) / 2) * s, s


# ---------------- v2 overrides (tighter geometry, staggered labels)
def sc_compare(st, sp, t, c):
    (lt, lc, li), (rt, rc, ri) = sp['left'], sp['right']
    st.add(-10, lambda: st.floor(-0.8, -0.8, 10.2, 6.2))
    st.add(-9, lambda: st.box(0.0, 0.0, 0, 4.2, 5.6, 0.15, (96, 40, 56)))
    st.add(-9, lambda: st.box(5.4, 0.0, 0, 4.2, 5.6, 0.15, (22, 90, 76)))
    for side, (items, x0, col, good) in enumerate([(li, 0.0, REDC, False), (ri, 5.4, GRN, True)]):
        for k, it in enumerate(items[:3]):
            pop = back((t - 0.5 - k * 0.5 - side * 0.3) / 0.4)
            if pop <= 0.02: continue
            x, y = x0 + 0.4, 0.4 + k * 1.9; z = 0.15 + (1 - pop) * 1.5
            st.add(x + y + 1, lambda x=x, y=y, z=z, col=col, good=good: (st.box(x, y, z, 1.0, 0.9, 0.8, col), (top_check(st, x + .5, y + .45, z + .81, .3, (20, 60, 50)) if good else (st.line((x + .2, y + .2, z + .81), (x + .8, y + .7, z + .81), (255, 255, 255, 255), 6), st.line((x + .2, y + .7, z + .81), (x + .8, y + .2, z + .81), (255, 255, 255, 255), 6)))))
            st.label(x + 1.1, y + 0.45, z + 0.2, it, col, t, 0.5 + k * 0.5 + side * 0.3, fg=WHITE if not good else None, align='l')
    st.label(2.1, 6.1, 0.2, lt, REDC, t, 0.2, fg=WHITE); st.label(7.5, 6.1, 0.2, rt, GRN, t, 0.4)
    st.over.append(('arrowr', st.P1(4.8, 3.0, 0.6), t - 1.0))

def sc_regions(st, sp, t, c):
    b = bad_of(t, sp); fx = fix_of(t, sp); regs = sp.get('regions', ['US-EAST', 'EU-WEST', 'AP-SOUTH']); pi = sp.get('primary', 0)
    pos = [(0.0, 0.0), (4.4, 0.0), (2.2, 3.9)]; cols = [(30, 62, 118), (44, 68, 126), (56, 72, 118)]
    st.add(-10, lambda: st.floor(-3.4, -0.6, 8.0, 7.2, col=(14, 28, 60), grid=1.4))
    cents = []
    for i, (x, y) in enumerate(pos[:len(regs)]):
        isbad = (i == pi and b > 0.5); cents.append((x + 1.6, y + 1.3))
        st.add(x + y - 5, lambda x=x, y=y, i=i, isbad=isbad: st.box(x, y, 0, 3.4, 2.8, 0.2, REDC if isbad else cols[i]))
        for k in range(2):
            st.add(x + y + 1 + k, lambda x=x, y=y, k=k, i=i, isbad=isbad: st.server(x + 0.4 + k * 1.2, y + 0.4, t, h=1.5, bad=1.0 if isbad else 0, seed=i + k))
        st.add(x + y + 4.5, lambda x=x, y=y: st.db(x + 2.7, y + 1.7, t, r=0.45, h=0.9))
        st.label(x + 1.6, y + 0.2, 2.5, regs[i], REDC if isbad else CYAN, t, 0.2 + i * 0.12, fg=WHITE if isbad else None)
        if isbad: xmark_at(st, sp, t, x + 1.6, y + 2.8, 0.9)
    st.add(0.5, lambda: st.monitor(-2.8, 0.9, t))
    tgt = sp.get('failover', (pi + 1) % len(regs)); dst = tgt if b > 0.5 else pi
    flow(st, [(-1.9, 1.6), cents[dst]], t, GRN, 0.5, 3, z=0.35)
    for i in range(len(regs)):
        for j in range(i + 1, len(regs)): flow(st, [cents[i], cents[j]], t + i * 0.3 + j * 0.1, AMB, 0.35, 1, z=0.3)
    st.label(-2.3, 1.4, 1.7, 'USERS', CYAN, t, 0.3)
    if fix_of(t, sp) > 0.5: st.label(cents[pi][0], cents[pi][1] - 1.1, 3.7, sp.get('fixed_label', 'RECOVERED'), GRN, t, sp.get('fix_at', 99))
    elif b > 0.5: st.label(cents[dst][0], cents[dst][1] - 1.1, 3.7, sp.get('fail_label', 'FAILOVER'), AMB, t, sp.get('fail_at', 99))

def sc_network(st, sp, t, c):
    b = bad_of(t, sp); fx = fix_of(t, sp); breach = sp.get('mode', 'block') == 'breach'; labs = sp.get('labels', {})
    st.add(-10, lambda: st.floor(-2.6, -0.6, 9.2, 4.6, col=(20, 38, 76)))
    st.add(-9, lambda: st.box(2.9, 0.0, 0, 6.0, 4.0, 0.12, (36, 70, 128)))
    st.add(-8, lambda: st.box(3.1, 0.2, 0.12, 2.6, 3.6, 0.1, (50, 110, 130)))
    st.add(-8, lambda: st.box(6.1, 0.2, 0.12, 2.6, 3.6, 0.1, (86, 70, 140)))
    st.add(2.2 + 4.6 + 1, lambda: wall(st, 2.1, 0.0, 0, 0.5, 1.7, 1.6, mixc((255, 140, 60), REDC, 0), t))
    st.add(2.3 + 4.6 + 1, lambda: wall(st, 2.1, 2.9, 0, 0.5, 1.1, 1.6, (255, 140, 60), t))
    st.add(0.5, lambda: cloud_shape(st, -1.3, 1.9, 1.3, 0.55))
    st.add(5.2 + 1.5, lambda: st.lb(3.4, 1.3, t))
    st.add(6.8 + 0.8, lambda: st.server(6.7, 0.6, t, bad=b if breach else 0, h=1.8))
    st.add(8.2 + 2.8, lambda: st.db(8.0, 2.8, t, bad=b if breach else 0, r=0.55, h=1.2))
    gate = [(-0.5, 2.3), (2.3, 2.3), (4.0, 1.9)]; mal = [(-0.5, 0.9), (2.0, 0.9)]
    legit_ok = (b < 0.5) or breach
    if legit_ok:
        flow(st, gate, t, GRN, 0.7, 3); flow(st, [(5.0, 1.8), (6.7, 1.1)], t, GRN, 0.9, 2); flow(st, [(7.7, 1.2), (8.5, 2.9)], t + 0.3, (120, 200, 255), 0.9, 2)
    else: flow(st, gate, t, REDC, 0.7, 3, stop=0.5, bad=1.0)
    for k in range(2):
        u = (t * 0.7 + k * 0.5) % 1.0
        if breach and b > 0.5:
            x, y = along([(-0.5, 0.9), (2.3, 0.9), (4.4, 2.9), (6.9, 1.4), (8.3, 3.0)], u); st.add(x + y + .01, lambda x=x, y=y: st.packet(x, y, 0.25, REDC))
        else:
            if u < 0.85: x, y = along(mal, u); st.add(x + y + .01, lambda x=x, y=y: st.packet(x, y, 0.25, REDC))
            else: st.over.append(('x', st.P1(2.1, 0.9, 0.8), (u - 0.85) * 3))
    st.label(-1.3, 1.9, 2.0, labs.get('internet', 'INTERNET'), CYAN, t, 0.2)
    st.label(2.35, 0.0, 2.3, labs.get('fw', 'FIREWALL'), AMB if b < 0.5 else REDC, t, 0.35, fg=None if b < 0.5 else WHITE)
    st.label(4.4, 4.3, 0.2, labs.get('pub', 'PUBLIC'), (90, 200, 190), t, 0.5); st.label(7.4, 4.3, 0.2, labs.get('priv', 'PRIVATE'), (170, 140, 255), t, 0.6)
    st.label(7.0, -0.2, 1.0, labs.get('vpc', 'VPC'), CYAN, t, 0.7)
    if b > 0.5 and not breach: xmark_at(st, sp, t, 2.35, 2.3, 0.9)
    if b > 0.5 and breach: xmark_at(st, sp, t, 8.0, 2.8, 1.0)
    if fix_of(t, sp) > 0.5: st.label(2.35, 4.2, 0.6, sp.get('fixed_label', 'FIXED'), GRN, t, sp.get('fix_at', 99))
    elif b > 0.5 and sp.get('fail_label'): st.label(2.35, 4.2, 0.6, sp['fail_label'], REDC, t, sp['fail_at'], fg=WHITE)

REG.update({'compare': (sc_compare, lambda sp: (-0.8, -0.8, 10.2, 6.2, 2.2)),
            'regions': (sc_regions, lambda sp: (-3.4, -0.6, 8.0, 7.2, 3.2)),
            'network': (sc_network, lambda sp: (-2.6, -0.6, 9.2, 4.6, 3.0)),
            'dashboard': (sc_dashboard, lambda sp: (-0.8, -0.4, 8.8, 3.6, 3.6))})
NODE_KINDS = ('user', 'lb', 'server', 'db', 'cache', 'pod', 'gateway', 'shield', 'build', 'firewall', 'disk', 'cloud', 'pager')


# =====================================================================
# Reel adapter (social-media-assets, Dec 16 2026): one isometric scene drawn into a portrait panel.
# The scene builders above are copied unchanged from /workspace/k4a/iso.py (approved long-video
# isometric template). IsoPanel auto-fits any scene type into the panel size by probing the
# geometry it draws (no hard-coded 1920x1080 layout), then renders frame by frame.
# =====================================================================
import iso_base as _B

class _Rec:
    """Records every projected coordinate a builder draws, instead of drawing."""
    def __init__(self): self.pts = []
    def _add(self, xy):
        flat = []
        def walk(v):
            if isinstance(v, (int, float)): flat.append(float(v))
            elif isinstance(v, (list, tuple)):
                for u in v: walk(u)
        walk(xy)
        for i in range(0, len(flat) - 1, 2): self.pts.append((flat[i], flat[i + 1]))
    def __getattr__(self, name):
        def f(*a, **k):
            if a: self._add(a[0])
            elif 'xy' in k: self._add(k['xy'])
        return f

class _Probe(Stage):
    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox * SS, oy * SS, s * SS
        self.im = None; self.d = _Rec(); self.q = []; self.labels = []; self.over = []

def _builder(typ):
    if typ in REG: return REG[typ][0]
    if typ in LAYOUT: return LAYOUT[typ][0]
    raise ValueError(f'unknown isometric scene {typ!r}; use one of {ISO_TYPES}')

LABEL_FONT = 30
def _extent(sp, s, times, geom_only=False):
    """Pixel bbox (x0, y0, x1, y1) of the scene drawn with origin (0, 0) and scale s, over several times."""
    fn = _builder(sp['type']); xs = []; ys = []
    lf = F('ExtraBold', LABEL_FONT)
    for t in times:
        st = _Probe(0, 0, s)
        try: fn(st, sp, t, None); st.flush()
        except Exception: continue
        for (x, y) in st.d.pts: xs.append(x / SS); ys.append(y / SS)
        if geom_only: continue
        for (x, y), text, col, at, fg, align in st.labels:
            w = lf.getlength(text) + 50
            if align == 'l': xs += [x, x + w + 6]; ys += [y - 26, y + 26]
            else: xs += [x - w / 2, x + w / 2]; ys += [y - 60, y]
        for o in st.over:
            if o[0] == 'bill':
                x0, x1, y, z0, z1 = o[1]
                for p in (st.P1(x0, y, z0), st.P1(x1, y, z1), st.P1(x0, y, z1), st.P1(x1, y, z0)): xs.append(p[0]); ys.append(p[1] + 0.5 * (x1 - x0) * s)
            elif o[0] in ('x', 'check', 'ring', 'arrowr'):
                (x, y) = o[1]; r = 120 if o[0] == 'arrowr' else 30; xs += [x - r, x + r]; ys += [y - 45, y + 45]
            elif o[0] == 'arrow':
                (x, y) = o[1]; xs += [x - 45, x + 45]; ys += [y, y + 290]
            elif o[0] == 'dash':
                for p in (st.P1(0.5, 0.0, 3.4), st.P1(7.5, 0.0, 3.4), st.P1(0.5, 0.0, 0.0), st.P1(7.5, 0.0, 0.0)): xs.append(p[0]); ys.append(p[1] + 3.5 * s)
    if not xs: return (-100, -100, 100, 100)
    return (min(xs), min(ys), max(xs), max(ys))

class IsoPanel:
    """spec: {"type": "iso", "scene": "<iso type>", ...iso params} (timing params in seconds from scene start)."""
    def __init__(self, spec, w, h, dur=6.0, pad=26):
        sp = dict(spec); sp.pop('type', None); sp['type'] = sp.pop('scene')
        for k, v in list(sp.items()):      # JSON lists -> tuples where the engine expects tuples
            if k in ('names', 'banner', 'status', 'left', 'right', 'txt') and isinstance(v, list): sp[k] = tuple(tuple(x) if isinstance(x, list) else x for x in v)
            if k in ('nodes', 'stages', 'items') and isinstance(v, list): sp[k] = [tuple(x) if isinstance(x, list) else x for x in v]
        sp['_dur'] = dur
        _builder(sp['type'])
        self.sp = sp; self.w, self.h = w, h; self.dur = dur
        ts = sorted({0.6, 1.5, dur * 0.5, max(0.6, dur - 0.1)} | {sp[k] + d for k in ('fail_at', 'fix_at', 'crash_at', 'drop_at', 'escalate_at') if isinstance(sp.get(k), (int, float)) and sp[k] < 60 for d in (0.5, 1.5)})
        x0, y0, x1, y1 = _extent(sp, 1.0, ts, geom_only=True)        # unit-scale geometry
        s = min((w - 2 * pad) / max(1e-6, x1 - x0), (h - 2 * pad) / max(1e-6, y1 - y0))
        for _ in range(4):                                            # refine with pixel-size labels/marks
            x0, y0, x1, y1 = _extent(sp, s, ts)
            k = min((w - 2 * pad) / max(1, x1 - x0), (h - 2 * pad) / max(1, y1 - y0))
            if 0.98 <= k <= 1.0: break
            s *= k * 0.995
        x0, y0, x1, y1 = _extent(sp, s, ts)
        self.s = s * sp.get('zoom', 1.0); self.ox = (w - (x1 + x0)) / 2 + sp.get('dx', 0); self.oy = (h - (y1 + y0)) / 2 + sp.get('dy', 0)
        self.M = 260
        if sp.get('zoom') is None:                                    # measure the real pixels (banners, dashboards, pills) and refit
            for _ in range(3):
                bb = None
                for t in ts:
                    b = self._big(t).getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()
                    if b: bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
                if not bb: break
                M = self.M; bx0, by0, bx1, by1 = bb[0] - M, bb[1] - M, bb[2] - M, bb[3] - M
                k = min((w - 2 * pad) / max(1, bx1 - bx0), (h - 2 * pad) / max(1, by1 - by0), 1.15)
                cxp, cyp = (bx0 + bx1) / 2, (by0 + by1) / 2
                ncx = self.ox + (cxp - self.ox) * k; ncy = self.oy + (cyp - self.oy) * k
                self.s *= k; self.ox += w / 2 - ncx; self.oy += h / 2 - ncy
                if 0.97 <= k <= 1.0 and abs(w / 2 - ncx) < 6 and abs(h / 2 - ncy) < 6: break

    def draw(self, t):
        """RGBA w x h image of the scene at scene time t (transparent background)."""
        M = self.M; return self._big(t).crop((M, M, M + self.w, M + self.h))

    def _big(self, t):
        g = globals(); w, h = self.w, self.h; M = self.M
        g['W'], g['H'] = w, h
        push = 1.0 + 0.025 * clamp(t / max(0.5, self.dur))
        cx, cy = w / 2, h / 2
        st = Stage(cx + (self.ox - cx) * push, cy + (self.oy - cy) * push, self.s * push)
        _builder(self.sp['type'])(st, self.sp, t, None); st.flush()
        stage = st.im.reduce(SS)
        p = eo3(t / 0.45)
        big = Image.new('RGBA', (w + 2 * M, h + 2 * M), (0, 0, 0, 0))
        if p < 1: stage.putalpha(stage.getchannel('A').point(lambda v: int(v * p)))
        big.alpha_composite(stage, (M, M + int((1 - p) * 40)))
        st.ox += M * SS; st.oy += M * SS                              # overlays (labels, X marks, banners) in padded coords
        st.labels = [((x + M, y + M), *rest) for (x, y), *rest in st.labels]
        st.over = [(o[0], (o[1][0] + M, o[1][1] + M), *o[2:]) if o[0] in ('x', 'ring', 'check', 'arrowr', 'arrow') else o for o in st.over]
        draw_over(big, st, t)
        return big
