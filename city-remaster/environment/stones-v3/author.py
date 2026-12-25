"""Cailloux de Spargus (« wascity-rock-small ») : blocs pointus d'origine -> pierres de gres erodees, memes places et tailles.
  <python de Blender> city-remaster/environment/stones-v3/author.py <export.json> <sortie-patch.json> [matiere]
Chaque pierre (morceau de triangles relies) est soudee, redecoupee deux fois (aretes adoucies, regle de Loop), usee en
strates et bosselee. Couleur du jour : palette du sommet d'origine le plus proche."""
import json, sys, collections
import numpy as np
src, out = sys.argv[1:3]
data = json.load(open(src)); faces = data['faces']
G = collections.defaultdict(list)
for f in faces: G[(f['tree_type'], f['geom'], f['tree'], f.get('proto'), f.get('instance'))].append(f)


def noise(p, s):
    p = p * s; i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f); r = 0
    def h(q): n = (q[:, 0] * 73856093) ^ (q[:, 1] * 19349663) ^ (q[:, 2] * 83492791); n = (n ^ (n >> 13)) * 1274126177; return ((n ^ (n >> 16)) & 0xffff) / 65535.
    for a in range(2):
        for b in range(2):
            for c in range(2): r = r + h(i + [a, b, c]) * (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
    return r * 2 - 1


def loop(P, T, soft):
    """Une passe de Loop ; bords ouverts (dessous absent) gardes sur leur ligne. soft : 0 = simple decoupe, 1 = Loop entier."""
    E = {}; opp = collections.defaultdict(list)
    for t in T:
        for k in range(3): a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; opp[(min(a, b), max(a, b))].append(c)
    Q = [None] * len(P); near = collections.defaultdict(set); rim = collections.defaultdict(set)
    for (a, b), o in opp.items():
        near[a].add(b); near[b].add(a)
        if len(o) == 1: rim[a].add(b); rim[b].add(a)
    for i, p in enumerate(P):
        if len(rim[i]) >= 2: r = list(rim[i])[:2]; s = p * .75 + (P[r[0]] + P[r[1]]) * .125
        elif near[i]: n = len(near[i]); b = 3 / 16 if n == 3 else 3 / (8 * n); s = p * (1 - n * b) + sum(P[j] for j in near[i]) * b
        else: s = p
        Q[i] = p * (1 - soft) + s * soft
    for (a, b), o in opp.items():
        m = (P[a] + P[b]) * .5
        if len(o) == 2: m = m * (1 - soft) + ((P[a] + P[b]) * .375 + (P[o[0]] + P[o[1]]) * .125) * soft
        E[(a, b)] = len(Q); Q.append(m)
    N = []
    for a, b, c in T:
        ab, bc, ca = E[(min(a, b), max(a, b))], E[(min(b, c), max(b, c))], E[(min(c, a), max(c, a))]
        N += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    return np.array(Q), N


remove, add, stones = [], [], 0
for key, fs in G.items():
    remove += [{**{k: f[k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group', 'stream_index')}, 'original_positions': [v['p'] for v in f['vertices']]} for f in fs]
    par = list(range(len(fs)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    seen = {}
    for i, f in enumerate(fs):
        for v in f['vertices']:
            k = tuple(round(x, 2) for x in v['p'])
            if k in seen: par[find(i)] = find(seen[k])
            seen[k] = i
    parts = collections.defaultdict(list)
    for i, f in enumerate(fs): parts[find(i)].append(f)
    for part in parts.values():
        stones += 1; ids = {}; P = []; T = []; src_v = [v for f in part for v in f['vertices']]
        for f in part:
            t = []
            for v in f['vertices']:
                k = tuple(round(x, 2) for x in v['p'])
                if k not in ids: ids[k] = len(P); P.append(np.array(v['p'], float))
                t.append(ids[k])
            if len(set(t)) == 3: T.append(tuple(t))
        P = np.array(P); lo, hi = P.min(0), P.max(0); size = float(np.linalg.norm(hi - lo)); mid = (lo + hi) / 2
        big = float(np.clip((size - 2.) / 2.5, 0, 1))                 # gros blocs : aretes gardees (sinon ils passent a travers les murs)
        Q, U = loop(P, T, .62 - .44 * big)
        if key[1] == 0: Q, U = loop(Q, U, .8 - .25 * big)                          # niveaux de detail lointains : une seule passe
        q0, q1 = Q.min(0), Q.max(0); Q = mid + (Q - (q0 + q1) / 2) * np.clip((hi - lo) / np.maximum(q1 - q0, 1e-3), .9, 1.25 - .22 * big)       # le lissage retrecit : taille d'origine rendue
        n = np.zeros_like(Q); A = np.array(U); fn = np.cross(Q[A[:, 1]] - Q[A[:, 0]], Q[A[:, 2]] - Q[A[:, 0]])
        for k in range(3): np.add.at(n, A[:, k], fn)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        if ((Q - mid) * n).sum() < 0: n = -n
        s = min(size, 3.); layer = noise(np.c_[Q[:, 0] * .5, Q[:, 1] * 5.5 / max(s, .4), Q[:, 2] * .5] + stones * 7.3, 1.)                       # strates : lits durs et tendres
        Q += n * (.055 * s * layer * (1 - np.abs(n[:, 1:2])[:, 0]) + .035 * s * noise(Q + stones * 3.1, 2.6 / max(s, .3)))[:, None]
        n2 = np.zeros_like(Q); fn = np.cross(Q[A[:, 1]] - Q[A[:, 0]], Q[A[:, 2]] - Q[A[:, 0]])
        for k in range(3): np.add.at(n2, A[:, k], fn)
        n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-9)
        if (n2 * n).sum() < 0: n2 = -n2
        O = np.array([v['p'] for v in src_v]); near = ((Q[:, None] - O[None]) ** 2).sum(-1).argmin(1)
        V = [{'p': [round(float(x), 4) for x in Q[i]], 'uv': [float(c) for c in src_v[near[i]]['uv']], 'normal': [round(float(x), 4) for x in n2[i]],
              'color_indices': [src_v[near[i]]['color']] * 3, 'color_weights': [1, 0, 0]} for i in range(len(Q))]
        base = {k: part[0][k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group')}
        add += [{**base, 'vertices': [V[a], V[b], V[c]]} for a, b, c in U]
json.dump({'description': 'Cailloux de Spargus erodes', 'remove': remove, 'add': add}, open(out, 'w'), separators=(',', ':'))
print(out, stones, 'pierres :', len(remove), '->', len(add), 'triangles')
