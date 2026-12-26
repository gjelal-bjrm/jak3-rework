"""Terrasses rocheuses de Spargus : boites a aretes vives -> roche en strates, bord arrondi et use, sable qui s'arrete irregulierement.
  <python de Blender> rochers/terrasses.py wascityb|wascitya|wasdoors     -> rochers/geo/<niveau>-terrasses-patch.json (geometrie du jeu : jamais sur GitHub)
Le dessus ne bouge presque pas : les collisions du jeu restent justes."""
import sys; sys.path.insert(0, 'palais'); from commun import *
niv = sys.argv[1]; SRC = R / f'city-remaster/cliffs/{niv}-before-cliffs.fr3'
if not SRC.exists(): SRC = R / f'remaster-build/bases/{niv}.fr3'      # porte du desert
ROC, SABLE = ['wascity-ditch-wall-top-to-ground', 'wascity-ground2ocean-shore-rocks'], ['wascity-ground-01', 'wascity-ground-2-ditch-03', 'wascity-ground-2-ditch-04', 'wascity-ground-2-ditch-05']
F = [f for f in exporte(ROC + SABLE, types=('tie',), pal=False, src=SRC) if f['geom'] == 0]
I = collections.defaultdict(list)
for f in F: I[f['tree'], f['proto'], f['instance']].append(f)
OC = collections.defaultdict(list)                       # falaise deja sculptee : la roche qui la touche ne bouge pas
if niv == 'wascityb':
    for f in exporte(['wascity-ocean-shore-rocks'], types=('tie',), pal=False, src=SRC):
        if f['geom'] == 0: OC[f['tree'], f['proto'], f['instance']].append(f)
h = lambda i: np.modf(np.abs(np.sin(i @ np.array([127.1, 311.7, 74.7])) * 43758.5453))[0]
def bruit(p):
    i = np.floor(p); f = p - i; f = f * f * (3 - 2 * f); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + h(i + [a, b, c]) * (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
    return o * 2 - 1
def fbm(p): return bruit(p) * .55 + bruit(p * 2.1 + 9.3) * .3 + bruit(p * 4.3 + 3.1) * .15
marche = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def dist_seg(P, A, B):
    d = np.full(len(P), 1e9)
    for a, b in zip(A, B):
        ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1); d = np.minimum(d, np.linalg.norm(P - a - t[:, None] * ab, axis=1))
    return d


def aretes(T):
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, inv, n = np.unique(E, axis=0, return_inverse=True, return_counts=True); return u, inv.reshape(3, -1).T, n


def decoupe(V, T, par, roc, but):
    """Coupe les aretes trop longues au milieu (les deux faces voisines ensemble : aucune fente)."""
    for _ in range(9):
        E, FE, _n = aretes(T); L = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); cut = L > but((V[E[:, 0]] + V[E[:, 1]]) / 2)
        for _k in range(6):                                  # la plus longue arete d'une face coupee l'est aussi : pas d'eclats fins
            lg = FE[np.arange(len(T)), L[FE].argmax(1)]; m = cut[FE].any(1); n0 = cut.sum(); cut[lg[m]] = True
            if cut.sum() == n0: break
        if not cut.any(): break
        mid = np.full(len(E), -1); mid[cut] = len(V) + np.arange(cut.sum()); V = np.concatenate([V, (V[E[cut, 0]] + V[E[cut, 1]]) / 2]); NT, NP, NR = [], [], []
        for t, fe, p, r, k in zip(T, mid[FE], par, roc, L[FE].argmax(1)):
            t = np.roll(t, -k); e = np.roll(fe, -k); a, b, c = t; ab, bc, ca = e            # ab : arete la plus longue
            if ab < 0: new = [(a, b, c)]
            else:
                new = ([(a, ab, ca), (ca, ab, c)] if ca >= 0 else [(a, ab, c)]) + ([(ab, b, bc), (ab, bc, c)] if bc >= 0 else [(ab, b, c)])
            NT += new; NP += [p] * len(new); NR += [r] * len(new)
        T, par, roc = np.array(NT), np.array(NP), np.array(NR)
    return V, T, par, roc


def normales(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); o = np.zeros_like(V)
    for k in range(3): np.add.at(o, T[:, k], n)
    return unit(o)


