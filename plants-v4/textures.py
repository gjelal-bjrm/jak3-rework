"""Feuillages des regions hors du desert et de Spargus, redessines feuille par feuille en haute definition.

  <python de Blender> plants-v4/textures.py [nom…] [--planche]

Pour chaque image d'origine : on garde sa silhouette (alpha), sa couleur et sa taille en jeu, mais chaque feuille, brin ou
fronde est dessine (forme, nervures, volume, ombre portee sur la feuille de dessous). Sorties : out/<nom>.rgba, textures.json.
"""
from pathlib import Path
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; OUT = HERE / 'out'; OUT.mkdir(exist_ok=True)
INV = json.loads((ROOT / 'materials-v3/inventaire.json').read_text(encoding='utf-8'))
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Sheet:
    def __init__(self, name, side=1024):
        self.o = np.asarray(Image.open(ROOT / INV[name]['png']).convert('RGBA'), float); h, w = self.o.shape[:2]
        k = side / max(h, w); self.H, self.W = int(h * k), int(w * k); self.k = k; self.rng = np.random.default_rng(abs(hash_(name)))
        self.a = np.clip(self.o[..., 3] / 128., 0, 1)
        # couleur prolongee sous les zones vides (moyenne ponderee, de plus en plus large)
        c = self.o[..., :3] * self.a[..., None]; w0 = self.a.copy(); fill = np.zeros_like(c); need = np.ones((h, w))
        for r in (0, 1, 2, 4, 8, 16, 32, 64):
            cc = np.dstack([box(c[..., i], r) for i in range(3)]); ww = box(w0, r); ok = (ww > .02) * need
            fill += cc / np.maximum(ww, 1e-6)[..., None] * ok[..., None]; need *= 1 - (ww > .02)
        self.fill = fill; self.soft = np.dstack([box(fill[..., i], 1) for i in range(3)])
        self.rgb = np.array(Image.fromarray(np.clip(fill, 0, 255).astype(np.uint8)).resize((self.W, self.H), Image.BICUBIC), float) * .45
        self.al = np.zeros((self.H, self.W))
    def mask(self, x, y):                                      # alpha d'origine en position 0..1
        h, w = self.a.shape; return self.a[min(h - 1, max(0, int(y * h))), min(w - 1, max(0, int(x * w)))]
    def col(self, x, y):
        h, w = self.a.shape; return self.soft[min(h - 1, max(0, int(y * h))), min(w - 1, max(0, int(x * w)))]
    def under(self, dark=.42, grow=0.):
        """Fond sombre et doux sous les feuilles : la masse n'est pas trouee entre deux feuilles."""
        a = np.array(Image.fromarray((self.a * 255).astype(np.uint8)).resize((self.W, self.H), Image.BICUBIC), float) / 255
        n = sum(noise(self.H, self.W, 24 * 2 ** i, 24 * 2 ** i, i + 3) * .5 ** i for i in range(3)) / 1.75
        m = step(.45, .60, a + (n - .5) * .5 - .12 + grow); self.al = np.maximum(self.al, m); self.rgb *= dark / .45
    def stroke(self, pts, wid, color, vein=.25, tip=.0, round_=.5):
        """Brin ou tige le long d'une courbe : pts en pixels, largeur variable, plus clair d'un cote."""
        pts = np.asarray(pts, float); n = len(pts); wid = np.asarray(wid, float); pad = wid.max() + 3
        x0, y0 = np.floor(pts.min(0) - pad).astype(int); x1, y1 = np.ceil(pts.max(0) + pad).astype(int)
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x1, self.W), min(y1, self.H)
        if X1 <= X0 or Y1 <= Y0: return
        gy, gx = np.mgrid[Y0:Y1, X0:X1] + .5; best = np.full(gx.shape, 1e9); side = np.zeros(gx.shape); T = np.zeros(gx.shape); Wd = np.ones(gx.shape)
        for i in range(n - 1):
            p, q = pts[i], pts[i + 1]; d = q - p; L = max(np.hypot(*d), 1e-6)
            t = np.clip(((gx - p[0]) * d[0] + (gy - p[1]) * d[1]) / L ** 2, 0, 1); dx = gx - p[0] - t * d[0]; dy = gy - p[1] - t * d[1]
            w = np.maximum(wid[i] * (1 - t) + wid[i + 1] * t, .35); r = np.hypot(dx, dy) / w; m = r < best
            best[m] = r[m]; side[m] = (np.sign(d[0] * dy - d[1] * dx) * r)[m]; T[m] = ((i + t) / (n - 1))[m]; Wd[m] = w[m]
        m = np.clip((1 - best) * Wd + .5, 0, 1)
        sh = 1 + .30 * round_ * side + vein * np.exp(-(side / .16) ** 2) * .55 - .22 * step(.55, 1., np.abs(side)); sh *= .62 + .50 * step(0, .8, T)
        c = np.asarray(color)[None, None] * sh[..., None]
        if tip: c = c * (1 - (tip * step(.72, 1, T))[..., None]) + np.array([190, 168, 96.]) * (tip * step(.72, 1, T))[..., None]
        self.over(X0, Y0, X1, Y1, c, m)
    def leaf(self, x, y, L, w, ang, color, kind='ovale', curl=0.):
        """Une feuille : pied en (x, y) px, longueur L, demi-largeur w, direction ang."""
        r = int(max(L, w) * 1.25 + 4); X0, Y0, X1, Y1 = max(int(x) - r, 0), max(int(y) - r, 0), min(int(x) + r, self.W), min(int(y) + r, self.H)
        if X1 <= X0 or Y1 <= Y0: return
        gy, gx = np.mgrid[Y0:Y1, X0:X1] + .5; dx, dy = gx - x, gy - y; u = (dx * math.cos(ang) + dy * math.sin(ang)) / L; v = (-dx * math.sin(ang) + dy * math.cos(ang)) / w
        v = v - curl * np.clip(u, 0, 1) ** 2; uu = np.clip(u, 0, 1)
        if kind == 'erable':                                     # cinq lobes pointus
            cu, cv = u - .32, v * w / L; th = np.arctan2(cv, cu); rr = np.hypot(cu, cv); lob = np.zeros_like(u)
            for a, l in ((0, .68), (.95, .55), (-.95, .55), (1.95, .40), (-1.95, .40)):
                d = np.abs((th - a + math.pi) % (2 * math.pi) - math.pi); lob = np.maximum(lob, l * np.clip(1 - d / .62, 0, 1) ** .62)
            lob = np.maximum(lob * (1 + .06 * np.sin(th * 34)), .16); e = (lob - rr) * L; vein = np.zeros_like(u)
            for a in (0, .95, -.95, 1.95, -1.95): vein = np.maximum(vein, np.exp(-((np.sin(th - a) * rr * L) / max(L * .012, .8)) ** 2) * (np.cos(th - a) > 0))
            side = np.clip(cv / .5, -1, 1); stem = (np.abs(v * w) < max(L * .012, .8)) & (u > -.18) & (u < .3)
        else:
            if kind == 'lance': pr = np.sin(np.pi * uu ** .72) ** .9
            elif kind == 'aiguille': pr = np.minimum(1, uu * 9) * (1 - uu) ** .5
            else: pr = np.sin(np.pi * uu ** .62) ** .80 * (1 + .035 * np.sin(uu * 60))
            e = (pr - np.abs(v)) * w; e = np.minimum(e, np.minimum(u, 1 - u) * L + .5); ph = (uu * 9 - np.abs(v) * 1.5) % 1
            vein = np.maximum(np.exp(-(v * w / max(w * .06, .7)) ** 2), .45 * np.exp(-((ph - .5) / .10) ** 2) * (w > 9)); side = np.clip(v, -1, 1); stem = np.zeros_like(u, bool)
        m = np.clip(e + .5, 0, 1); m[stem] = 1
        sh = 1 + .20 * side - .20 * np.exp(-np.maximum(e, 0) / max(w * .10, 1.)) + .26 * vein + .10 * (uu - .5)
        c = np.asarray(color)[None, None] * sh[..., None]; self.over(X0, Y0, X1, Y1, c, m)
    def over(self, X0, Y0, X1, Y1, c, m):
        s = max(2, self.W // 260); A = self.rgb[Y0:Y1, X0:X1]                     # ombre portee sur ce qui est dessous
        sh = np.zeros_like(m); sh[s:, s // 2:] = m[:-s, :m.shape[1] - s // 2]; A *= (1 - .32 * sh * (1 - m))[..., None]
        A[:] = A * (1 - m[..., None]) + c * m[..., None]; B = self.al[Y0:Y1, X0:X1]; B[:] = np.maximum(B, m)
    def save(self, name, keep=None):
        if keep is not None:                                      # bande du bas de l'image (tige, pied) gardee
            y = int(keep * self.H); im = np.array(Image.fromarray(np.dstack([np.clip(self.fill, 0, 255), self.a * 255]).astype(np.uint8)).resize((self.W, self.H), Image.LANCZOS), float)
            self.rgb[y:] = im[y:, :, :3]; self.al[y:] = step(.35, .65, im[y:, :, 3] / 255)
        # la couleur est prolongee sous le vide : pas de lisere sombre dans les petites tailles
        c = self.rgb * self.al[..., None]; w0 = self.al.copy(); out = self.rgb * self.al[..., None]; need = 1 - self.al
        for r in (2, 6, 18, 54, 160):
            ww = box(w0, r); ok = (ww > .01); f = np.dstack([box(c[..., i], r) for i in range(3)]) / np.maximum(ww, 1e-6)[..., None]
            out += f * (need * ok)[..., None]; need = need * ~ok
        # luminosite moyenne : celle de l'original
        L = np.array([.3, .59, .11]); a0 = (self.o[..., :3] @ L * self.a).sum() / self.a.sum(); a1 = (out @ L * self.al).sum() / self.al.sum(); out *= np.clip(a0 * 1.04 / a1, .6, 2.2)
        q = np.dstack([np.clip(out, 0, 255), np.clip(self.al * 128, 0, 128)]).round().astype(np.uint8)
        p = OUT / f'{name}.rgba'
        if not p.exists() or p.read_bytes() != q.tobytes(): p.write_bytes(q.tobytes())
        Image.fromarray(q).save(OUT / f'{name}.png'); return {'name': name, 'rgba_file': str(p), 'width': self.W, 'height': self.H}


def hash_(s): return sum((i + 7) * ord(c) * 131 for i, c in enumerate(s))
def box(a, r):
    if r == 0: return a.copy()
    p = np.pad(a, ((r + 1, r), (r + 1, r)), 'edge').cumsum(0).cumsum(1); n = 2 * r + 1; return (p[n:, n:] - p[:-n, n:] - p[n:, :-n] + p[:-n, :-n]) / n ** 2
def noise(h, w, cy, cx, seed):
    g = np.random.default_rng(seed).random((cy, cx)); return np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255


def cluster(name, size, kind, ang, n=900, ratio=.42, side=1024, spread=.7, under=True, contrast=.35):
    """Masse de feuilles : du fond (sombre) vers l'avant (clair)."""
    s = Sheet(name, side); r = s.rng
    if under: s.under()
    pts = []
    while len(pts) < n:
        x, y = r.random(2)
        if s.mask(x, y) > .55: pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        d = i / n; a = (ang(x, y) if callable(ang) else ang) + r.normal(0, spread); L = size * s.W * r.uniform(.72, 1.2); c = s.col(x, y)
        ex, ey = x + math.cos(a) * L * .8 / s.W, y + math.sin(a) * L * .8 / s.H
        if not (0 < ex < 1 and 0 < ey < 1) or s.mask(ex, ey) < .3: L *= .62
        c = c * (1 - contrast + 2 * contrast * d) * r.uniform(.86, 1.14) * np.array([r.uniform(.93, 1.09), 1, r.uniform(.9, 1.05)])
        s.leaf(x * s.W - math.cos(a) * L * .4, y * s.H - math.sin(a) * L * .4, L, L * ratio * (1 if kind == 'erable' else r.uniform(.8, 1.1)), a, c, kind, r.normal(0, .25))
    return s


def blades(name, count, base, side=1024, wid=.02, lean=.16, keep=None, height=(.45, .97), top=0.):
    """Touffe d'herbe : brins courbes depuis le pied ; base = hauteur du sol dans l'image (0 haut .. 1 bas)."""
    s = Sheet(name, side); r = s.rng; s.al[:] = 0
    for i in range(count):
        d = i / count; x = r.uniform(.06, .94); h = r.uniform(*height) * (base - top) * (1 - .35 * d) * (1 - .35 * abs(x - .5)); b = lean * r.normal(.15, 1) + (x - .5) * .25
        t = np.linspace(0, 1, 12); px = (x + b * t ** 1.8) * s.W; py = (base - h * t + abs(b) * .25 * t ** 3) * s.H
        w = wid * s.W * r.uniform(.6, 1.15) * np.clip(1 - t, 0.02, 1) ** .65
        c = s.col(np.clip(px[6] / s.W, .02, .98), np.clip(py[6] / s.H, 0, .98)) * (.62 + .55 * d) * r.uniform(.85, 1.15) * np.array([r.uniform(.94, 1.1), 1, r.uniform(.88, 1.05)])
        s.stroke(np.c_[px, py], w, c, tip=.35 * (r.random() < .35))
    return s


def hanging(name, count, side=1024, wid=.006, wave=.02, long_=.5, down=(0, 1), under=True):
    """Brins ou mousse qui pendent (ou poussent dans la direction down) tant que l'original est plein."""
    s = Sheet(name, side); r = s.rng
    if under: s.under(.38, -.10)
    dx, dy = down
    for i in range(count):
        for _ in range(60):
            x, y = r.random(2)
            if s.mask(x, y) > .5: break
        L = 0.
        while L < long_ and 0 <= x + dx * (L + .02) < 1 and 0 <= y + dy * (L + .02) < 1 and s.mask(x + dx * (L + .02), y + dy * (L + .02)) > .4: L += .02
        L = max(L, .05) * r.uniform(.7, 1.12); t = np.linspace(0, 1, 9); a = wave * r.normal() ; ph = r.uniform(0, 6)
        off = a * np.sin(t * 3 + ph) - a * math.sin(ph); px = (x + dx * L * t + dy * off) * s.W; py = (y + dy * L * t + dx * off) * s.H
        d = i / count; c = s.col(np.clip(px[4] / s.W, 0, .99), np.clip(py[4] / s.H, 0, .99)) * (.6 + .6 * d) * r.uniform(.84, 1.16)
        s.stroke(np.c_[px, py], wid * s.W * r.uniform(.6, 1.2) * np.clip(1 - t, .04, 1) ** .55, c)
    return s


def frond(name, side=1024, pairs=9, stem=None, leaf=(.42, .075), keep=None, kind='lance', droop=.25):
    """Fougere : tige et folioles par paires ; stem = points (0..1) du pied a la pointe."""
    s = Sheet(name, side); r = s.rng; s.al[:] = 0; P = np.array(stem) * [s.W, s.H]; t = np.linspace(0, 1, 24); k = np.linspace(0, 1, len(P)); P = np.c_[np.interp(t, k, P[:, 0]), np.interp(t, k, P[:, 1])]
    for i in range(pairs):
        q = .14 + .84 * i / (pairs - 1); j = int(q * 23); p = P[j]; d = P[min(j + 1, 23)] - P[max(j - 1, 0)]; a = math.atan2(d[1], d[0]); l = leaf[0] * s.W * (1 - .62 * abs(q - .35) ** 1.3 - .25 * q)
        for sg in (-1, 1):
            aa = a + sg * (1.12 - .45 * q + r.normal(0, .06)); m = p + np.array([math.cos(aa), math.sin(aa)]) * l * .55
            c = s.col(np.clip(m[0] / s.W, .02, .97), np.clip(m[1] / s.H, .02, .97)) * r.uniform(.88, 1.14); s.leaf(*p, l, leaf[1] * s.W, aa, c * 1.05, kind, sg * droop)
    aa = math.atan2(*(P[-1] - P[-3])[::-1]); s.leaf(*P[-2], leaf[0] * .5 * s.W, leaf[1] * .8 * s.W, aa, s.col(P[-1][0] / s.W, min(P[-1][1] / s.H + .03, .98)), kind)
    s.stroke(P, .018 * s.W * (1.2 - t), s.col(P[12][0] / s.W, P[12][1] / s.H) * .8, round_=.8); return s


def vine(name, path, size, side=1024, n=26):
    """Liane : tige sinueuse et feuilles rondes des deux cotes."""
    s = Sheet(name, side); r = s.rng; s.al[:] = 0; P = np.array(path); k = np.linspace(0, 1, len(P)); t = np.linspace(0, 1, 40)
    Q = np.c_[np.interp(t, k, P[:, 0]), np.interp(t, k, P[:, 1])]; Q = np.array([Q[max(0, i - 2):i + 3].mean(0) for i in range(40)]) * [s.W, s.H]; s.stroke(Q, np.full(40, .011 * s.W), s.o[..., :3][s.a > .5].mean(0) * .55, round_=.9)
    for i in range(n * 3):
        q = Q[r.integers(1, 39)]; a = r.uniform(-.6, math.pi + .6); L = size * s.W * r.uniform(.7, 1.2); c = s.col(np.clip(q[0] / s.W, .02, .97), np.clip(q[1] / s.H, .02, .97)); c = c * (.7 + .5 * i / (n * 3)) * r.uniform(.9, 1.12)
        s.leaf(q[0], q[1], L, L * .42, a, c, 'ovale', r.normal(0, .2))
    return s


DOWN = math.pi / 2
radial = lambda cx, cy: (lambda x, y: math.atan2(y - cy, x - cx))
MAKE = {
    'fora-foliage': lambda n: cluster(n, .13, 'erable', DOWN, 620, 1., spread=1.6).save(n),
    'vol-bushbase-01': lambda n: cluster(n, .085, 'ovale', DOWN, 1100, .40, spread=1.0).save(n),
    'ctyslumc-vine-hang-a': lambda n: cluster(n, .066, 'ovale', DOWN, 1700, .36, spread=.75).save(n),
    'stdm-bush-01': lambda n: cluster(n, .055, 'lance', DOWN, 1500, .20, spread=.35).save(n),
    'ctyslumc-bush-01': lambda n: cluster(n, .055, 'lance', DOWN, 1500, .20, spread=.35).save(n),
    'stdm-flowerbed-small': lambda n: cluster(n, .07, 'ovale', -DOWN, 1300, .42, 512, spread=1.7).save(n),
    'temple_leaf01': lambda n: cluster(n, .13, 'lance', -DOWN, 420, .16, spread=.7, under=False).save(n),
    'temple_leaf02': lambda n: cluster(n, .16, 'lance', radial(.5, .5), 620, .15, spread=.3).save(n),
    'vola-grass-blob': lambda n: cluster(n, .20, 'aiguille', radial(-.1, -.1), 2600, .035, spread=.16).save(n),
    'des-low-pinetree-leaf-01': lambda n: cluster(n, .12, 'aiguille', -DOWN, 1700, .06, 512, spread=.55).save(n),
    'des-low-palm-leaf-01': lambda n: hanging(n, 420, 512, .012, .02, .9, (.12, -.99)).save(n),
    'fora-shrub-hanging-growth': lambda n: cluster(n, .20, 'lance', DOWN, 520, .13, spread=.8).save(n),
    'fora-shrub-growth': lambda n: cluster(n, .12, 'lance', -DOWN, 320, .2, 512, spread=1., under=False).save(n),
    'fora-grass-fringe': lambda n: hanging(n, 1300, 1024, .0042, .006, .95).save(n),
    'stdm-flowerbed-flowers-a': lambda n: cluster(n, .055, 'ovale', DOWN, 900, .5, 512, spread=3., under=False).save(n),
    'city-farm-wall-vine': lambda n: vine(n, [(.55, 0), (.75, .12), (.6, .28), (.45, .38), (.7, .52), (.6, .7), (.3, .88), (.75, .97)], .17).save(n),
    'city-slum-vine': lambda n: vine(n, [(.2, .02), (.6, .1), (.75, .25), (.45, .35), (.5, .5), (.75, .62), (.55, .82), (.15, .93)], .11).save(n),
    'vol-shrub-plant': lambda n: frond(n, 1024, 8, [(.52, .99), (.5, .75), (.47, .45), (.5, .16)], (.46, .062)).save(n),
    'fora-shrub-weed': lambda n: frond(n, 1024, 8, [(.7, .99), (.6, .75), (.55, .5), (.52, .14)], (.46, .045)).save(n),
}
for g in ('fora', 'rub', 'vol', 'for'): MAKE[f'{g}-shrub-grass'] = lambda n: blades(n, 46, .99, 1024, .030, .13).save(n)
for g in ('fora', 'for'): MAKE[f'{g}-shrub-asian-grass'] = lambda n: blades(n, 120, .86, 1024, .024, .15, height=(.5, .98)).save(n, .86)
for g in ('city-farm-shrub-overhang', 'city-slum-shrub-overhang', 'city-farm-shrub-overhang-02', 'city-slum-shrub-overhang-02'):
    MAKE[g] = lambda n: cluster(n, .075, 'ovale', DOWN, 1500, .34, spread=.8).save(n)
for g in ('rub-grass-fringe', 'stdm-grass-fringe'): MAKE[g] = lambda n: hanging(n, 700, 1024, .0055, .006, .95).save(n)
for g in ('vola-grass-fringe-05', 'vola-grass-fringe-05-HI', 'vola-grass-fringe-full'): MAKE[g] = lambda n: hanging(n, 1500, 1024, .012, .02, .16).save(n)
for g in ('for-shrub-moss', 'fora-shrub-moss'): MAKE[g] = lambda n: hanging(n, 700, 1024, .005, .008, .6, under=False).save(n)
for g in ('sewer-moss-01', 'sewer-hang-moss-01'): MAKE[g] = lambda n: hanging(n, 1500, 1024, .0055, .02, .16, (-1, .05)).save(n)


if __name__ == '__main__':
    want = [a for a in sys.argv[1:] if not a.startswith('--')]; done = {}
    for n in want or MAKE: done[n] = MAKE[n](n); print(n, flush=True)
    f = HERE / 'textures.json'; old = {t['name']: t for t in json.loads(f.read_text())['textures']} if f.exists() else {}
    old.update(done); f.write_text(json.dumps({'textures': [old[k] for k in sorted(old) if k in MAKE]}, indent=1))
    if '--planche' in sys.argv:
        N = list(done); W = 300; im = Image.new('RGB', (6 * W, (len(N) + 2) // 3 * (W + 14)), (95, 95, 110)); d = ImageDraw.Draw(im)
        for i, n in enumerate(N):
            x, y = i % 3 * 2 * W, i // 3 * (W + 14)
            for k, p in enumerate((ROOT / INV[n]['png'], OUT / f'{n}.png')):
                t = Image.open(p).convert('RGBA'); s = (W - 4) / max(t.size); t = t.resize((int(t.width * s), int(t.height * s)), Image.LANCZOS); im.paste(t.convert('RGB'), (x + k * W, y + 14), t.getchannel('A').point(lambda v: min(255, v * 2)))
            d.text((x, y), n, fill=(255, 255, 255))
        im.save(ROOT / 'qa/_pl.png')
