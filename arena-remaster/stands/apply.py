"""Tribunes de l'arene (wasstada, niveau de detail 0) : memes silhouettes et appuis, vraie construction en acier et bois.

Chaque exemplaire est rhabille dans le monde (metres reels, donc rien d'etire) : panneaux plaques selon leur plan,
cornieres sur les aretes, couvre-joints rivetes tous les 4,5 m, bancs en madriers sur les gradins, poteaux de l'echafaudage.
Les faces dont la matiere n'est pas dans MAT (toile, trone, braseros, lances) restent d'origine.
Sorties : stands.bin, stands-patch.json, uv-rest.json ; puis python remaster-build/build.py wasstada
"""
import json, pickle, struct, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; A = HERE.parent; sys.path.insert(0, str(A / 'scaffolds'))
from kit import Piece, unit
from pieces import p1
UP = np.array([0, 1., 0])
CLAD = {(0, p) for p in (11, 12, 15, 27, 28, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42)} | {(1, 0), (1, 7)}
MAT = {'stands-shell': 'plate', 'stands-shell01': 'plate', 'stands-shell02': 'plate', 'throne-wall01': 'plate', 'floor-panel01': 'rust', 'floor-panel02': 'iron', 'floor-panel03': 'rust',
       'stands-plate01': 'plate', 'stands-plate02': 'rust', 'stands-plate03': 'plate', 'stands-plate04': 'rust', 'stands-plate05': 'plate', 'stands-plateedge': 'iron', 'stands-ceiling': 'plate',
       'stands-ceilingplate': 'iron', 'stands-seats01': 'timber', 'stands-seats02': 'plate', 'stands-stairs01': 'deck', 'stands-stairs02': 'plate', 'tentacle-plate03': 'rust', 'tentacle-plate01': 'iron',
       'stands-lowall01': 'iron', 'stands-rib': 'iron', 'scaffold-plate-01': 'iron', 'scaffold-wall-03': 'rust'}


def regions(P, mats):
    """Faces voisines de meme matiere et presque coplanaires -> panneaux. Renvoie sommets soudes, triangles, normales, panneau."""
    key = np.round(P * 500).astype(np.int64); _, first, w = np.unique(key, axis=0, return_index=True, return_inverse=True); V = P[first]; T = w.reshape(-1, 3)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); area = np.linalg.norm(n, axis=1); n = n / (area[:, None] + 1e-12); par = list(range(len(T)))
    def root(a):
        while par[a] != a: a = par[a]
        return a
    edge = defaultdict(list)
    for i, t in enumerate(T):
        if area[i] > 1e-6:
            for a, b in ((0, 1), (1, 2), (2, 0)): edge[tuple(sorted((t[a], t[b])))].append(i)
    for e, f in edge.items():
        for a, b in zip(f, f[1:]):
            if mats[a] == mats[b] and abs(n[a] @ n[b]) > .97: par[root(a)] = root(b)
    return V, T, n, area, np.array([root(i) for i in range(len(T))]), edge


def frame(n, tri=None):
    """Axes du panneau : u horizontal, v vers le bas (coulures de rouille verticales)."""
    if tri is not None and abs(n[1]) > .7:              # plafonds et sols : plaques alignees sur le plus long bord
        e = np.concatenate([tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 1], tri[:, 0] - tri[:, 2]]); q = np.round(np.degrees(np.arctan2(e[:, 2], e[:, 0])) % 90 / 6).astype(int) % 15
        best = np.bincount(q, np.linalg.norm(e, axis=1), 15).argmax(); w = e[q == best]; d = w[np.linalg.norm(w, axis=1).argmax()]; u = unit(d - n * (d @ n)); return u, -np.cross(n, u)
    u = np.cross(UP, n); u = unit(u) if np.linalg.norm(u) > .25 else unit(np.array([1., 0, 0]) - n * n[0]); return u, -np.cross(n, u)