def moyenne(X, E, n):
    s = np.zeros_like(X); c = np.zeros(n); np.add.at(s, E[:, 0], X[E[:, 1]]); np.add.at(s, E[:, 1], X[E[:, 0]]); np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1); return s / np.maximum(c, 1)[:, None]


def oriente(V, T, dessus):
    """Sens vers l'exterieur : le dessus regarde vers le haut, puis de proche en proche."""
    E, FE, n = aretes(T); nor = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); sgn = np.zeros(len(T)); sgn[dessus] = np.where(nor[dessus][:, 1] < 0, -1, 1); vois = collections.defaultdict(list)
    for i, fe in enumerate(FE):
        for e in fe: vois[e].append(i)
    sens = lambda i, e: next(1 if a < b else -1 for a, b in ((T[i][j], T[i][(j + 1) % 3]) for j in range(3)) if {a, b} == set(E[e]))
    file = list(np.nonzero(sgn)[0])
    while file:
        i = file.pop()
        for e in FE[i]:
            for j in vois[e]:
                if sgn[j] == 0: sgn[j] = sgn[i] * -sens(i, e) * sens(j, e); file.append(j)
    sgn[sgn == 0] = 1; return np.where((sgn < 0)[:, None], T[:, ::-1], T), E, FE, n, vois


