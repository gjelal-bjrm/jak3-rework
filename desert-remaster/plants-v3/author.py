"""Plantes du desert v3 : palmiers eventail (feuilles plissees, tiges, palmes mortes) et roseaux a massettes.

  <python de Blender> desert-remaster/plants-v3/author.py desertb|deserte|deserth|desertd

Lit les plantes d'origine (qa/inv/d<lettre>.json, export du jeu natif) : memes places, memes tailles, meme inclinaison ;
couleur du jour = palette du sommet d'origine le plus proche. Sortie : <niveau>-plants-patch.json."""
import json, sys, math
from pathlib import Path
from collections import defaultdict
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; LEVEL = sys.argv[1]
LEAF, DEAD, STEM, REED, HEAD = 'des-fan-leaf-v3', 'des-fan-dead-v3', 'des-fan-stem-v3', 'des-reed-leaf-v3', 'des-reed-head-v3'
FILES = {LEAF: ('fan-leaf', 512, 1024), DEAD: ('fan-dead', 512, 512), STEM: ('fan-stem', 128, 512), REED: ('reed', 512, 1024), HEAD: ('cattail', 128, 256)}
faces = json.load(open(ROOT / f'qa/inv/d{LEVEL[-1]}.json'))['faces']; add = []; remove = []; used = set()


def unit(v): return v / max(np.linalg.norm(v), 1e-9)


class Mesh:
    def __init__(self): self.v = []; self.t = []
    def p(self, pos, u, v, shade=1.): self.v.append((*[float(x) for x in pos], float(u), float(v), float(shade))); return len(self.v) - 1
    def tri(self, tex, a, b, c): self.t.append((tex, a, b, c))
    def quad(self, tex, a, b, c, d): self.tri(tex, a, b, c); self.tri(tex, a, c, d)

    def tube(self, tex, path, radii, sides=6, shade=(1., 1.), flat=1.):
        rings = []; n = len(path)
        for i, p in enumerate(path):
            d = unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)]); a = unit(np.cross(d, [0, 1, 0] if abs(d[1]) < .95 else [1, 0, 0])); b = np.cross(d, a); s = shade[0] + (shade[1] - shade[0]) * i / (n - 1)
            rings.append([self.p(p + (a * math.cos(q) + b * math.sin(q) * flat) * radii[i], k / sides, 1 - i / (n - 1), s) for k, q in enumerate(np.linspace(0, 2 * math.pi, sides + 1))])
        for r, q in zip(rings, rings[1:]):
            for k in range(sides): self.quad(tex, r[k], r[k + 1], q[k + 1], q[k])

    def emit(self, src, draw_of, tint=1.):
        """src : sommets d'origine (positions, couleur, rgba) ; TIE : uv de 0 a 1, SHRUB : uv x 4096."""
        P = np.array([v['p'] for v in src]); C = [v['color'] for v in src]; R = np.array([v.get('rgba') or [128] * 3 for v in src], float); V = np.array(self.v); near = np.empty(len(V), int)
        for s in range(0, len(V), 4000): near[s:s + 4000] = ((V[s:s + 4000, None, :3] - P[None]) ** 2).sum(-1).argmin(1)
        shrub = draw_of['tree_type'] == 'shrub'; k = 4096. if shrub else 1.; mid = np.median(R, 0); rec = []
        F = np.array([t[1:] for t in self.t]); X = V[:, :3]; fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]); N = np.zeros_like(X)
        for c in range(3): np.add.at(N, F[:, c], fn)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); N[np.abs(N).sum(1) < .5] = [0, 1, 0]
        for v, i, nn in zip(V.tolist(), near, N.tolist()):
            q = {'p': [round(x, 4) for x in v[:3]], 'uv': [round(v[3] * k, 4), round(v[4] * k, 4)], 'color_indices': [int(C[i])] * 3, 'color_weights': [1, 0, 0]}
            if not shrub: q['normal'] = [round(x, 3) for x in nn]
            q['rgba'] = [int(min(255, max(0, round(x * v[5] * tint)))) for x in (.4 * R[i] + .6 * mid)]
            rec.append(q)
        for tex, a, b, c in self.t:
            if a != b and b != c and a != c: used.add(tex); add.append({**draw_of, 'texture': tex, 'vertices': [rec[a], rec[b], rec[c]]})


