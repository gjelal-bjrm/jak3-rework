"""Troncs et racines des palmiers du desert, refaits en volume (26/12).

  <python de Blender> desert-remaster/palms/troncs.py desertb|deserte|deserth

Lit le niveau d'origine (qa/inv/d<lettre>.json) : meme axe, meme grosseur, meme hauteur. Le tronc est couvert des bases de palmes
coupees, en quinconce, comme un vrai dattier ; le pied s'evase dans un manteau de grosses racines qui plongent dans le sable.
Sorties : <niveau>-troncs-patch.json (nouveau), et <niveau>-palmes-patch.json = l'ancien patch des palmes sans ses troncs.
Matiere : palm_bark.glsl (texture « des-palm-bark-v4 », simple etiquette). uv : tronc u = bases de palme autour (+50 : gros tronc, 24
bases ; sinon 14), v = rangees ; racine u = 200 + tour, v = metres."""
import json, math, sys
from pathlib import Path
from collections import defaultdict
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; LEVEL = sys.argv[1]; BARK = 'des-palm-bark-v4'
faces = json.load(open(ROOT / f'qa/inv/d{LEVEL[-1]}.json'))['faces']; TRUNK, ROOTS, LEAF, TOP = 'des-palmtree-trunk-02', 'des-palm-root', 'des-palm-leaf-01', 'des-palm-top'
inst = defaultdict(list)
for f in faces:
    if f['material'] in (TRUNK, ROOTS, LEAF, TOP): inst[(f['tree'], f['proto'], f['instance'])].append(f)
fronds = {k[:2] for k, fs in inst.items() if any(f['material'] == LEAF for f in fs)}
points = lambda fs: np.array([v['p'] for f in fs for v in f['vertices']])
trunks = {k: fs for k, fs in inst.items() if fs[0]['material'] == TRUNK and k[:2] not in fronds and len(fs) >= 40}
roots = {k: (fs, points(fs)) for k, fs in inst.items() if fs[0]['material'] == ROOTS}
unit = lambda v: v / max(np.linalg.norm(v), 1e-9)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
blocks = defaultdict(list); total_tris = [0]; remove = []
old = json.loads((HERE / f'{LEVEL}-palms-patch.json').read_text()); gone = {(r['tree'], r['draw'], r['stream_index']) for r in old['remove']}