remove, add = [], []
for key, fs in sorted(I.items()):
    remove += [{**{q: f[q] for q in ('tree_type', 'geom', 'tree', 'draw', 'group', 'stream_index')}, 'original_positions': [v['p'] for v in f['vertices']]} for f in fs]
    P = pos(fs); K, inv = np.unique(P.reshape(-1, 3).round(2), axis=0, return_inverse=True); T = inv.reshape(-1, 3); V = np.zeros_like(K); V[inv.ravel()] = P.reshape(-1, 3)
    roc = np.array([f['material'] in ROC for f in fs]); par = np.arange(len(fs)); ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); u = np.sort(T, 1); _, first = np.unique(u, axis=0, return_index=True); keep = np.zeros(len(T), bool); keep[first] = True; ok &= keep   # faces doublees (deux sens) : une seule
    T, roc, par = T[ok], roc[ok], par[ok]
    T, E, FE, n, vois = oriente(V, T, ~roc)
    mel = np.array([len({bool(roc[i]) for i in vois[e]}) == 2 for e in range(len(E))]); A, B = V[E[mel, 0]], V[E[mel, 1]]; bA, bB = V[E[n == 1, 0]], V[E[n == 1, 1]]
    rV = P[[f['material'] in ROC for f in fs]].reshape(-1, 3)
    def but(p):
        d = dist_seg(p, A, B) if len(A) else np.full(len(p), 9.); lat = np.array(p); return np.where(d < 1.1, .56, np.where(d < 2.8, .95, 2.4)) * (1.6 if any(f['material'] == ROC[1] for f in fs) else 1)
    V, T, par, roc = decoupe(V, T, par, roc, but); P0 = V.copy(); E, FE, n = aretes(T)
    d = dist_seg(V, A, B) if len(A) else np.full(len(V), 9.); db = dist_seg(V, bA, bB) if len(bA) else np.full(len(V), 9.)
    er = np.zeros(len(V), bool); er[T[roc].ravel()] = True; es = np.zeros(len(V), bool); es[T[~roc].ravel()] = True; libre = marche(-.6, .5, db)
    if key in OC: o = pos(OC[key]); libre = libre * marche(.1, .9, dist_seg(V, o[:, [0, 1, 2]].reshape(-1, 3), o[:, [1, 2, 0]].reshape(-1, 3)))
    w = libre * np.where(er, .30 + .45 * (1 - marche(.3, 1.2, d)), .75 * (1 - marche(.15, .8, d)))
    for _ in range(5): V = V + (moyenne(V, E, len(V)) - V) * w[:, None]                                       # aretes usees
    N = normales(V, T); 
    for _ in range(3): N = unit(N + moyenne(N, E, len(V)))
    q = V + np.stack([fbm(V * .23 + 3) * .5, fbm(V * .19 + 11) * .55, np.zeros(len(V))], 1); y = q[:, 1] / .62 + .7 * bruit(V * .11); k = np.floor(y); fr = y - k
    banc = lambda k: h(np.stack([k, np.floor(V[:, 0] / 5.5 + .5 * k), np.floor(V[:, 2] / 5.5 - .3 * k)], 1)) * .45 + h(np.stack([k, 0 * k, 0 * k], 1)) * .55   # bancs plus ou moins saillants
    strate = banc(k - 1) * (1 - marche(.0, .3, fr)) + banc(k) * marche(.0, .3, fr); creux = np.exp(-((fr - .12) / .11) ** 2)
    H = unit(N * [1, .25, 1]); pente = 1 - marche(.55, .92, N[:, 1]); amp = libre * er * pente
    V = V + H * ((strate - .5) * .66 - creux * .15 + fbm(V * .42 + 5) * .46 + bruit(V * 1.7) * .11)[:, None] * amp[:, None]
    rim = libre * (1 - marche(.35, 1.2, d)); V[:, 1] += rim * (bruit(V * 1.3 + 7) * .07 + .015)
    N = normales(V, T); N = unit(N + .5 * moyenne(N, E, len(V)))
    c = V[T].mean(1); dc = dist_seg(c, A, B) if len(A) else np.full(len(c), 9.); fn = unit(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))
    larg = .42 + .75 * bruit(c * .55 + 31) + .35 * bruit(c * 1.6 + 2); rocf = roc | (dc < np.clip(larg, .12, 1.5)) | ((fn[:, 1] < .74) & (dc < 2))
    lots = {m: next(((f['draw'], f['group']) for f in fs if (f['material'] in ROC) == m), None) for m in (True, False)}
    if lots[True] is None or lots[False] is None: rocf = roc
    PV = P[par]; a, b, cc = PV[:, 0], PV[:, 1], PV[:, 2]; v0, v1 = b - a, cc - a; d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1); den = np.maximum(d00 * d11 - d01 * d01, 1e-9)
    BW = []
    for j in range(3):
        v2 = P0[T[:, j]] - a; d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1); s = (d11 * d20 - d01 * d21) / den; t = (d00 * d21 - d01 * d20) / den; x = np.clip(np.stack([1 - s - t, s, t], 1), 0, 1); BW.append(x / x.sum(1, keepdims=True))
    for i, (t, p, r) in enumerate(zip(T, par, rocf)):
        dr, gr = lots[bool(r)]; col = [v['color'] for v in fs[p]['vertices']]; UV = [v['uv'] for v in fs[p]['vertices']]
        vs = [{'p': [round(float(x), 4) for x in V[t[j]]], 'uv': [round(float(sum(BW[j][i][z] * UV[z][0] for z in range(3))), 4), .5 if r else round(float(sum(BW[j][i][z] * UV[z][1] for z in range(3))), 4)], 'normal': [round(float(x), 3) for x in N[t[j]]], 'color_indices': col, 'color_weights': [round(float(x), 3) for x in BW[j][i]]} for j in range(3)]
        for v in vs: v['color_weights'][0] = round(1 - v['color_weights'][1] - v['color_weights'][2], 3)
        add.append({'tree_type': 'tie', 'geom': 0, 'tree': key[0], 'draw': dr, 'group': gr, 'vertices': vs})
