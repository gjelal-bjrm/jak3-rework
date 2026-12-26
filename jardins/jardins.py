"""Jardins de Haven : vraies fleurs a petales a la place des cones jaunes, gazon en brins sur les pelouses, sol de gazon neuf.
  <python de Blender> jardins/jardins.py [niveau ...]   -> jardins/geo/<niveau>-jardin-patch.json, jardins/*.rgba, jardins/textures.json"""
import json, sys, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
H = Path(__file__).resolve().parent; R = H.parent; G = H / 'geo'; G.mkdir(exist_ok=True); BRIDGE = R / 'engine-build/bin/Release/palace_mesh_bridge.exe'
# lieux sans gazon : (x, z, rayon) des bassins
VIDES = {'ctyslumb': [(620.937, -246.729, 3.75)], 'ctyslumc': [(558.4, -556.4, 12.4)], 'slumbset': [(497.328, -28.388, 3.75)]}
DENSITE = 13.; rng = np.random.default_rng(12)


def bruit(w, h, fx, fy, seed):
    g = np.random.default_rng(seed).random((fy, fx)); x = np.arange(w) * fx / w; y = np.arange(h) * fy / h; i, j = x.astype(int), y.astype(int); a, b = x - i, y - j; a, b = a*a*(3-2*a), (b*b*(3-2*b))[:, None]
    t = lambda q, p: g[np.ix_(q % fy, p % fx)]; return (t(j, i) * (1-a) + t(j, i+1) * a) * (1-b) + (t(j+1, i) * (1-a) + t(j+1, i+1) * a) * b


def gazon(n=1024):
    """Gazon vu de dessus : 46 000 brins poses du plus bas (sombre) au plus haut (clair), chacun avec son ombre."""
    im = np.zeros((n, n, 3)) + [.13, .17, .065]; g = np.random.default_rng(3); fr = sum(bruit(n, n, 3 * 2**k, 3 * 2**k, 60 + k) * .5**(k + 1) for k in range(4)); N = 46000
    x, y = g.random(N) * n, g.random(N) * n; a = g.random(N) * 2 * np.pi; L = g.uniform(16, 38, N); w = g.uniform(1.1, 2.1, N); h = np.sort(g.random(N)); ton = g.random(N)
    for s in range(26):
        t = s / 25; px = x + np.cos(a) * L * t + np.cos(a + 1.6) * L * .18 * t * t; py = y + np.sin(a) * L * t + np.sin(a + 1.6) * L * .18 * t * t; ep = w * (1 - t ** 2.5) + .25
        for o in (-1, 0, 1):
            qx, qy = px - np.sin(a) * o * ep * .8, py + np.cos(a) * o * ep * .8; i, j = qy.astype(int) % n, qx.astype(int) % n; f = fr[i, j]
            c = (np.array([.24, .35, .12])[None] * (1 - ton)[:, None] + np.array([.40, .47, .17])[None] * ton[:, None]) * ((.42 + .72 * h) * (.62 + .50 * t) * (1 + .10 * o) * (.80 + .42 * f))[:, None]
            garde = (o == 0) | (ep > 1.); im[i[garde], j[garde]] = c[garde]
    return im