def retire(fs):
    for f in fs:
        if (f['tree'], f['draw'], f['stream_index']) not in gone: remove.append({**{k: f[k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group')}, 'stream_index': f['stream_index'], 'original_positions': [v['p'] for v in f['vertices']]})


def rings_of(P):
    """anneaux d'origine, du pied a la tete : centre et rayon"""
    c = P.mean(0); ax = np.linalg.eigh(np.cov((P - c).T))[1][:, -1]; ax = ax if ax[1] > 0 else -ax
    t = (P - c) @ ax; o = np.argsort(t); span = np.ptp(t); cur = [o[0]]; out = []
    for i in range(1, len(o)):
        if t[o[i]] - t[o[i - 1]] > .02 * span: out.append(cur); cur = []
        cur.append(o[i])
    out.append(cur); res = []
    for r in out:
        q = np.unique(P[r].round(3), axis=0)
        if len(q) >= 4: cc = q.mean(0); d = q - cc; d -= np.outer(d @ ax, ax); res.append((cc, float(np.linalg.norm(d, axis=1).mean())))
    return res


def ghash(x, y):
    h = (int(x) * 1664525 ^ (int(y) * 1013904223 + 0x9e3779b9)) & 0xffffffff
    h ^= h >> 16; h = h * 0x7feb352d & 0xffffffff; h ^= h >> 15; h = h * 0x846ca68b & 0xffffffff; h ^= h >> 16; return (h & 0xffffff) / 16777215


def boot(u, v, n):
    """hauteur 0..1 d'une base de palme : meme dessin que palm_bark.glsl. Rangees en spirale : un tour = deux rangees plus haut."""
    h = 0.
    for k in (0, 1, 2):
        r = math.floor(v) - k; y = v - r; ux = u + .5 * (r % 2); c = math.floor(ux); x = ux - c - .5; t = c // n; c -= t * n; r -= 2 * t
        j, j2, j3 = ghash(c * 3 + 1, r * 5 + 7), ghash(c + 31, r + 3), ghash(c + 71, r + 13); x += (j3 - .5) * .22 * (y - .3); w = .53 - .07 * y + (j2 - .5) * .06; e = 1.18 + .42 * j - 1.1 * x * x
        if y < e and abs(x) < w: h = max(h, (.72 + .40 * j2) * (.55 if j3 < .12 else 1) * smooth(-.1, 1.35, y) * (1 - .42 * (abs(x) / w) ** 2.5))
    return h


class Mesh:
    def __init__(self): self.v = []; self.t = []
    def grid(self, rows):
        base = len(self.v); n = len(rows[0]); self.v += [p for r in rows for p in r]
        for i in range(len(rows) - 1):
            for j in range(n - 1): a, b, c, d = base + i * n + j, base + i * n + j + 1, base + (i + 1) * n + j + 1, base + (i + 1) * n + j; self.t += [(a, c, b), (a, d, c)]
    def emit(self, ref, src):
        src = [f for f in src if f['tree'] == ref['tree']]        # les numeros de couleur ne valent que dans leur arbre
        V = np.array(self.v); X = V[:, :3]; F = np.array(self.t); S = np.array([v['p'] for f in src for v in f['vertices']]); C = [v['color'] for f in src for v in f['vertices']]
        near = np.concatenate([((X[s:s + 3000, None] - S[None]) ** 2).sum(-1).argmin(1) for s in range(0, len(X), 3000)])
        fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]); keys = np.unique(X.round(3), axis=0, return_inverse=True)[1].ravel(); N = np.zeros((keys.max() + 1, 3))
        for c in range(3): np.add.at(N, keys[F[:, c]], fn)
        N = N[keys]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        out = np.empty(len(V), dtype=[('f', '<f4', 8), ('c', '<u4')]); out['f'][:, :3] = X; out['f'][:, 3:5] = V[:, 3:5]; out['f'][:, 5:] = N; out['c'] = np.array(C)[near]
        assert ref['geom'] == 0; blocks[ref['tree']].append(np.array([ref['draw'], ref['group'], 0, len(V), F.size], '<u4').tobytes() + out.tobytes() + F.astype('<u4').tobytes()); total_tris[0] += len(F)


used = 0; heads = []
for key, fs in sorted(trunks.items()):
    rng = np.random.default_rng(key[2] * 13 + key[1] * 7 + 5); R = rings_of(points(fs))
    small = len(R) < 3; bottom = float(points(fs)[:, 1].min())
    if small:                                       # petit tronc : deux anneaux seulement, relus par hauteur
        P = np.unique(points(fs).round(3), axis=0); o = P[:, 1].argsort(); parts = [P[i] for i in np.array_split(o, max(3, len(o) // 6))]; R = [(q.mean(0), float(np.linalg.norm((q - q.mean(0))[:, [0, 2]], axis=1).mean())) for q in parts]; print('petit', key, [round(r, 2) for _, r in R], [c.round(1).tolist() for c, _ in R][::3])
    retire(fs); R = R if small else R[max(range(len(R) // 2 + 1), key=lambda i: R[i][1]):]      # le pied d'origine rentrait en oeuf sous les racines : on part du plus large
    C = np.array([c for c, _ in R]); rad = np.array([r for _, r in R]); acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); L = acc[-1]; Rb = float(rad[0])
    mine = [(k, fr, P) for k, (fr, P) in roots.items() if np.hypot(*(P.mean(0) - C[0])[[0, 2]]) < Rb * 2.2 + 3 and abs(P[:, 1].mean() - C[0][1]) < 9]
    floor = min([P[:, 1].min() for *_, P in mine] + [bottom - .9]); foot_y = C[0][1]; big = Rb > 1.2; n = 32 if big else 14; m = Mesh(); heads.append((C[-1], float(rad[-1])))
    def at(s):                                            # axe et rayon a la distance s du pied (s < 0 : sous le pied d'origine)
        t = unit(C[1] - C[0]) if s <= 0 else None
        if s <= 0: return C[0] + t * s, Rb
        return np.array([np.interp(s, acc, C[:, k]) for k in range(3)]), float(np.interp(s, acc, rad))
    under = -(foot_y - floor + 1.)
    # rangees : la base de palme garde ses proportions, donc rapetisse avec le tronc
    s, v, rows = under, 0., []; path = []
    while s < L + .02: path.append((min(s, L), v)); r = at(s)[1]; s += (2 * math.pi * r / n) * .66 / 2; v += .5
    path[-1] = (L, path[-1][1]); w1, w2 = rng.uniform(0, 6.28, 2)
    for i, (s, v) in enumerate(path):
        c, r = at(s); d = unit(at(min(L, s + .3))[0] - at(max(under, s - .3))[0]); a = unit(np.cross(d, [0, 0, 1])); b = np.cross(d, a); cell = 2 * math.pi * r / n; row = []
        flare = 1 + (.12 if big else .16) * (1 - smooth(0, .16 * L, s))
        for j in range(2 * n + 1):
            th = 2 * math.pi * (j % (2 * n)) / (2 * n); q = r * flare * (.93 + .03 * math.sin(th * 2 + w1 + s * .25) + .02 * math.sin(th * 3 + w2)) + cell * .30 * boot((j % (2 * n)) / 2, v + 8 + (j % (2 * n)) / n, n)
            row.append((*(c + (a * math.cos(th) + b * math.sin(th)) * q), j / 2 + (50 if big else 0), v + 8 + j / n))
        rows.append(row)
    # haut du tronc, jamais vu de pres : une rangee sur deux, une colonne sur deux (la matiere dessine le relief)
    low = next((i for i, (s, _) in enumerate(path) if s > 9), len(path) - 1); m.grid(rows[:low + 2]); high = rows[low::2] + ([rows[-1]] if (len(rows) - 1 - low) % 2 else []); m.grid([r[::2] for r in high])
    # manteau de racines : l'enveloppe suit les racines d'origine, direction par direction
    base = at(0)[0]; reach = []
    for k, fr, P in mine:
        d = P[:, [0, 2]] - base[[0, 2]]; far = np.hypot(*d.T); i = far.argmax(); reach.append((math.atan2(d[i][1], d[i][0]), float(far[i]), float(P[:, 1].max()), float(P[i][1]) + .35))
    count = int((60 if big else 26) * rng.uniform(.9, 1.1)); size = np.clip(Rb * .085, .07, .34)
    for k in range(count):
        th = (k + rng.uniform(-.35, .35)) * 2 * math.pi / count; o = np.array([math.cos(th), 0, math.sin(th)]); near = [(abs((th - t + math.pi) % (2 * math.pi) - math.pi), f, h, y) for t, f, h, y in reach]
        dist = Rb * 1.65 + .5; sol = floor + .35; top = .9 * Rb
        if near:                                          # sol et envergure lus sur les racines d'origine les plus proches
            ws = np.array([math.exp(-(g / .35) ** 2) for g, *_ in near]) + 1e-6; sol = float(ws @ [q[3] for q in near] / ws.sum()); w = float(min(1, ws.max())); g, f, h, _ = min(near); dist = dist * (1 - w) + max(dist, f * 1.12) * w; top = top * (1 - w) + max(top, h - sol) * w
        long = rng.random() < .35; dist *= rng.uniform(.92, 1.05) if long else rng.uniform(.74, .92); top *= rng.uniform(.55, 1.0); rr = size * rng.uniform(.75, 1.45) * (1.25 if long else 1)
        y0 = sol; cs = at(max(0, y0 + top - foot_y)); r0 = cs[1] * 1.0; p0 = np.array([cs[0][0], y0 + top, cs[0][2]]) + o * r0; p3 = np.array([base[0], sol - .8, base[2]]) + o * dist
        sd = np.cross(o, [0, 1, 0]); p1 = p0 + np.array([0, -top * .55, 0]) + o * Rb * .24 + sd * rng.normal(0, .10) * Rb; p2 = p3 + np.array([0, top * .32 + .5, 0]) - o * (dist - r0) * .55 + sd * rng.normal(0, .12) * Rb
        rows = []; steps = 7; sides = 6; ph = rng.uniform(0, 6.28); length = np.linalg.norm(p3 - p0) * 1.1
        for i in range(steps + 1):
            t = i / steps; B = lambda t: (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t * t * (1 - t) * p2 + t ** 3 * p3
            p = B(t); d = unit(B(min(1, t + .02)) - B(max(0, t - .02))); a = unit(np.cross(d, sd * .2 + o)); b = np.cross(d, a); r = rr * (.30 + .70 * smooth(0, .30, t)) * (1.15 - .50 * t) * (1 + .10 * math.sin(t * 17 + ph))
            rows.append([(*(p + (a * math.cos(q) + b * math.sin(q)) * r * (1 + .10 * math.sin(3 * q + ph))), 200 + e / sides, t * length + k * 3.7) for e, q in ((e, 2 * math.pi * (e % sides) / sides) for e in range(sides + 1))])
        m.grid(rows)
    m.emit(fs[0], fs + [f for _, fr, _ in mine for f in fr]); used += len(mine)
retire([f for fs, _ in roots.values() for f in fs]); tops = {k: fs for k, fs in inst.items() if fs[0]['material'] == TOP}
# tetes : le renflement sous les palmes, couvert de bases de palmes recentes et de moignons coupes
for key, fs in sorted(tops.items()):
    rng = np.random.default_rng(key[2] * 17 + 3); P = np.unique(points(fs).round(3), axis=0); y0, y1 = P[:, 1].min(), P[:, 1].max(); H = y1 - y0; retire(fs); n = 18; m = Mesh(); tall = H > 14
    bins = [q for q in (P[(P[:, 1] >= a) & (P[:, 1] <= a + H / (9 if tall else 5) + .01)] for a in np.arange(y0, y1 - .01, H / (9 if tall else 5))) if len(q) >= 6]
    hy = np.array([q[:, 1].mean() for q in bins]); hc = np.array([(q.min(0) + q.max(0))[[0, 2]] / 2 for q in bins]); fit = [np.polyfit(hy - y0, hc[:, k], 1 if tall else 0) for k in (0, 1)]
    mid = lambda y: np.array([np.polyval(fit[0], y - y0), y, np.polyval(fit[1], y - y0)])
    hr = np.array([np.percentile(np.hypot(*(q[:, [0, 2]] - np.array([mid(v)[[0, 2]] for v in q[:, 1]])).T), 70) for q in bins])
    foot = min(heads, key=lambda t: np.linalg.norm(t[0] - mid(y0))); rt = foot[1] if np.linalg.norm(foot[0] - mid(y0)) < 4 else hr[0] * .6; peak = float(np.median(hr)) * (.92 if tall else 1.08)
    def radius(t): return (rt * 1.02 * (1 - smooth(0, .22 if not tall else .10, t)) + peak * smooth(0, .22 if not tall else .10, t) * (1 + (.05 * math.sin(t * 19) if tall else 0))) * (1 - .72 * smooth(.62 if not tall else .80, 1.03, t) ** 1.3)
    def centre(y):
        w = smooth(0, .25 * H, y - y0); q = mid(y); q[[0, 2]] = q[[0, 2]] * w + foot[0][[0, 2]] * (1 - w) if np.linalg.norm(foot[0] - mid(y0)) < 4 else q[[0, 2]]; return q
    y, v, rows = y0 - .35, 0., []; lev = []
    while y < y1: lev.append((y, v)); y += 2 * math.pi * max(radius(max(0, (y - y0) / H)), .5) / n * .72 / 2; v += .5
    lev.append((y1, v))
    for y, v in lev:
        t = min(1, max(0, (y - y0) / H)); r = radius(t); c = centre(y); cell = 2 * math.pi * r / n
        rows.append([(*(c + np.array([math.cos(a), 0, math.sin(a)]) * (r + cell * .42 * boot((j % (2 * n)) / 2, v + 8 + (j % (2 * n)) / n, n))), 100 + j / 2, v + 8 + j / n) for j, a in ((j, 2 * math.pi * (j % (2 * n)) / (2 * n)) for j in range(2 * n + 1))])
    m.grid(rows); top = centre(y1) + [0, .05, 0]; m.grid([rows[-1], [(*top, 100 + j / 2, v + 9 + j / n) for j in range(2 * n + 1)]])
    for r in range(8, int(v) + 9):                        # moignons : prolongent les bases de palme de la spirale
        for c in range(n):
            if rng.random() < .30: continue
            u = c + .5 - .5 * (r % 2); vv = r + .62 - 8 - (u % n) / 9; y = float(np.interp(vv, [q[1] for q in lev], [q[0] for q in lev])); t = (y - y0) / H
            if vv < .8 or t < .10 or t > .97: continue
            rr = radius(t); cell = 2 * math.pi * rr / n; a = 2 * math.pi * (u % n) / n; o = np.array([math.cos(a), 0, math.sin(a)]); sd = np.array([-math.sin(a), 0, math.cos(a)]); up = .75 + .9 * t; d = unit(o * rng.uniform(.75, 1.05) + np.array([0, up, 0]) + sd * rng.normal(0, .10)); nn = unit(np.cross(sd, d)); nn = nn if nn @ o > 0 else -nn
            L = cell * rng.uniform(.55, 1.5); p0 = centre(y) + o * (rr - cell * .05); W, T = cell * rng.uniform(.30, .40), cell * rng.uniform(.13, .18); g = []; seg = 5
            for i, s in enumerate((0, 1)):
                k = 1 - .38 * s; g.append([(*(p0 + d * L * s + sd * math.cos(q) * W * k + nn * (math.sin(q) * T * (1.2 if math.sin(q) < 0 else .8) * k) + nn * L * .10 * s * s), 300 + e / seg, s * .5) for e, q in ((e, 2 * math.pi * (e % seg) / seg) for e in range(seg + 1))])
            m.grid(g); end = p0 + d * L * 1.02 + nn * L * .10; m.grid([[(*q[:3], 400 + .5 * math.cos(2 * math.pi * e / seg), .5 * math.sin(2 * math.pi * e / seg)) for e, q in enumerate(g[-1])], [(*end, 400, 0)] * (seg + 1)])
    m.emit(fs[0], fs)
print(len(remove), 'triangles d\'anciens petits troncs retires'); (HERE / 'ecorce.rgba').write_bytes(bytes([128, 100, 70, 255]) * 64)
bins = []
for tree, parts in blocks.items():                        # format compact de l'outil : sommets partages, bien plus leger que du texte
    file = HERE / f'{LEVEL}-troncs-{tree}.bin'; file.write_bytes(b''.join(parts)); bins.append({'geom': 0, 'tree': tree, 'file': str(file), 'textures': [BARK]})
patch = {'description': f'{LEVEL} : troncs et racines de palmier', 'remove': remove, 'add': [], 'add_bin': bins, 'new_textures': [{'name': BARK, 'page': 'remaster-desert-plants-v3', 'width': 8, 'height': 8, 'rgba_file': str(HERE / 'ecorce.rgba')}]}
(HERE / f'{LEVEL}-troncs-patch.json').write_text(json.dumps(patch, separators=(',', ':')))
# ancien patch des palmes : les troncs sont les derniers triangles ajoutes
rep = json.loads((HERE / f'{LEVEL}-palms-patch.report.json').read_text())
tail = sum(r['instances'] * r['new_triangles_each'] for r in rep if (r['tree'], r['proto']) not in fronds); total = sum(r['instances'] * r['new_triangles_each'] for r in rep)
assert total == len(old['add']), (total, len(old['add'])); old['add'] = old['add'][:len(old['add']) - tail]
for f in old['add']:                                      # tiges des palmes : meme matiere (fibres, brun au pied, vert vers la pointe)
    if 'texture' not in f:
        f['texture'] = BARK
        for v in f['vertices']: v['uv'][0] += 300
(HERE / f'{LEVEL}-palmes-patch.json').write_text(json.dumps(old, separators=(',', ':')))
print(LEVEL, len(trunks), 'troncs,', used, 'racines d\'origine sur', len(roots), '->', total_tris[0], 'triangles ; anciens troncs retires :', tail)
