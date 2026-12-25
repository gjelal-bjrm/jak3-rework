"""Plantes de Spargus refaites : cactus (cotes, areoles, aiguilles, fleurs) et touffes d'herbe (vrais brins plies, epis).

  <python de Blender> city-remaster/environment/plants-v3/author.py wascitya|wascityb

Lit les plantes D'ORIGINE (qa/inv/orig-*.json, origg-*.json, exportees du jeu natif) : meme emplacement, meme taille, meme
couleur du jour (index de palette du sommet d'origine le plus proche). Le patch retire d'un coup (« drop ») les plantes
precedentes de la base et ajoute les nouvelles. Chaque cactus est unique."""
import json, sys, math
from pathlib import Path
from collections import defaultdict
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
LEVEL = sys.argv[1]
DRAWS = {'wascitya': {'grass': 17, 'cactus': 18}, 'wascityb': {'grass': 19, 'cactus': 20}}[LEVEL]
SKIN, SPINE, BLOOM, BLADE = 'city-cactus-skin-v3', 'city-cactus-spine-v3', 'city-cactus-bloom-v3', 'city-grass-blade-v3'
add = []


class Mesh:
    def __init__(self): self.v = []; self.t = []                    # v : (position, u, v, ton) ; t : (texture, a, b, c)
    def p(self, pos, u, v, shade=1.): self.v.append((*[float(x) for x in pos], float(u), float(v), float(shade))); return len(self.v) - 1
    def tri(self, tex, a, b, c): self.t.append((tex, a, b, c))
    def quad(self, tex, a, b, c, d): self.tri(tex, a, b, c); self.tri(tex, a, c, d)

    def emit(self, source, draw, tint=1.):
        """source : sommets d'origine de l'exemplaire (positions, couleur, rgba)."""
        P, C, R = source; V = np.array(self.v); near = np.empty(len(V), int)
        for s in range(0, len(V), 4000): near[s:s + 4000] = ((V[s:s + 4000, None, :3] - P[None]) ** 2).sum(-1).argmin(1)
        level = np.median(R, 0)
        rec = [{'p': [round(x, 4) for x in v[:3]], 'uv': [round(v[3] * 4096, 1), round(v[4] * 4096, 1)], 'color_indices': [int(C[k])] * 3, 'color_weights': [1, 0, 0],
                'rgba': [int(min(255, max(0, round(x * v[5] * tint)))) for x in (.45 * R[k] + .55 * level)]} for v, k in zip(V.tolist(), near)]
        for tex, a, b, c in self.t:
            if a != b and b != c and a != c: add.append({'tree_type': 'shrub', 'geom': 0, 'tree': 0, 'draw': draw, 'group': 0, 'texture': tex, 'vertices': [rec[a], rec[b], rec[c]]})


def unit(v): return v / max(np.linalg.norm(v), 1e-9)
def frame(n):
    a = unit(np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0])); return a, np.cross(n, a)


def groups(fs):
    """Morceaux d'origine (coussins, fleurs) : triangles relies par leurs sommets."""
    par = list(range(len(fs))); seen = {}
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for i, f in enumerate(fs):
        for v in f['vertices']:
            k = tuple(round(x, 2) for x in v['p'])
            if k in seen: par[find(i)] = find(seen[k])
            seen[k] = i
    out = defaultdict(list)
    for i, f in enumerate(fs): out[find(i)] += [v['p'] for v in f['vertices']]
    return [np.array(p) for p in out.values()]


