"""Palmiers du marche de Spargus : couronne complete (26 palmes a folioles) et jupe de palmes seches.
  <python de Blender> plants-v4/palmiers.py        -> plants-v4/geo/wascityb-palmiers-patch.json
Les palmes restent dans les exemplaires « tie_wind » du jeu : le vent d'origine les anime. Troncs inchanges."""
import sys, math; sys.path.insert(0, 'palais'); from commun import *
SRC = R / 'city-remaster/cliffs/wascityb-before-cliffs.fr3'; LEAF, DEAD = 'city-palm-leaf-v2', 'city-palm-dead-v2'
W = [f for f in exporte(['market-palm-leaf-v1', 'wascity-palm-beard'], types=('tie_wind',), pal=False, src=SRC) if f['geom'] == 0]
T = [f for f in exporte(['market-palm-trunk-v1'], types=('tie',), pal=False, src=SRC) if f['geom'] == 0]
unit = lambda v: v / max(np.linalg.norm(v), 1e-9)
UP = np.array([0., 1, 0])


class Mesh:
    def __init__(s): s.p, s.n, s.uv, s.t = [], [], [], []
    def v(s, p, n, u, v): s.p.append(p); s.n.append(n); s.uv.append((u, v)); return len(s.p) - 1
    def quad(s, tex, a, b, c, d): s.t += [(tex, a, b, c), (tex, a, c, d)]


def strip(m, tex, rows, half, col, nrm):
    """Foliole pliee en V : rows = axe, half = demi-largeur a chaque rang (0 = pointe)."""
    prev = None; u0 = col / 4; k = len(rows) - 1
    for i, (p, w) in enumerate(zip(rows, half)):
        ax = unit(rows[min(i + 1, k)] - rows[max(i - 1, 0)]); side = unit(np.cross(nrm, ax)); up = unit(np.cross(ax, side)); v = 1 - i / k; N = nrm
        ring = [m.v(p, N, u0 + .125, .005)] if i == k else [m.v(p - side * w + up * w * .4, unit(N - side * .45), u0 + .015, v), m.v(p - up * w * .25, N, u0 + .125, v), m.v(p + side * w + up * w * .4, unit(N + side * .45), u0 + .235, v)]
        if prev:
            if len(ring) == 1: m.t += [(tex, prev[0], prev[1], ring[0]), (tex, prev[1], prev[2], ring[0])]
            else: m.quad(tex, prev[0], prev[1], ring[1], ring[0]); m.quad(tex, prev[1], prev[2], ring[2], ring[1])
        prev = ring


def frond(m, rng, C, az, elev, L, bend, heart, tex=LEAF):
    n = 14; P = [C.copy()]; D = []; h = np.array([math.cos(az), 0, math.sin(az)]); tw = rng.uniform(-.25, .25)
    for i in range(n):
        s = (i + .5) / n; a = elev - bend * s ** 1.25; hh = unit(h + np.cross(UP, h) * tw * s); D.append(hh * math.cos(a) + UP * math.sin(a)); P.append(P[-1] + D[-1] * L / n)
    P = np.array(P); D = np.array(D + [D[-1]]); at = lambda s: np.array([np.interp(s * n, range(n + 1), P[:, k]) for k in range(3)]); dr = lambda s: unit(np.array([np.interp(s * n, range(n + 1), D[:, k]) for k in range(3)]))
    prev = None                                                    # rachis : large et plat au pied, fin au bout
    for i in range(n + 1):
        s = i / n; d = D[i]; sd = unit(np.cross(UP, d) + 1e-6); u = np.cross(d, sd); r = L * (.0125 * (1 - s) ** 1.2 + .0018); q = 1.7 - .7 * min(1, s * 5)
        ring = [m.v(P[i] + sd * math.cos(b) * r * q + u * math.sin(b) * r, unit(sd * math.cos(b) + u * math.sin(b)), .06 + .13 * j / 5, .30 - .28 * s) for j, b in enumerate(np.linspace(0, 6.2832, 6))]
        if prev:
            for j in range(5): m.quad(tex, prev[j], prev[j + 1], ring[j + 1], ring[j])
        prev = ring
    pairs = 40
    for k in range(pairs):
        for g in (-1, 1):
            s = .13 + .86 * (k + .5 + g * .2) / pairs + rng.uniform(-.004, .004); d = dr(s); sd = unit(np.cross(UP, d) + 1e-6) * g; u = unit(np.cross(d, sd)) * g; u = u if u[1] > 0 else -u
            q = (s - .13) / .87; l = L * .185 * (math.sin(math.pi * (.13 + .80 * q)) ** .75) * rng.uniform(.88, 1.10); sweep = math.radians(24 + 38 * q + rng.uniform(-7, 7)); lift = math.radians(28 - 30 * q + rng.uniform(-14, 14) + (20 if k % 3 == 0 else 0))
            e = unit((sd * math.cos(lift) + u * math.sin(lift)) * math.cos(sweep) + d * math.sin(sweep)); o = at(s); drop = rng.uniform(.16, .36) * l
            rows = [o, o + e * l * .5 - UP * drop * .22, o + e * l * .97 - UP * drop]; w = L * .0066 * (.75 + .5 * math.sin(math.pi * q)); N = unit(.55 * unit(u + .3 * UP) + .55 * unit(o - heart))
            strip(m, tex, rows, [w * .55, w, 0], rng.integers(4), N)