def clad(s, P, mats, thin):
    V, T, n, area, reg, edge = regions(P, mats)
    for r in np.unique(reg):
        ids = np.where((reg == r) & (area > 1e-6))[0]
        if not len(ids): continue
        m = mats[ids[0]]; ref = n[ids[np.argmax(area[ids])]]; N = unit((n[ids] * np.sign(n[ids] @ ref)[:, None] * area[ids, None]).sum(0)); u, v = frame(N, V[T[ids]]); p = V[T[ids]].reshape(-1, 3); uv = np.stack([p @ u, p @ v], 1)
        if m in ('plate', 'rust') and area[ids].sum() / 2 > 7: m = 'hull'; uv = uv + s.rng.uniform(0, 20, 2)      # grandes surfaces : tolerie de 20 m, pas une tache repetee
        if m == 'iron' and area[ids].sum() / 2 > 3: m = 'girder'; uv = uv + s.rng.uniform(0, 20, 2)               # ossature : plaques rivetees, pas du fer martele etire
        s.add(m, p, uv, np.repeat(n[ids], 3, 0), np.arange(len(p)).reshape(-1, 3))
        if m in ('timber', 'deck') or area[ids].sum() / 2 < 14: continue
        # couvre-joints : bandes de fer verticales dans le plan du panneau, coupees au contour, avec leurs rivets
        lo, hi = uv[:, 0].min(), uv[:, 0].max(); k = int((hi - lo) // 4.5)
        for x in (lo + (hi - lo) * (i + 1) / (k + 1) for i in range(k)):
            q = uv.reshape(-1, 3, 2); w = p.reshape(-1, 3, 3); hit = []
            for t2, t3 in zip(q, w):
                for a in range(3):
                    b = (a + 1) % 3; da, db = t2[a, 0] - x, t2[b, 0] - x
                    if da * db < 0: hit.append((t2[a, 1] + (t2[b, 1] - t2[a, 1]) * da / (da - db), t3[a] + (t3[b] - t3[a]) * da / (da - db)))
            if len(hit) < 2: continue
            hit.sort(key=lambda h: h[0]); a, b = hit[0][1], hit[-1][1]; L = np.linalg.norm(b - a)
            # le contour peut etre creux : on ne garde que la bande qui reste sur le panneau
            if L < .8 or len(hit) == 4 and abs(hit[1][0] - hit[2][0]) > .05: continue
            s.beam(a, b, .22, .09, u, .02, 'iron', caps=False)
            for t in np.arange(.35, L - .2, .95): s.bolt(a + (b - a) * t / L + ref * .045, ref, .045)
    for (a, b), f in edge.items():                     # cornieres sur les aretes vives et les bords libres
        L = np.linalg.norm(V[b] - V[a]); sharp = len(f) == 1 or abs(n[f[0]] @ n[f[1]]) < .85
        if L < .3 or not sharp or mats[f[0]] == 'deck' and len(f) > 1 and mats[f[1]] == 'deck': continue
        w = .10 if thin else .20; s.beam(V[a], V[b], w, w, unit(n[f[0]] + .001), w * .2, 'iron', caps=len(f) == 1)


def benches(s, P, mats, M):
    """Gradins : quatre madriers par marche, poses sur la surface d'origine (relevee par lancer vertical)."""
    R, t = M[:3, :3], M[3, :3]; loc = np.linalg.solve(R.T, (P - t).T).T.reshape(-1, 3, 3)
    def height(x, z):
        best = None
        for a, b, c in loc:
            d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
            if abs(d) < 1e-6: continue
            w1 = ((x - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (z - a[2])) / d; w2 = ((b[0] - a[0]) * (z - a[2]) - (x - a[0]) * (b[2] - a[2])) / d
            if w1 > -1e-4 and w2 > -1e-4 and w1 + w2 < 1.0001: h = a[1] + (b[1] - a[1]) * w1 + (c[1] - a[1]) * w2; best = h if best is None else max(best, h)
        return best
    xs = np.linspace(loc[..., 0].min() + .06, loc[..., 0].max() - .06, 5)
    for z in np.arange(loc[..., 2].min() + .4, loc[..., 2].max() - .3, .74):
        hs = [height(x, z) for x in xs]
        for x0, x1, h0, h1 in zip(xs, xs[1:], hs, hs[1:]):
            if h0 is None or h1 is None: continue
            side = [height((x0 + x1) / 2, z + e) for e in (-.36, .36)]                 # pas de madrier a cheval sur une contremarche
            if None in side or abs(side[0] - side[1]) > .35 or abs(h0 - h1) > .8: continue
            slope = (side[1] - side[0]) / .72; a, b = np.array([x0 + .02, h0 + .05, z]), np.array([x1 - .02, h1 + .05, z])
            s.beam(a @ R + t, b @ R + t, .68, .11, unit(np.array([0, slope, 1.]) @ R), .025, 'timber', 1., 1)


if __name__ == '__main__':
    faces, inv = pickle.load(open(HERE / 'faces.pkl', 'rb')), pickle.load(open(HERE / 'inv.pkl', 'rb')); names, blocks, remove, total = [], defaultdict(lambda: [[], [], 0]), [], 0; post = p1().arrays()
    for (tree, proto), insts in sorted(faces.items()):
        if (tree, proto) not in CLAD and (tree, proto) != (1, 6): continue
        count = 0
        for i, fs in insts.items():
            M = inv[(tree, i)]; R, t = M[:3, :3], M[3, :3]; fs = fs if proto == 6 else [f for f in fs if f['material'][5:] in MAT]
            if not fs: continue
            P = np.array([[v['p'] for v in f['vertices']] for f in fs]); col = np.array([[v['color'] for v in f['vertices']] for f in fs]).ravel(); L = P.reshape(-1, 3)
            if (tree, proto) == (1, 6): NI = np.linalg.inv(R).T; parts = {m: (p @ R + t, u, (n @ NI) / np.linalg.norm(n @ NI, axis=1, keepdims=True), k) for m, (p, u, n, k) in post.items()}
            else:
                s = Piece(int(i) + 97 * proto); mats = [MAT[f['material'][5:]] for f in fs]; clad(s, L, mats, proto in (12, 7))
                if proto == 36: benches(s, L, mats, M)
                parts = s.arrays()
            nf = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nf /= np.linalg.norm(nf, axis=1, keepdims=True) + 1e-12; NF = np.repeat(nf, 3, 0); draw, group = max(((f['draw'], f['group']) for f in fs), key=[(f['draw'], f['group']) for f in fs].count)
            for m, (p, u, n, tri) in parts.items():
                name = 'arn-' + m
                if name not in names: names.append(name)
                near = np.concatenate([(np.linalg.norm(p[a:a + 2000, None] - L[None], axis=2) + .8 * (1 - n[a:a + 2000] @ NF.T)).argmin(1) for a in range(0, len(p), 2000)])
                v = np.empty(len(p), dtype=[('f', '<f4', 8), ('c', '<u4')]); v['f'][:, :3] = p; v['f'][:, 3:5] = u; v['f'][:, 5:] = n; v['c'] = col[near]
                b = blocks[(tree, draw, group, names.index(name))]; b[0].append(v); b[1].append(tri + b[2]); b[2] += len(p); count += len(tri)
            remove += [{**{k: f[k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group', 'stream_index')}, 'original_positions': [v['p'] for v in f['vertices']]} for f in fs]
        total += count; print(tree, proto, len(insts), 'exemplaires', count, 'triangles', flush=True)
    bins = []
    for tree in (0, 1):
        path = HERE / f'stands{tree}.bin'
        with open(path, 'wb') as out:
            for (tr, d, g, x), (vs, ts, nv) in sorted(blocks.items()):
                if tr == tree: v, k = np.concatenate(vs), np.concatenate(ts).astype('<u4'); out.write(struct.pack('<5I', d, g, x, len(v), k.size)); out.write(v.tobytes()); out.write(k.tobytes())
        bins.append({'geom': 0, 'tree': tree, 'file': str(path), 'textures': names})
    tex = json.loads((A.parent / 'materials-v2/arena/new-textures.json').read_text())
    (HERE / 'stands-patch.json').write_text(json.dumps({'description': 'Arene : tribunes', 'remove': remove, 'add': [], 'new_textures': tex, 'add_bin': bins}, separators=(',', ':')))
    uv = json.loads((A / 'uv/uv-patch-wasstada.json').read_text()); gone = {(f['tree'], f['draw'], f['stream_index']) for f in remove}
    same = len(uv['remove']) == len(uv['add']) and all(np.allclose([v['p'] for v in a['vertices']], r['original_positions'], atol=.01) for r, a in list(zip(uv['remove'], uv['add']))[::97])
    print('ancien plaquage', len(uv['remove']), len(uv['add']), 'meme ordre :', same); assert same
    keep = [not (r['tree_type'] == 'tie' and r['geom'] == 0 and (r['tree'], r['draw'], r['stream_index']) in gone) for r in uv['remove']]
    for k in ('remove', 'add'): uv[k] = [f for f, z in zip(uv[k], keep) if z]
    (HERE / 'uv-rest.json').write_text(json.dumps(uv, separators=(',', ':'))); print('retires', len(remove), 'poses', total)