def atlas():
    """0-.25 petale jaune, .25-.5 petale blanc rose, .5-.62 coeur, .75-1 tige et feuille. v : 0 pointe, 1 pied."""
    W, HH = 512, 256; im = np.zeros((HH, W, 3)); v = np.linspace(0, 1, HH)[:, None]; n = bruit(W, HH, 128, 6, 4) * .6 + bruit(W, HH, 220, 8, 5) * .4
    def zone(a, b, tip, mid, base, k=.16):
        i, j = int(a * W), int(b * W); u = np.linspace(-1, 1, j - i)[None]; t = np.array(tip) * (1 - v)[..., None]**1.2 + 0; c = np.where((v < .55)[..., None], np.array(tip) + (np.array(mid) - tip) * (v / .55)[..., None], np.array(mid) + (np.array(base) - mid) * ((v - .55) / .45)[..., None])
        im[:, i:j] = c * (1 + (n[:, i:j] - .5) * k * 2 - .10 * u**2 + .10 * np.exp(-(u / .09)**2) * (v > .3))[..., None]
    zone(0, .25, (.98, .80, .16), (.95, .66, .07), (.72, .36, .03)); zone(.25, .5, (.93, .55, .76), (.86, .36, .62), (.60, .16, .40)); zone(.5, .625, (.62, .34, .06), (.45, .22, .04), (.30, .14, .03), .5); zone(.625, .75, (.98, .84, .30), (.93, .70, .14), (.70, .42, .06), .4)
    zone(.75, 1., (.44, .58, .20), (.30, .46, .14), (.16, .28, .08)); return im


def ecrit(nom, im): q = np.dstack([np.clip(im, 0, 1) * 255, np.full(im.shape[:2], 255)]).astype(np.uint8); q.tofile(H / f'{nom}.rgba'); Image.fromarray(q[..., :3]).save(H / f'{nom}.png'); return {'name': nom, 'page': 'remaster-jardins', 'width': q.shape[1], 'height': q.shape[0], 'rgba_file': str(H / f'{nom}.rgba')}


class Plante:
    """Accumule des triangles (position, uv, eclat)."""
    def __init__(self): self.t = []
    def quad(self, a, b, c, d): self.t += [(a, b, c), (a, c, d)]
    def bande(self, axe, lar, zone, ecl, bas=1.):        # axe : points de la base a la pointe ; lar : demi-largeurs (vecteurs)
        u0, u1 = zone; n = len(axe) - 1; P = [(axe[i] - lar[i], axe[i] + lar[i], bas * (1 - i / n), ecl[i]) for i in range(n + 1)]
        for (a0, a1, va, ea), (b0, b1, vb, eb) in zip(P, P[1:]): self.quad((a0, (u0, va), ea), (a1, (u1, va), ea), (b1, (u1, vb), eb), (b0, (u0, vb), eb))


def base_ortho(d): d = d / np.linalg.norm(d); a = np.cross(d, [0, 1., .01]); a /= np.linalg.norm(a); return a, np.cross(a, d), d


def fleur(pied, tete, r, rose=False, simple=False):
    """Tige courbe, deux feuilles, six petales creuses en coupe, coeur bombe."""
    p = Plante(); h = tete[1] - pied[1]; m = (pied + tete) / 2 + np.array([rng.normal(0, .06), 0, rng.normal(0, .06)]) * h; T = [pied * (1-t)**2 + 2 * m * t * (1-t) + tete * t**2 for t in np.linspace(0, 1, 4 if not simple else 3)]; e = (.0075 if not simple else .004) * (1 + h)
    for k in range(2 if not simple else 1): d = np.array([np.cos(k * 1.57 + 1), 0, np.sin(k * 1.57 + 1)]) * e; p.bande(T, [d] * len(T), (.77, .84), np.linspace(.62, 1, len(T)))
    axe = tete - m + np.array([rng.normal(0, .5), 0, rng.normal(0, .5)]) * h * .5; a, b, d = base_ortho(axe); n = 5 if rose else 6; tour = rng.random() * 6.28; ferme = rng.uniform(.15, .75)
    if not simple:
        for k in range(2):
            w = rng.random() * 6.28; q = np.array([np.cos(w), 0, np.sin(w)]); s = np.array([-q[2], 0, q[0]]); L = h * rng.uniform(.38, .6); c = pied + (m - pied) * .15
            p.bande([c + q * L * t * .62 + np.array([0, L * (t * 1.05 - .62 * t * t), 0]) for t in (0, .4, .75, 1)], [s * L * x for x in (.03, .085, .06, .002)], (.86, .99), (.60, .85, 1., 1.05))
    for k in range(n):
        w = tour + 6.2832 * k / n + rng.normal(0, .05); o = a * np.cos(w) + b * np.sin(w); s = -a * np.sin(w) + b * np.cos(w); L = r * rng.uniform(.9, 1.1)
        ecl = .86 + .22 * max(0., (d * .8 + o * -.2)[1]) + .08 * o[1]; pas = (0, .3, .62, .88, 1) if not simple else (0, .55, 1); lar = (.12, .30, .40, .27, .06) if not simple else (.14, .42, .16)
        p.bande([tete + o * L * t + d * L * (ferme * t * t * .9 + .10 * t - .30 * t**4) for t in pas], [s * L * x for x in lar], (.255, .495) if rose else (.005, .245), [ecl * (.80 + .25 * t) for t in pas], .95)      # v = 1 est reserve au pied (vent et passage de Jak)
    c = tete + d * r * .13; z = (.63, .74) if rose else (.51, .62); q = 6 if not simple else 4; u = [tete + d * r * .03 + (a * np.cos(6.2832 * k / q) + b * np.sin(6.2832 * k / q)) * r * .20 for k in range(q)]
    for k in range(q): p.t.append(((u[k], (z[0], .8), .85), (u[(k + 1) % q], (z[1], .8), .85), (c, (sum(z) / 2, .1), 1.05)))
    return p.t