def by_instance(mat):
    g = defaultdict(list)
    for f in faces:
        if f['material'] == mat: g[(f['tree'], f['proto'], f['instance'])].append(f)
    return g


def base_of(f): return {k: f[k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group')}
def drop(fs):
    for f in fs: remove.append({**base_of(f), 'stream_index': f['stream_index'], 'original_positions': [v['p'] for v in f['vertices']]})


def segment(m, tex, rng, at, reach, half, n, droop, joined, col, shade, rows=(.03, .30, .55, .80, 1.)):
    """Un segment plisse d'eventail : at(s) = point de l'axe ; bords en crete, axe en creux ; libre et retombant apres « joined »."""
    prev = None; u0 = col / 4
    side = unit(np.cross(n, at(1.) - at(0.))); curl = rng.uniform(-.10, .10)
    for s in rows:
        free = max(0., (s - joined) / (1 - joined)); w = half * reach * s if s <= joined else half * reach * joined * (1 - free) ** .62
        p = at(s) + np.array([0, -droop * free ** 1.8, 0]) + side * curl * reach * .25 * free * free; v = 1 - s
        if s == 1.: ring = [m.p(p, u0 + .125, .004, shade)]
        else:
            up = n * w * .42; ring = [m.p(p - side * w + up, u0 + .012, v, shade), m.p(p - up * .6, u0 + .125, v, shade * .86), m.p(p + side * w + up, u0 + .238, v, shade)]
        if prev:
            if len(ring) == 1: m.tri(tex, prev[0], prev[1], ring[0]); m.tri(tex, prev[1], prev[2], ring[0])
            else: m.quad(tex, prev[0], prev[1], ring[1], ring[0]); m.quad(tex, prev[1], prev[2], ring[2], ring[1])
        prev = ring


def fans():
    leaves = by_instance('des-palmplant-leaf-02'); beards = by_instance('des-palmtree-beard'); branches = by_instance('des-branch-01')
    if not leaves: return
    crowns = {k: np.array([v['p'] for f in fs for v in f['vertices']]) for k, fs in beards.items()}
    top = {k: np.array([P[:, 0].mean(), P[:, 1].max() - .15, P[:, 2].mean()]) for k, P in crowns.items()}
    for inst, fs in sorted(leaves.items()):
        rng = np.random.default_rng(inst[2] * 5 + 3); q = {}
        for f in fs:
            for v in f['vertices']:
                q.setdefault((round(v['uv'][0]), round(v['uv'][1] * 2) / 2), []).append(np.array(v['p']))
        O, M, T = (q[(1, k)][0] for k in (0., .5, 1.)); sides = {}
        for p in q[(0, 0.)]:
            if all(np.linalg.norm(p - x) > .05 for x in sides.values()): sides[len(sides)] = p
        L = np.linalg.norm(T - O); ax = T - O; bend = M - (O + T) / 2
        S = [sides[0] - O, sides[1] - O if len(sides) > 1 else 2 * ((sides[0] - O) @ unit(ax)) * unit(ax) - (sides[0] - O)]
        n = unit(np.cross(S[0], S[1])); n = n if np.linalg.norm(np.cross(S[0], S[1])) > .02 else unit(np.cross(ax, S[0]))
        if n[1] < 0: n = -n
        m = Mesh(); N = 34; span = math.radians(rng.uniform(116, 126)); dth = 2 * span / N; age = rng.random(); shade = rng.uniform(.90, 1.10)
        for k in range(N):
            th = -span + (k + .5) * dth + rng.normal(0, .10) * dth; c, s = math.cos(th), abs(math.sin(th)); sd = S[0] if th < 0 else S[1]
            r = (.97 - .22 * (abs(th) / span) ** 2) * rng.uniform(.93, 1.05); end = ax * c * r + sd * s * r
            def at(t, end=end, c=c): return O + end * t + bend * 4 * t * (1 - t) * max(c, 0) - n * .10 * L * (t * t) * abs(math.sin(th)) * .5
            nn = unit(n - unit(end) * (n @ unit(end)))
            segment(m, LEAF, rng, at, L * r, math.tan(dth / 2) * 1.06, nn, L * rng.uniform(.05, .16) * (1 + age), rng.uniform(.46, .58), rng.integers(4), shade * rng.uniform(.92, 1.08))
        if top:                                                        # tige : du coeur du palmier a l'attache de la feuille
            c = min(top.values(), key=lambda t: np.linalg.norm(t - O))
            if np.linalg.norm(c - O) < 9:
                a = O - c; start = c + unit(a * [1, 0, 1]) * .28 - [0, .25, 0]; mid = (start + O) / 2 + np.array([0, .16 * np.linalg.norm(a), 0]); path = [(1 - t) ** 2 * start + 2 * t * (1 - t) * mid + t * t * (O + unit(ax) * .12) for t in np.linspace(0, 1, 7)]
                m.tube(STEM, path, [.12, .095, .08, .068, .06, .052, .02], 5, (.8, 1.), .6)
                for i in range(1, 6):                                   # epines crochues des deux bords
                    d = unit(path[i + 1] - path[i - 1]); sd = unit(np.cross(d, [0, 1, 0]))
                    for g in (-1, 1):
                        for e in (0., .5):
                            p = path[i] * (1 - e) + path[i + 1] * e if i < 6 else path[i]; b = p + sd * g * .055
                            m.tri(STEM, m.p(b - d * .035, .9, .9), m.p(b + d * .035, .9, .9), m.p(b + sd * g * .085 + d * .05, .95, .99, .8))
        m.emit([v for f in fs for v in f['vertices']], base_of(fs[0])); drop(fs)
    for fs in branches.values(): drop(fs)
    for inst, fs in sorted(beards.items()):                              # palmes mortes, repliees contre le tronc
        rng = np.random.default_rng(inst[2] * 3 + 1); P = crowns[inst]; m = Mesh(); lo, hi = P.min(0), P.max(0); H = hi[1] - lo[1]; ctr = P[:, [0, 2]].mean(0)
        for k in range(30):
            a = k * 2.39996 + rng.uniform(-.2, .2); lvl = (k + .5) / 30; d = np.array([math.cos(a), 0, math.sin(a)]); y0 = hi[1] - H * (.02 + .45 * lvl); near = P[np.abs(P[:, 1] - y0) < H * .2]
            R = np.median(np.hypot(*(near[:, [0, 2]] - ctr).T)) if len(near) else H * .3
            c0 = np.array([ctr[0], y0, ctr[1]]) + d * R * .62; L = H * rng.uniform(.50, .72); tilt = rng.uniform(.18, .42); ax = unit(np.array([0, -1, 0]) + d * tilt); sd = np.cross(ax, d); sd = unit(sd); n = unit(np.cross(sd, ax)); n = n if n @ d > 0 else -n
            seg = 9; shade = rng.uniform(.78, 1.12); hue = rng.integers(4)
            for j in range(seg):
                th = (j - (seg - 1) / 2) * .115 + rng.normal(0, .02); end = (ax * math.cos(th) + sd * math.sin(th) + n * rng.normal(0, .05)) * L * rng.uniform(.80, 1.05)
                def at(t, end=end): return c0 + end * t + d * R * .30 * math.sin(math.pi * min(1, t * 1.2))
                segment(m, DEAD, rng, at, L, .060, n, L * .04, .5, (hue + j) % 4, shade * rng.uniform(.88, 1.1), (.0, .35, .7, 1.))
        m.emit([v for f in fs for v in f['vertices']], base_of(fs[0]))
    print(LEVEL, len(leaves), 'eventails,', len(beards), 'palmiers')


def reeds():
    clumps = by_instance('des-shrub-cattail')
    if not clumps: return
    for inst, fs in sorted(clumps.items()):
        par = list(range(len(fs))); seen = {}
        def find(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for i, f in enumerate(fs):
            for v in f['vertices']:
                k = tuple(round(x, 2) for x in v['p'])
                if k in seen: par[find(i)] = find(seen[k])
                seen[k] = i
        parts = defaultdict(list)
        for i, f in enumerate(fs): parts[find(i)] += f['vertices']
        rng = np.random.default_rng(inst[2] * 11 + 7); m = Mesh(); leaves, stalks, heads = [], [], []
        for vs in parts.values():
            P = np.array([v['p'] for v in vs]); U = np.array([v['uv'] for v in vs])
            if U[:, 1].max() < 700: heads.append(P)
            elif U[:, 0].max() - U[:, 0].min() < 2000: stalks.append(P)
            else: leaves.append(P)
        ground = min(P[:, 1].min() for P in leaves + stalks)
        def arc(P):
            foot = P[P[:, 1] < P[:, 1].min() + .25].mean(0); up = P[P[:, 1].argmax()]; tip = P[np.linalg.norm(P - foot, axis=1).argmax()]; return foot, up, tip
        def blade(r, up, tip, w, col, shade, seg=6):
            c = 2 * (r * .15 + up * .85) - .5 * (r + tip); side = unit(np.cross(tip - r, [tip[0] - r[0] + 1e-3, 0, tip[2] - r[2] + 1e-3]) + [1e-4, 0, 0]); tw = rng.uniform(-1.1, 1.1); prev = None
            for j in range(seg + 1):
                s = j / seg; p = (1 - s) ** 2 * r + 2 * s * (1 - s) * c + s * s * tip; k = w * min(1, .55 + 1.4 * s) * (1 - s) ** .55; d = side * math.cos(tw * s) + np.array([0, math.sin(tw * s) * .5, 0]); sh = shade * (.58 + .42 * min(1, s * 2.6)); u0 = col / 4
                ring = [m.p(p, u0 + .125, .004, shade)] if j == seg else [m.p(p - d * k, u0 + .015, 1 - s, sh), m.p(p - [0, k * .5, 0], u0 + .125, 1 - s, sh * .88), m.p(p + d * k, u0 + .235, 1 - s, sh)]
                if prev:
                    if len(ring) == 1: m.tri(REED, prev[0], prev[1], ring[0]); m.tri(REED, prev[1], prev[2], ring[0])
                    else: m.quad(REED, prev[0], prev[1], ring[1], ring[0]); m.quad(REED, prev[1], prev[2], ring[2], ring[1])
                prev = ring
        for P in leaves:
            foot, up, tip = arc(P)
            for k in range(4):                                           # une large feuille d'origine -> quatre feuilles etroites
                j = rng.normal(0, .16, 3) * [1, 0, 1]; sc = rng.uniform(.72, 1.12) if k else 1.05; out = rng.normal(0, .22, 3) * [1, .2, 1]
                r = foot + j * 1.2; r[1] = foot[1] - .08
                blade(r, r + (up - foot) * sc + out * .5, r + (tip - foot) * sc + out + [0, .10 * (k > 1), 0], rng.uniform(.030, .052), rng.choice(4, p=(.36, .34, .2, .1)), rng.uniform(.86, 1.12))
        for P in stalks:
            foot, up, _ = arc(P); foot = foot - [0, .08, 0]; h = min(heads, key=lambda q: np.linalg.norm(q.mean(0) - up), default=None)
            c = h.mean(0) if h is not None and np.linalg.norm(h.mean(0) - up) < 1.2 else up; mid = np.array([(foot[0] * .7 + c[0] * .3), (foot[1] + c[1]) / 2, (foot[2] * .7 + c[2] * .3)])
            path = [(1 - t) ** 2 * foot + 2 * t * (1 - t) * mid + t * t * c for t in np.linspace(0, 1, 7)]; d = unit(path[-1] - path[-2]); m.tube(REED, path, [.020, .019, .018, .017, .016, .015, .014], 4, (.65, 1.))
            L = rng.uniform(.42, .56); R = rng.uniform(.048, .060)
            m.tube(HEAD, [c - d * L * .5, c - d * L * .47, c - d * L * .3, c + d * L * .3, c + d * L * .46, c + d * L * .5], [.016, R * .8, R, R, R * .78, .012], 7, (.95, 1.05))
            m.tube(REED, [c + d * L * .5, c + d * (L * .5 + .16), c + d * (L * .5 + .30)], [.011, .008, .001], 3, (1.1, 1.2))
        m.emit([v for f in fs for v in f['vertices']], base_of(fs[0]))
    print(LEVEL, len(clumps), 'touffes de roseaux')


def roots():
    """Pieds de troncs prolonges dans le sol : certains palmiers d'origine flottent jusqu'a 1 m au-dessus du sable."""
    n = 0; crowns = [np.array([v['p'] for f in fs for v in f['vertices']]).mean(0) for fs in by_instance('des-palmtree-beard').values()]
    for key, fs in by_instance('des-palmtree-trunk-02').items():
        P = np.array([v['p'] for f in fs for v in f['vertices']])
        if len(fs) < 40 or key[1] in frond_protos: continue
        if not any(np.linalg.norm(b - P[P[:, 1].argmax()]) < 5 for b in crowns): continue            # les grands palmiers ont deja leurs racines
        edges = defaultdict(list)
        for f in fs:
            v = f['vertices']
            for a, b in ((v[0], v[1]), (v[1], v[2]), (v[2], v[0])): edges[tuple(sorted((tuple(np.round(a['p'], 2)), tuple(np.round(b['p'], 2)))))].append((a, b, f))
        rim = [e[0] for e in edges.values() if len(e) == 1]; low = P[:, 1].min() + .30 * np.ptp(P[:, 1])
        rim = [e for e in rim if e[0]['p'][1] < low and e[1]['p'][1] < low]
        if len(rim) < 4: continue
        c = np.mean([np.array(a['p']) for a, _, _ in rim], 0); n += 1
        for a, b, f in rim:
            def ring(v, k):
                q = np.array(v['p']); d = (q - c) * [1, 0, 1]; o = unit(d)
                return {'p': [round(float(x), 4) for x in q - [0, 1.1 * k, 0] - d * .10 * k], 'uv': [float(v['uv'][0]), float(v['uv'][1]) + .30 * k], 'normal': [round(float(x), 3) for x in o], 'color_indices': [int(v['color'])] * 3, 'color_weights': [1, 0, 0]}
            for k in (0, 1):
                A, B, C, D = ring(a, k), ring(b, k), ring(b, k + 1), ring(a, k + 1)
                add.append({**base_of(f), 'vertices': [B, A, D]}); add.append({**base_of(f), 'vertices': [B, D, C]})
    if n: print(LEVEL, n, 'pieds de palmier prolonges')


frond_protos = {f['proto'] for f in faces if f['material'] == 'des-palm-leaf-01'}
fans(); reeds()      # roots() : remplace par palms/troncs.py (troncs entiers)
patch = {'description': f'{LEVEL} : palmiers eventail et roseaux refaits', 'remove': remove, 'add': add,
         'new_textures': [{'name': n, 'page': 'remaster-desert-plants-v3', 'width': w, 'height': h, 'rgba_file': str(HERE / f'{f}.rgba')} for n, (f, w, h) in FILES.items() if n in used]}
if any(f['material'] == 'des-shrub-cattail' for f in faces): patch['drop'] = [{'tree_type': 'shrub', 'materials': ['des-shrub-cattail']}]
(HERE / f'{LEVEL}-plants-patch.json').write_text(json.dumps(patch, separators=(',', ':'))); print(LEVEL, len(remove), '->', len(add), 'triangles')
