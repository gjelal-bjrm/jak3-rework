"""Nappes de sable posees sur les ponts et les dalles (« des-beach-01 ») : bords coupes net -> bords minces et irreguliers.

  <python de Blender> desert-remaster/sand/bords.py desertf

Memes nappes, redecoupees ; chaque sommet recoit sa distance au bord libre (uv v = 100 + metres). La matiere (tfrag3.frag, codes 4)
mange le bord avec un bruit et l'amincit. Un bord colle contre un mur n'est pas « libre » : le sable y reste."""
import json, sys, math
from pathlib import Path
from collections import defaultdict
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; LEVEL = sys.argv[1]; NAME = 'des-sable-bord-v4'
faces = json.load(open(ROOT / f'qa/inv/all-{LEVEL}.json'))['faces']; tri = lambda f: np.array([v['p'] for v in f['vertices']])
sand = [f for f in faces if f['material'] == 'des-beach-01' and f['tree_type'] == 'tie']; groups = defaultdict(list); key = lambda p: tuple(round(float(x), 2) for x in p)
for f in sand: groups[f['tree'], f['proto'], f['instance']].append(f)
walls = []                                                 # faces raides des autres objets
for f in faces:
    if f['material'] == 'des-beach-01' or f['tree_type'] == 'shrub': continue
    P = tri(f); n = np.cross(P[1] - P[0], P[2] - P[0]); l = np.linalg.norm(n)
    if l > 1e-6 and abs(n[1] / l) < .55: walls.append(P)
walls = np.array(walls); wlo, whi = walls.min(1), walls.max(1)


def near_wall(p, reach=.7):
    ok = np.nonzero(((wlo - reach < p) & (whi + reach > p)).all(1))[0]
    for i in ok:                                            # distance a plat, du point au triangle echantillonne
        A = walls[i]; g = np.array([(a, b) for a in np.linspace(0, 1, 9) for b in np.linspace(0, 1, 9) if a + b <= 1]); Q = A[0] + g[:, :1] * (A[1] - A[0]) + g[:, 1:] * (A[2] - A[0])
        if (np.hypot(Q[:, 0] - p[0], Q[:, 2] - p[2]) < reach).any(): return True
    return False


remove, blocks, count = [], defaultdict(list), 0
for (tree, *_), fs in groups.items():
    ref = fs[0]; ids = {}; P = []; T = []; col = []
    for f in fs:
        remove.append({**{k: f[k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group')}, 'stream_index': f['stream_index'], 'original_positions': [v['p'] for v in f['vertices']]}); t = []
        for v in f['vertices']:
            k = key(v['p'])
            if k not in ids: ids[k] = len(P); P.append(np.array(v['p'])); col.append(v['color'])
            t.append(ids[k])
        if len(set(t)) == 3: T.append(t)
    edges = defaultdict(int)
    for t in T:
        for k in range(3): edges[tuple(sorted((t[k], t[(k + 1) % 3])))] += 1
    free = []
    for (a, b), n in edges.items():
        if n == 1:
            for s in np.linspace(0, 1, max(2, int(np.linalg.norm(P[a] - P[b]) / 1.) + 1))[:-1]:
                q0, q1 = P[a] + (P[b] - P[a]) * s, P[a] + (P[b] - P[a]) * min(1, s + 1 / max(1, int(np.linalg.norm(P[a] - P[b]) / 1.)))
                if not near_wall((q0 + q1) / 2): free.append((q0, q1))
    size = np.array([[np.linalg.norm(P[t[k]] - P[t[(k + 1) % 3]]) for k in range(3)] for t in T]).max()
    for _ in range(min(3, max(0, math.ceil(math.log2(size / 1.6))))):       # mailles d'environ 1,5 m
        mid = {}; N = []
        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid: mid[k] = len(P); P.append((P[a] + P[b]) / 2); col.append(col[a])
            return mid[k]
        for a, b, c in T: x, y, z = m(a, b), m(b, c), m(c, a); N += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
        T = N
    X = np.array(P); d = np.full(len(X), 50.)
    if free:
        A = np.array([a for a, _ in free])[:, [0, 2]]; B = np.array([b for _, b in free])[:, [0, 2]] - A; L = np.maximum((B * B).sum(1), 1e-9)
        for i, p in enumerate(X[:, [0, 2]]): t = np.clip(((p - A) * B).sum(1) / L, 0, 1); d[i] = np.linalg.norm(p - A - B * t[:, None], axis=1).min()
    F = np.array(T); n = np.zeros_like(X); fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]); fn *= np.where(fn[:, 1:2] < 0, -1, 1)
    for k in range(3): np.add.at(n, F[:, k], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    out = np.empty(len(X), dtype=[('f', '<f4', 8), ('c', '<u4')]); out['f'][:, :3] = X; out['f'][:, 3] = 0; out['f'][:, 4] = 100 + np.minimum(d, 50); out['f'][:, 5:] = n; out['c'] = col
    assert ref['geom'] == 0; blocks[tree].append(np.array([ref['draw'], ref['group'], 0, len(X), F.size], '<u4').tobytes() + out.tobytes() + F.astype('<u4').tobytes()); count += len(F)
bins = []
for tree, parts in blocks.items(): p = HERE / f'{LEVEL}-bords-{tree}.bin'; p.write_bytes(b''.join(parts)); bins.append({'geom': 0, 'tree': tree, 'file': str(p), 'textures': [NAME]})
(HERE / 'sable.rgba').write_bytes(bytes([200, 165, 115, 255]) * 64)
(HERE / f'{LEVEL}-bords-patch.json').write_text(json.dumps({'description': f'{LEVEL} : bords des nappes de sable', 'remove': remove, 'add': [], 'add_bin': bins, 'new_textures': [{'name': NAME, 'page': 'remaster-desert-sand', 'width': 8, 'height': 8, 'rgba_file': str(HERE / 'sable.rgba')}]}, separators=(',', ':')))
print(LEVEL, len(groups), 'nappes', len(remove), '->', count, 'triangles')