def skirt(m, rng, c, y1, y0, r1, r0, count):
    """Palmes seches rabattues le long du tronc : lanieres longues, serrees en haut, evasees et dechirees en bas."""
    for k in range(count):
        a = 6.2832 * (k + rng.uniform(-.4, .4)) / count; h = np.array([math.cos(a), 0, math.sin(a)]); s = np.cross(UP, h); H = (y1 - y0) * rng.uniform(.70, 1.12); swing = rng.uniform(-.35, .35); k0 = rng.uniform(.75, 1.15); rows = []
        for t in (0, .22, .5, .78, 1.): rows.append(np.array([c[0], y1 + .25 - H * t, c[2]]) + h * (r1 + (r0 * k0 - r1) * (.75 * math.sin(min(1, t * 1.5) * 1.57) + .25 * t)) + s * swing * t * t)
        w = rng.uniform(.10, .19); strip(m, DEAD, rows, [w * .8, w, w * .95, w * .6, 0], rng.integers(4), unit(h + .25 * UP))


tops = []
for c in composantes(T):
    q = pos(c).reshape(-1, 3)
    if np.ptp(q[:, 1]) < 8: continue
    tops.append(q[q[:, 1] > q[:, 1].max() - .6].mean(0))
uniq = []
for t in tops:
    if all(np.linalg.norm(t - u) > 1.5 for u in uniq): uniq.append(t)
print('troncs', len(tops), 'distincts', len(uniq))
G = collections.defaultdict(list)
for f in W: G[f['material'], f['draw'], f['group'], f['instance']].append(f)
box = {k: (pos(v).reshape(-1, 3).min(0), pos(v).reshape(-1, 3).max(0)) for k, v in G.items()}
remove, add = [], []; palms = collections.defaultdict(list); seen = []
for k, fs in sorted(G.items(), key=lambda x: x[0][3]):
    remove += [{**{q: f[q] for q in ('tree_type', 'geom', 'tree', 'draw', 'group', 'instance', 'stream_index')}, 'original_positions': [v['p'] for v in f['vertices']]} for f in fs]
    lo, hi = box[k]
    if any(np.abs(lo - a).max() < .05 and np.abs(hi - b).max() < .05 for a, b in seen): continue      # exemplaire pose deux fois : un seul suffit
    seen.append((lo, hi)); mid = (lo + hi) / 2; j = min(range(len(uniq)), key=lambda i: np.linalg.norm((mid - uniq[i])[[0, 2]]) + .3 * abs(mid[1] - uniq[i][1])); palms[j].append(k)