def cushion(m, rng, foot, R, H, detail=1., lean=(0, 0)):
    """Un cactus boule : cotes saillantes, creux profonds, sommet legerement enfonce et laineux. Rend (sommet, fonction de surface)."""
    ribs = int(np.clip(round(11 + R * 9), 10, 17)); per = 4; rows = 13 if detail > .6 else 9
    phase = rng.uniform(0, 6.28); twist = rng.uniform(-.25, .25); wob = rng.uniform(-1, 1, 6)
    depth = rng.uniform(.13, .17)
    def body(a, t):                                                # a : angle, t : 0 pied, 1 sommet
        s = min(1., (t * 1.02) ** 1.); ang = -.62 + s * (math.pi / 2 + .62)
        r = max(0., math.cos(ang)) ** .82; y = (math.sin(ang) - math.sin(-.62)) / (1 + math.sin(.62))
        y -= .055 * math.exp(-((1 - s) / .10) ** 2)                 # sommet enfonce
        rib = 1 - abs(((a * ribs / (2 * math.pi)) % 1) - .5) * 2     # 0 creux, 1 crete
        r *= 1 - depth * (1 - rib) ** 1.35 * min(1, s * 5) - .02
        r *= 1 + .035 * math.sin(a + wob[0] * 3) + .025 * math.sin(2 * a + wob[1] * 3 + 3 * s)
        b = a + phase + twist * s
        return foot + np.array([R * r * math.cos(b) + lean[0] * H * s * s, H * y, R * r * math.sin(b) + lean[1] * H * s * s])
    grid = []
    tone = rng.uniform(.93, 1.07)
    for j in range(rows + 1):
        t = (j / rows) ** .92; line = []
        for k in range(ribs):
            for q in range(per + 1):                                # couture au creux de chaque cote : quatre cotes differentes dans l'image
                a = (k + q / per) * 2 * math.pi / ribs; rib = 1 - abs(q / per - .5) * 2
                shade = (.60 + .40 * min(1, t * 3.2)) * (.66 + .34 * rib) * tone
                line.append(m.p(body(a, t), ((k * 3 + (k // 4)) % 4 + q / per) / 4, 1 - t * .985, shade))
        grid.append(line)
    for j in range(rows):
        for k in range(ribs):
            for q in range(per):
                i = k * (per + 1) + q; m.quad(SKIN, grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
    # aiguilles : un bouquet par areole, a l'endroit des coussinets de l'image (tous les dixiemes)
    for k in range(ribs):
        for j in range(1, 10):
            t = 1 - (1 - (j + .5) / 10) / .985
            if t > .97 or t < .1 or (detail < .6 and j % 2): continue
            a = (k + .5) * 2 * math.pi / ribs; p = body(a, t); n = unit(np.cross(body(a, min(1, t + .03)) - p, body(a + .02, t) - body(a - .02, t)))
            if n @ (p - (foot + np.array([0, H * .4, 0]))) < 0: n = -n
            s1, s2 = frame(n); L = (.050 + .11 * R) * rng.uniform(.8, 1.2) * (1.25 if t > .8 else 1)
            for q in range(7 if detail > .6 else 4):
                if q == 0: d = unit(n + s1 * rng.uniform(-.25, .25) + s2 * rng.uniform(-.25, .25)); l = L * 1.35
                else: b = q * 1.047 + rng.uniform(-.3, .3); d = unit(n * rng.uniform(.35, .7) + s1 * math.cos(b) + s2 * math.sin(b)); l = L * rng.uniform(.7, 1.05)
                w = unit(np.cross(d, n) + s1 * 1e-3) * (.0034 + .004 * R); o = p + n * .002
                m.tri(SPINE, m.p(o - w, 0, 1, 1.25), m.p(o + w, 1, 1, 1.25), m.p(o + d * l, .5, 0, 1.35))
    return body


def petal(m, c, up, a, length, width, open_, curl, shade):
    s1, s2 = frame(up); d = s1 * math.cos(a) + s2 * math.sin(a); side = np.cross(up, d); rows = []
    for j in range(5):
        t = j / 4; out = length * (math.sin(open_) * t + .10 * t * t); h = length * (math.cos(open_) * (t - .5 * curl * t * t))
        p = c + d * out + up * h; w = width * (.30 + .70 * math.sin(min(1, t * 1.35) * math.pi / 2)) * (1 - t ** 3.2) ** .75
        cup = up * w * .28 - d * w * .12
        if j == 4: rows.append([m.p(p, .25, .01, shade)]); continue
        rows.append([m.p(p - side * w + cup, .02, 1 - t, shade), m.p(p, .25, 1 - t, shade * .93), m.p(p + side * w + cup, .48, 1 - t, shade)])
    for r, s in zip(rows, rows[1:]):
        if len(s) == 1: m.tri(BLOOM, r[0], r[1], s[0]); m.tri(BLOOM, r[1], r[2], s[0])
        else: m.quad(BLOOM, r[0], r[1], s[1], s[0]); m.quad(BLOOM, r[1], r[2], s[2], s[1])


def flower(m, rng, c, up, size):
    a0 = rng.uniform(0, 6.28); s1, s2 = frame(up); c = c - up * .01
    ring = [[m.p(c + up * h * size + (s1 * math.cos(q) + s2 * math.sin(q)) * r * size, .95, v, 1.) for q in np.linspace(0, 6.2832, 8)] for h, r, v in ((-.05, .16, .95), (.32, .20, .5))]
    for k in range(7): m.quad(BLOOM, ring[0][k], ring[0][k + 1], ring[1][k + 1], ring[1][k])
    c = c + up * .24 * size
    for n, l, w, o, cu, sh in ((11, 1.0, .23, 1.13, .35, 1.12), (10, .90, .21, .82, .15, 1.2), (8, .70, .16, .48, .0, 1.28)):
        for k in range(n): petal(m, c, up, a0 + (k + .5 * (n % 2)) * 6.2832 / n + rng.uniform(-.09, .09), size * l * rng.uniform(.9, 1.08), size * w, o + rng.uniform(-.1, .1), cu, sh)
        a0 += .3
    for k in range(18):                                              # etamines
        b = k * 2.4; r = .20 * math.sqrt((k + .5) / 18); d = unit(up + (s1 * math.cos(b) + s2 * math.sin(b)) * r * 2.6); w = unit(np.cross(d, up) + s1 * .01) * size * .022
        top = c + d * size * (.50 + .08 * math.sin(k * 5.1)); m.quad(BLOOM, m.p(c - w * .5, .53, .9, 1.1), m.p(c + w * .5, .60, .9, 1.1), m.p(top + w, .60, .1, 1.35), m.p(top - w, .53, .1, 1.35))


def bud(m, rng, c, up, size):
    s1, s2 = frame(up); rows = []
    for h, r, v in ((-.1, .10, .98), (.25, .30, .75), (.62, .27, .45), (.95, .10, .15), (1.08, 0, .02)):
        rows.append([m.p(c + up * h * size + (s1 * math.cos(q) + s2 * math.sin(q)) * r * size, .78 + .2 * k / 7, v, 1.1) for k, q in enumerate(np.linspace(0, 6.2832, 8))])
    for a, b in zip(rows, rows[1:]):
        for k in range(7): m.quad(BLOOM, a[k], a[k + 1], b[k + 1], b[k])


def source(fs):
    V = [v for f in fs for v in f['vertices']]
    return np.array([v['p'] for v in V]), np.array([v['color'] for v in V]), np.array([v['rgba'] for v in V], float)


def cacti():
    fs = json.load(open(ROOT / f'qa/inv/orig-{LEVEL}.json'))['faces']; by = defaultdict(list)
    for f in fs: by[f['instance']].append(f)
    for n, (inst, g) in enumerate(sorted(by.items())):
        rng = np.random.default_rng(inst * 7 + 1); m = Mesh()
        pads = groups([f for f in g if f['material'] == 'wascity-cactus-green']); blooms = [p.mean(0) for p in groups([f for f in g if f['material'] == 'wascity-cactus-flower'])]
        bodies = []
        for p in pads:
            lo, hi = p.min(0), p.max(0); R = (hi[0] - lo[0] + hi[2] - lo[2]) / 4; H = (hi[1] - lo[1])
            foot = np.array([(lo[0] + hi[0]) / 2, lo[1] - .10, (lo[2] + hi[2]) / 2]); R = min(R, .52) * rng.uniform(.92, 1.04); H = (H + .10) * rng.uniform(.96, 1.1); H = min(max(H, R * 1.25), R * 2.3)
            bodies.append((foot, R, H, cushion(m, rng, foot, R, H, 1. if R > .24 else .55, rng.uniform(-.10, .10, 2))))
        for foot, R, H, _ in list(bodies):                            # jeunes pousses au pied
            for _k in range(rng.integers(0, 3)):
                a = rng.uniform(0, 6.28); r = rng.uniform(.10, .17); q = foot + np.array([math.cos(a), 0, math.sin(a)]) * (R * 1.02 + r * .5)
                if all(np.hypot(*(q - b[0])[[0, 2]]) > b[1] * .8 for b in bodies): cushion(m, rng, q, r, r * rng.uniform(1.5, 1.9) + .06, .5)
        for c in blooms:                                              # une fleur par fleur d'origine, posee sur la couronne du cactus voisin
            foot, R, H, body = min(bodies, key=lambda b: np.linalg.norm(c - b[0] - [0, b[2], 0]))
            a = rng.uniform(0, 6.28); t = rng.uniform(.86, .94); p = body(a, t); up = unit(unit(p - foot - [0, H * .55, 0]) + [0, .7, 0]); flower(m, rng, p, up, .115 + .16 * R)
        for foot, R, H, body in bodies:
            for _k in range(rng.integers(1, 5)): a = rng.uniform(0, 6.28); p = body(a, rng.uniform(.84, .93)); bud(m, rng, p, unit(unit(p - foot - [0, H * .5, 0]) + [0, .5, 0]), rng.uniform(.05, .095))
        m.emit(source(g), DRAWS['cactus'], 1.)
        if n == 0: print('cactus : triangles du premier', len(m.t), 'coussins', len(pads), 'fleurs', len(blooms))
    print('cactus', len(by))


def grass():
    fs = json.load(open(ROOT / f'qa/inv/origg-{LEVEL}.json'))['faces']; by = defaultdict(list)
    for f in fs: by[f['instance']].append(f)
    def blade(m, rng, r, q, t, w, col, fold, seg, shade):
        """brin : courbe r (pied) -> q (milieu) -> t (pointe), largeur w au plus large, plie en gouttiere si fold."""
        c = 2 * q - .5 * (r + t); side = unit(np.cross(t - r, [t[0] - r[0] + 1e-3, 0, t[2] - r[2] + 1e-3]) + [1e-4, 0, 0]); ang = rng.uniform(-.7, .7); rows = []
        for j in range(seg + 1):
            s = j / seg; p = (1 - s) ** 2 * r + 2 * s * (1 - s) * c + s * s * t; k = w * (.55 + 1.1 * s) * (1 - s) ** .7 / .86 if s < 1 else 0
            tw = ang * s; d = side * math.cos(tw) + np.array([0, 1, 0]) * math.sin(tw) * .4; u0 = col / 4; v = 1 - s
            if j == seg: rows.append([m.p(p, u0 + .125, 0, shade)]); continue
            sh = shade * (.62 + .38 * min(1, s * 2.4))
            rows.append([m.p(p - d * k, u0 + .02, v, sh), m.p(p - np.array([0, k * .55, 0]), u0 + .125, v, sh * .9), m.p(p + d * k, u0 + .23, v, sh)] if fold else [m.p(p - d * k, u0 + .03, v, sh), m.p(p + d * k, u0 + .22, v, sh)])
        for a, b in zip(rows, rows[1:]):
            for i in range(len(a) - 1):
                if len(b) == 1: m.tri(BLADE, a[i], a[i + 1], b[0])
                else: m.quad(BLADE, a[i], a[i + 1], b[i + 1], b[i])
        return rows
    total = 0
    for inst, g in sorted(by.items()):
        rng = np.random.default_rng(inst * 13 + 5); m = Mesh(); arcs = []
        dry = rng.random(); prob = np.array([.38, .30, .20, .12]) if dry < .7 else np.array([.25, .15, .48, .12]); prob = prob / prob.sum()
        for a, b in zip(g[::2], g[1::2]):
            A = {tuple(np.round(v['p'], 3)): v for v in a['vertices']}; B = {tuple(np.round(v['p'], 3)): v for v in b['vertices']}
            shared = [np.array(k) for k in A if k in B]; ends = [(v['uv'][1], np.array(k)) for D, E in ((A, B), (B, A)) for k, v in D.items() if k not in E]
            if len(shared) != 2 or len(ends) != 2: continue
            ends.sort(key=lambda e: -e[0]); arcs.append((ends[0][1], (shared[0] + shared[1]) / 2, ends[1][1], np.linalg.norm(shared[0] - shared[1])))
        if not arcs: continue
        ground = min(r[1] for r, *_ in arcs)
        for r, q, t, w in arcs:
            col = rng.choice(4, p=prob); j = rng.normal(0, .035, 3) * [1, 0, 1]; shade = rng.uniform(.90, 1.12)
            blade(m, rng, r + j - [0, .05, 0], q, t, min(w * .17, .034), col, True, 4 + (np.linalg.norm(t - r) > 1.1) + (np.linalg.norm(t - r) > 1.9), shade)
            for _k in range(3):                                       # brins fins qui accompagnent la feuille
                sc = rng.uniform(.5, 1.02); o = rng.normal(0, .10, 3) * [1, .3, 1]; rr = r + rng.normal(0, .06, 3) * [1, 0, 1] - [0, .05, 0]
                blade(m, rng, rr, r + (q - r) * sc + o, r + (t - r) * sc + o * 2.2, rng.uniform(.008, .015), rng.choice(4, p=prob), False, 3 + (np.linalg.norm(t - r) > 1.3), rng.uniform(.88, 1.1))
        if rng.random() < .38:                                        # epis : tiges fines dressees, grains accroches a la tige
            tall = max(t[1] for _, _, t, _ in arcs) - ground
            for _k in range(rng.integers(2, 6)):
                r = arcs[rng.integers(len(arcs))][0]; a = rng.uniform(0, 6.28); d = np.array([math.cos(a), 0, math.sin(a)]); h = tall * rng.uniform(1.0, 1.3)
                rows = blade(m, rng, r - [0, .05, 0], r + d * .06 + [0, h * .55, 0], r + d * h * .30 + [0, h * .93, 0], .0065, 0, False, 18, 1.05)
                for z in range(18):                                    # deux grains par noeud, sur le tiers haut
                    j = 9 + z // 2; base = rows[j][z % len(rows[j])]; p = np.array(m.v[base][:3]); v = 1 - j / 18; b = z * 2.4
                    out = np.array([math.cos(b), .9, math.sin(b)]) * .042; m.tri(BLADE, base, m.p(p + out * .55 + [0, .012, 0], .05, max(.02, v), .95), m.p(p + out + [0, .02, 0], .2, max(.01, v - .03), 1.0))
        m.emit(source(g), DRAWS['grass'], 1.); total += len(m.t)
    print('herbe', len(by), 'touffes,', total, 'triangles')


cacti(); grass()
tex = [{'name': n, 'page': 'remaster-city-plants', 'width': w, 'height': h, 'rgba_file': str(HERE / f'{f}.rgba')} for n, f, w, h in
       ((SKIN, 'cactus-skin', 1024, 1024), (SPINE, 'cactus-spine', 32, 128), (BLOOM, 'cactus-bloom', 512, 256), (BLADE, 'grass-blade', 256, 512))]
patch = {'description': 'Spargus : cactus et herbe refaits', 'remove': [], 'add': add, 'new_textures': tex,
         'drop': [{'tree_type': 'shrub', 'materials': ['market-shrub-orange-v1', 'city-cactus-green-v2', 'wascity-cactus-flower']}]}
(HERE / f'{LEVEL}-plants-patch.json').write_text(json.dumps(patch, separators=(',', ':'))); print(LEVEL, len(add), 'triangles')