def composantes(fs):
    par = {}
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    cle = lambda v: tuple(round(c, 2) for c in v['p'])
    for t in fs:
        k = [cle(v) for v in t['vertices']]
        for x in k: par.setdefault(x, x)
        par[f(k[0])] = f(k[1]); par[f(k[1])] = f(k[2])
    out = {}
    for t in fs: out.setdefault(f(cle(t['vertices'][0])), []).append(t)
    return list(out.values())


def patch(level, tex):
    T = Path(tempfile.mkdtemp()); s = json.load(open(R / f'fontaines/geo/sel-{level}.json')); s['materials'] = ['ctyslumc-grass', 'cityslumc-grass-yellow', 'cityslumc-grass', 'ctyslumc-flowerbed-flowers-a']; s.pop('tree_types', None); json.dump(s, open(T / 's.json', 'w'))
    subprocess.run([str(BRIDGE), '--export-selected', str(R / f'remaster-build/bases/{level}.fr3'), str(T / 's.json'), str(T / 'e.json')], check=True, capture_output=True); F = json.load(open(T / 'e.json'))['faces']
    sol = [f for f in F if f['material'] == 'ctyslumc-grass' and f['geom'] == 0]; massif = [f for f in F if 'flowerbed' in f['material'] and f['geom'] == 0]; jaune = [f for f in F if f['material'] == 'cityslumc-grass-yellow']; herbe = [f for f in F if f['material'] == 'cityslumc-grass']
    S = np.array([[v['p'] for v in f['vertices']] for f in sol]); HB = np.array([np.mean([v['p'] for v in f['vertices']], 0) for f in herbe]); add, remove = [], []
    # une seule lumiere par plante : celle de la touffe du jeu la plus proche, dans la moitie la mieux eclairee
    # lumiere d'une touffe = palette du jeu (0 = ciel, 2 et 3 = soleil) x teinte du sommet ; on garde celles proches du bon eclairage
    ecl = np.array([np.mean([(np.mean(v['pal'][:3]) + np.mean(v['pal'][6:12])) * np.mean(v['rgba']) for v in f['vertices']]) for f in herbe]); cible = np.quantile(ecl, .80); bon = np.flatnonzero(np.abs(ecl / cible - 1) < .12); HB = HB[bon]; print('sources', len(bon), 'sur', len(herbe), np.quantile(ecl, [0, .2, .5, .8, 1]).round())
    def source(p): f = herbe[bon[((HB - p)**2).sum(1).argmin()]]; return f, [v['color'] for v in f['vertices']], np.mean([v['rgba'] for v in f['vertices']], 0)
    def pose(tris, nom, src, gain=1., teinte=(1, 1, 1)):
        f, ci, rgba = src; rgba = rgba * np.array(teinte); b = {k: f[k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group')}
        for t in tris: add.append({**b, 'texture': nom, 'vertices': [{'p': [round(float(x), 3) for x in p], 'uv': [round(float(uv[0]) * 4096, 1), round(float(uv[1]) * 4096, 1)], 'color_indices': ci, 'color_weights': [1., 0., 0.], 'rgba': [int(np.clip(c * e * gain, 0, 255)) for c in rgba]} for p, uv, e in t]})
    def hauteur(x, z):       # sol sous un point
        a, b, c = S[:, 0], S[:, 1], S[:, 2]; d = (b[:, 2]-c[:, 2])*(a[:, 0]-c[:, 0]) + (c[:, 0]-b[:, 0])*(a[:, 2]-c[:, 2]); d = np.where(np.abs(d) < 1e-9, 1e-9, d); u = ((b[:, 2]-c[:, 2])*(x-c[:, 0]) + (c[:, 0]-b[:, 0])*(z-c[:, 2])) / d; v = ((c[:, 2]-a[:, 2])*(x-c[:, 0]) + (a[:, 0]-c[:, 0])*(z-c[:, 2])) / d
        k = (u > -.01) & (v > -.01) & (u + v < 1.01); y = u*a[:, 1] + v*b[:, 1] + (1-u-v)*c[:, 1]; return y[k]
    nf = 0
    for fs in composantes(jaune):
        P = np.array([v['p'] for f in fs for v in f['vertices']]); c = P.mean(0); y = hauteur(c[0], c[2]); y = y[(y < P[:, 1].min() + .3) & (y > P[:, 1].min() - 2.2)]
        remove += [{**{k: f[k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group', 'stream_index')}, 'original_positions': [v['p'] for v in f['vertices']]} for f in fs]; g = y.max() if len(y) else P[:, 1].min() - .6; src = source(c)
        # une fleur du jeu devient un petit bouquet de trois a cinq fleurs, de tailles et de hauteurs differentes
        for k in range(int(rng.integers(3, 6))):
            w, q = rng.random() * 6.28, (0 if k == 0 else rng.uniform(.10, .42)); x, z = c[0] + np.cos(w) * q, c[2] + np.sin(w) * q; yy = hauteur(x, z); yy = yy[np.abs(yy - g) < .5]
            if k and not len(yy): continue
            gg = yy.max() if len(yy) else g; h = np.clip(P[:, 1].max() - g, .3, .8) * (1. if k == 0 else rng.uniform(.45, .9)); pose(fleur(np.array([x, gg - .02, z]), np.array([x + rng.normal(0, .08), gg + h, z + rng.normal(0, .08)]), rng.uniform(.075, .115)), 'fleur-jardin-v1', src, 1.25); nf += 1
    aire = np.linalg.norm(np.cross(S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]), axis=1) / 2; nt = int(aire.sum() * DENSITE); k = rng.choice(len(S), nt, p=aire / aire.sum()); r1, r2 = np.sqrt(rng.random(nt)), rng.random(nt); Q = S[k, 0] * (1 - r1)[:, None] + S[k, 1] * (r1 * (1 - r2))[:, None] + S[k, 2] * (r1 * r2)[:, None]
    garde = np.ones(nt, bool)
    for x, z, r in VIDES.get(level, []): garde &= np.hypot(Q[:, 0] - x, Q[:, 2] - z) > r
    Q = Q[garde]; n = 0; taches = np.sin(Q[:, 0] * .9 + 2 * np.sin(Q[:, 2] * .5)) * np.sin(Q[:, 2] * .8 + 1.7 * np.sin(Q[:, 0] * .4)); cache = {}
    for q, t in zip(Q, taches):
        c = (int(q[0] // 2), int(q[2] // 2)); src = cache.setdefault(c, None) or cache.setdefault((c, 0), source(q)); tri = []; hh = .15 + .085 * (t + 1) * rng.random()
        for _ in range(5):
            w = rng.random() * 6.28; d = np.array([np.cos(w), 0, np.sin(w)]); s = np.array([-d[2], 0, d[0]]); p = q + d * rng.random() * .07; p[1] -= .015; h = hh * rng.uniform(.65, 1.25); l = rng.uniform(.010, .017)
            tri.append(((p - s * l, (0, 1), .8), (p + s * l, (1, 1), .8), (p + d * h * rng.uniform(.25, .75) + [0, h, 0], (.5, 0), rng.uniform(.95, 1.2)))); n += 1
        pose(tri, 'herbe-gazon-v1', src)
        if t > .55 and rng.random() < .035: pose(fleur(q, q + [rng.normal(0, .03), rng.uniform(.14, .24), rng.normal(0, .03)], rng.uniform(.028, .042), rose=rng.random() < .6, simple=True), 'fleur-jardin-v1', src, 1.25)
    # parterres roses : les plaques plates du jeu sont effacees (image transparente), une vraie fleur pousse la ou l'image en montrait une
    A = np.array(Image.open(next((R / '../../active/jak3/data/decompiler_out/jak3/textures').glob('ctyslum*/ctyslumc-flowerbed-flowers-a.png'))).convert('RGBA'))[..., 3] / 255.; np_ = 0
    for f in massif:
        P = np.array([v['p'] for v in f['vertices']]); U = np.array([v['uv'] for v in f['vertices']]); m = np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) / 2 * 30; m = int(m + rng.random())
        for r1, r2 in zip(np.sqrt(rng.random(m)), rng.random(m)):
            w = np.array([1 - r1, r1 * (1 - r2), r1 * r2]); u = w @ U
            if A[int(u[1] % 1 * A.shape[0]), int(u[0] % 1 * A.shape[1])] < A.max() * .30: continue
            q = w @ P; q = q - [0, .10, 0]; pose(fleur(q, q + [rng.normal(0, .035), rng.uniform(.17, .30), rng.normal(0, .035)], rng.uniform(.048, .070), rose=True, simple=True), 'fleur-jardin-v1', source(q), 1.3, [(1, 1, 1), (.86, .84, 1.16), (1.06, 1.25, 1.1)][rng.choice(3, p=[.55, .27, .18])]); np_ += 1
    print('parterres', np_)
    out = G / f'{level}-jardin-patch.json'; json.dump({'description': 'Jardins de Haven', 'new_textures': tex, 'remove': remove, 'add': add}, open(out, 'w'), separators=(',', ':')); print(level, 'fleurs', nf, 'brins', n, 'triangles', len(add), out.stat().st_size // 10**6, 'Mo')


if __name__ == '__main__':
    sol = gazon(); t = ecrit('gazon-sol', sol); np.zeros((64, 64, 4), np.uint8).tofile(H / 'vide.rgba'); vide = {'name': 'ctyslumc-flowerbed-flowers-a', 'width': 64, 'height': 64, 'rgba_file': str(H / 'vide.rgba')}; json.dump({'textures': [{**t, 'name': 'ctyslumc-grass'}, vide]}, open(H / 'textures.json', 'w'), indent=1)
    v = np.linspace(0, 1, 128)[:, None, None]; u = np.linspace(-1, 1, 32)[None, :, None]; brin = (np.array([.47, .56, .21]) * (1 - v) + np.array([.20, .30, .10]) * v) * (1 + .12 * u + .12 * np.exp(-(u / .15)**2)); tex = [ecrit('herbe-gazon-v1', brin * np.ones((128, 32, 1))), ecrit('fleur-jardin-v1', atlas())]
    for l in sys.argv[1:] or ('ctyslumb', 'ctyslumc', 'slumbset'): patch(l, tex)