def emit(m, k):
    fs = G[k]; V = np.array([v['p'] for f in fs for v in f['vertices']]); C = [v['color'] for f in fs for v in f['vertices']]; P = np.array(m.p); near = np.concatenate([((P[s:s + 2000, None] - V[None, ::3]) ** 2).sum(-1).argmin(1) for s in range(0, len(P), 2000)]) * 3
    rec = [{'p': [round(float(x), 3) for x in p], 'uv': [round(float(u[0]), 4), round(float(u[1]), 4)], 'normal': [round(float(x), 3) for x in n], 'color_indices': [int(C[i])] * 3, 'color_weights': [1, 0, 0]} for p, n, u, i in zip(m.p, m.n, m.uv, near)]
    b = {'tree_type': 'tie_wind', 'geom': 0, 'tree': fs[0]['tree'], 'draw': k[1], 'group': k[2], 'instance': k[3]}
    for t, a, c, d in m.t: add.append({**b, 'texture': t, 'vertices': [rec[a], rec[c], rec[d]]})


for j, ks in sorted(palms.items()):
    top = uniq[j]; rng = np.random.default_rng(int(abs(top[0]) * 10)); leaf = [k for k in ks if 'leaf' in k[0]]; beard = [k for k in ks if 'beard' in k[0]]
    if not leaf: print('sans palmes', j, ks); continue
    L = np.median([np.hypot(*(box[k][1] - box[k][0])[[0, 2]]) for k in leaf]) / 2 * 1.05; heart = top - UP * L * .22; M = [Mesh() for _ in leaf]; N = 27
    for i in range(N):
        q = i / (N - 1); elev = math.radians(82 - 92 * q ** .9 + rng.uniform(-6, 6)); az = i * 2.39996 + rng.uniform(-.2, .2); start = top + np.array([math.cos(az), 0, math.sin(az)]) * (.12 + .45 * q) - UP * (.15 + .75 * q)
        frond(M[i % len(leaf)], rng, start, az, elev, L * (.80 + .28 * math.sin(math.pi * min(1, q * .8 + .15))) * rng.uniform(.93, 1.05), math.radians(62 + 38 * math.sin(math.pi * min(1, .25 + q * .6)) + rng.uniform(-9, 9)), heart)
    for m, k in zip(M, leaf): emit(m, k)
    for k in beard:
        lo, hi = box[k]; m = Mesh(); c = (lo + hi) / 2; r = (hi - lo)[[0, 2]].min() / 2; skirt(m, rng, c, hi[1], lo[1], min(.62, r * .4), r * .80, 46); skirt(m, rng, c, hi[1] - .4, lo[1] + .3, min(.55, r * .35), r * .58, 26); emit(m, k)
    print('palmier', j, top.round(1), 'palmes', len(leaf), 'jupes', len(beard), 'L %.1f' % L, 'total', len(add))
P3 = R / 'desert-remaster/plants-v3'; P4 = R / 'plants-v4'
for f, k in (('fan-leaf', (.72, .74, .60)), ('fan-dead', (.88, .75, .72))):                  # vert plus profond, paille moins verte (la lumiere du jeu jaunit)
    a = np.fromfile(P3 / f'{f}.rgba', np.uint8).reshape(-1, 4).astype(float); a[:, :3] *= k; a.clip(0, 255).astype(np.uint8).tofile(P4 / f'palmier-{f}.rgba')
B = SRC.read_bytes()
json.dump({'description': 'Spargus : palmiers du marche', 'level': 'wascityb', 'source_fr3': {'path': str(SRC), 'bytes': len(B), 'sha256': hashlib.sha256(B).hexdigest()}, 'remove': remove, 'add': add, 'new_textures': [{'name': LEAF, 'page': 'remaster-market-plants', 'width': 512, 'height': 1024, 'rgba_file': str(P4 / 'palmier-fan-leaf.rgba')}, {'name': DEAD, 'page': 'remaster-market-plants', 'width': 512, 'height': 512, 'rgba_file': str(P4 / 'palmier-fan-dead.rgba')}]}, open(R / 'plants-v4/geo/wascityb-palmiers-patch.json', 'w'), separators=(',', ':'))
print(len(remove), 'retires', len(add), 'ajoutes')