# Marches de terrain (bandes de roche plates soudees au sable) : une roche en relief posee devant, dont la crete deborde sur le sable
B = [f for f in exporte(['wascity-ditch-wall-top-to-ground-edging', 'wascity-ditch-wall-top-to-ground', 'wascity-ditch-wall-top-to-beach'] + ROC[1:], types=('tfrag',), pal=False, src=SRC) if f['geom'] == 0]; nb = 0
B.sort(key=lambda f: f['material'] == ROC[1])
for gros, fs in [(g, c) for g in (0, 1) for c in composantes([f for f in B if (f['material'] == ROC[1]) == g])]:
    P = pos(fs); K, inv = np.unique(P.reshape(-1, 3).round(2), axis=0, return_inverse=True); T = inv.reshape(-1, 3); V = np.zeros_like(K); V[inv.ravel()] = P.reshape(-1, 3)
    ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, par = T[ok], np.arange(len(fs))[ok]
    if not len(T): continue
    nor = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); T = np.where((nor[:, 1] < 0)[:, None], T[:, ::-1], T)
    V, T, par, _r = decoupe(V, T, par, np.ones(len(T), bool), lambda p: np.full(len(p), 1.05 if gros else .60)); E, FE, n = aretes(T); N = normales(V, T)
    for _ in range(3): N = unit(N + moyenne(N, E, len(V)))
    H = unit(N * [1, 0, 1] + 1e-6); saillie = (.07 + np.clip(.20 + fbm(V * .5 + 5) * .34 + bruit(V * 1.7) * .09 + (fbm(V * .21 + 8) * .75 + .25) * gros, 0, 1.5))[:, None]; V1 = V + H * saillie + [0, 1, 0] * (bruit(V * 1.1 + 7) * .05)[:, None]
    # marche basse (moins d'un metre) : relief plus discret, crete plus ensablee
    yh, yb = V[:, 1].copy(), V[:, 1].copy()
    for _ in range(3): np.maximum.at(yh, E[:, 0], yh[E[:, 1]]); np.maximum.at(yh, E[:, 1], yh[E[:, 0]]); np.minimum.at(yb, E[:, 0], yb[E[:, 1]]); np.minimum.at(yb, E[:, 1], yb[E[:, 0]])
    ha = np.repeat(marche(.45, 1.05, (yh - yb) * (1 - .8 * N[:, 1] ** 2))[:, None], 3, 1)
    for _ in range(3): ha = (ha + moyenne(ha, E, len(V))) / 2
    ha = ha[:, :1]; saillie = saillie * (.4 + .6 * ha); V1 = V + H * saillie + [0, 1, 0] * (bruit(V * 1.1 + 7) * .05)[:, None]
    face = collections.defaultdict(list)
    for t in T:
        for x in t: face[x].append(V[t].mean(0))
    haut = {x: np.mean(q, 0)[1] < V[x][1] for x, q in face.items()}; lar = .45 + .45 * (bruit(V * .6 + 31) * .7 + bruit(V * 1.7 + 2) * .3 + .4)
    rows = {0: V1, 1: V - H * (lar * .45)[:, None] + [0, 1, 0] * (.05 + .05 * bruit(V * 1.6 + 3))[:, None], 2: V - H * lar[:, None] - [0, .22, 0], 3: V + H * saillie * 1.5 - [0, .45, 0]}
    X = np.concatenate([rows[r] for r in range(4)]); m = len(V); tri = [tuple(t) for t in T]; tp = list(par); own = {}
    for q, t in enumerate(T):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): own[min(a, b), max(a, b)] = (a, b, par[q])
    for (a, b) in E[n == 1]:
        a, b, pq = own[a, b]
        for r0, r1 in (((0, 1), (1, 2)) if haut[a] and haut[b] else ((0, 3),)): tri += [(b + r0 * m, a + r0 * m, a + r1 * m), (b + r0 * m, a + r1 * m, b + r1 * m)]; tp += [pq, pq]
    T2 = np.array(tri); N2 = normales(X, T2); E2 = aretes(T2)[0]; N2 = unit(N2 + .5 * moyenne(N2, E2, len(X)))
    vt = np.concatenate([np.full(m, 100.5), 100 + .10 + .22 * ha[:, 0], np.full(m, 100.), np.full(m, 100.5)]).round(3)      # sable au bord (stone_city.glsl)
    for t, p in zip(T2, tp):
        O = P[p]; vs = []
        for x in t:
            w = 1 / (np.linalg.norm(O - V[x % m], axis=1) + .3) ** 2; w = (w / w.sum()).round(3); w[0] = round(1 - w[1] - w[2], 3)
            vs.append({'p': [round(float(v), 4) for v in X[x]], 'uv': [.5, float(vt[x])], 'normal': [round(float(v), 3) for v in N2[x]], 'color_indices': [v['color'] for v in fs[p]['vertices']], 'color_weights': [float(v) for v in w]})
        f = fs[p]; add.append({'tree_type': 'tfrag', 'geom': 0, 'tree': f['tree'], 'draw': f['draw'], 'group': f['group'], 'vertices': vs}); nb += 1
print('marches de terrain', nb)
# Rochers de transition du rivage, et dalles et pierres du chemin (petites boites, « shrub » sans relief lisse : refaites dans le decor « tie »)
def use(fs, but, lisse, amp, fixe, cible, dalle=False):
    """Une piece toute en roche : aretes usees, relief ; fixe = le bord ouvert ne bouge pas (il touche une autre piece)."""
    P = pos(fs); K, inv = np.unique(P.reshape(-1, 3).round(2), axis=0, return_inverse=True); T = inv.reshape(-1, 3); V = np.zeros_like(K); V[inv.ravel()] = P.reshape(-1, 3); par = np.arange(len(fs))
    ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, par = T[ok], par[ok]
    if not len(T): return 0
    n0 = unit(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])); T = oriente(V, T, np.abs(n0[:, 1]) > .8 * np.abs(n0[:, 1]).max())[0]
    V, T, par, _r = decoupe(V, T, par, np.ones(len(T), bool), lambda p: np.full(len(p), but)); E, FE, n = aretes(T); A, B = V[E[n == 1, 0]], V[E[n == 1, 1]]
    libre = marche(0, .5, dist_seg(V, A, B)) if fixe and len(A) else np.ones(len(V))
    for _ in range(4 if dalle else 5): V = V + (moyenne(V, E, len(V)) - V) * (libre * lisse)[:, None]
    N = normales(V, T)
    for _ in range(2): N = unit(N + moyenne(N, E, len(V)))
    if dalle: V = V + N * ((bruit(V * 1.9) * .6 + bruit(V * 4.1 + 5) * .4) * amp)[:, None] + [0, .03, 0]
    else:
        y = V[:, 1] / .62 + .7 * bruit(V * .11) + fbm(V * .19 + 11); k = np.floor(y); fr = y - k; b = lambda k: h(np.stack([k, np.floor(V[:, 0] / 5.5 + .5 * k), np.floor(V[:, 2] / 5.5 - .3 * k)], 1))
        V = V + unit(N * [1, .25, 1]) * (((b(k - 1) * (1 - marche(0, .3, fr)) + b(k) * marche(0, .3, fr) - .5) * .6 + fbm(V * .42 + 5) * .45 + bruit(V * 1.7) * .1) * amp * libre * (1 - marche(.6, .95, N[:, 1])))[:, None]
    N = normales(V, T); N = unit(N + .5 * moyenne(N, E, len(V)))
    for t, p in zip(T, par):
        O = P[p]; f = fs[p]; vs = []
        for x in t:
            w = 1 / (np.linalg.norm(O - V[x], axis=1) + .3) ** 2; w = (w / w.sum()).round(3); w[0] = round(1 - w[1] - w[2], 3); ci = [v['color'] for v in f['vertices']]
            vs.append({'p': [round(float(v), 4) for v in V[x]], 'uv': [.5, .5], 'normal': [round(float(v), 3) for v in N[x]], 'color_indices': ci, 'color_weights': [float(v) for v in w]})
        add.append({'tree_type': 'tie', 'geom': 0, 'tree': cible[0] if cible else f['tree'], 'draw': cible[1] if cible else f['draw'], 'group': cible[2] if cible else f['group'], 'vertices': vs})
    return len(T)


ote = lambda fs: [{**{q: f[q] for q in ('tree_type', 'geom', 'tree', 'draw', 'group', 'stream_index')}, 'original_positions': [v['p'] for v in f['vertices']]} for f in fs]
nr = 0; DL = collections.defaultdict(list)
for f in exporte(['wascity-cement-road'], types=('tie',), pal=False, src=SRC):
    if f['geom'] == 0: DL[f['tree'], f['proto'], f['instance']].append(f)
for g in DL.values():
    remove += ote(g)
    for fs in composantes(g): nr += use(fs, .85, .45, .06, False, None, True)
print('dalles', nr)
(R / 'rochers/geo').mkdir(exist_ok=True)
json.dump({'description': f'{niv} : terrasses rocheuses', 'remove': remove, 'add': add}, open(R / f'rochers/geo/{niv}-terrasses-patch.json', 'w'), separators=(',', ':'))
print(niv, len(I), 'terrasses', len(remove), 'retires', len(add), 'ajoutes')
