"""Salle du trone remodelee : blender -b --python palais/remodeler.py [-- apercu]. Ecrit palais/geo/palais-patch.json + .bin"""
import bpy, bmesh, sys, math, struct, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *
from mathutils import Vector, noise
t0 = time.time(); rng = np.random.default_rng(7); W = 'waspala-'
F = [f for f in exporte(json.load(open(G / 'noms.json'))) if f['geom'] == 0 and f['tree_type'] in ('tie', 'tfrag')]
B = collections.defaultdict(lambda: [[], [], [], []]); retire = []                     # par matiere : sommets p, uv, n ; couleur ; triangles
# ---- lumiere d'origine : chaque nouveau sommet prend la couleur du sommet du jeu le plus proche (palette des TIE) ----
pal = {}
for f in F:
    if f['tree_type'] == 'tie':
        for v in f['vertices']: pal.setdefault(v['color'], v['pal'])
PK = np.array(list(pal)); PV = np.array([pal[k] for k in PK], np.float32).reshape(len(PK), -1)
memo = {}
def couleur_tie(v, tie):
    if tie: return v['color']
    k = tuple(v['pal'])
    if k not in memo: memo[k] = int(PK[((PV - np.array(k, np.float32))**2).sum(1).argmin()])
    return memo[k]
class Lumiere:
    def __init__(s, fs):
        d = {}
        for f in fs:
            for v in f['vertices']: d.setdefault(tuple(np.round(v['p'], 2)), (v['p'], couleur_tie(v, f['tree_type'] == 'tie'), sum(v['pal'])))
        s.p = np.array([x[0] for x in d.values()]); s.c = np.array([x[1] for x in d.values()]); s.l = np.array([x[2] for x in d.values()], float)
    def __call__(s, q):
        q = np.asarray(q); o = np.empty(len(q), int)
        for i in range(0, len(q), 4000): o[i:i + 4000] = s.c[((q[i:i + 4000, None] - s.p[None])**2).sum(-1).argmin(1)]
        return o
    def douce(s): return int(s.c[np.argsort(s.l)[int(len(s.l) * .7)]])                 # une seule lumiere (objets isoles)
def ajoute(mat, P, UV, N, C, T):
    b = B[mat]; o = sum(len(x) for x in b[0]); b[0].append(np.asarray(P, np.float32)); b[1].append(np.concatenate([np.asarray(UV, np.float32), np.asarray(N, np.float32)], 1)); b[2].append(np.broadcast_to(np.asarray(C, np.uint32), (len(P),))); b[3].append(np.asarray(T, np.uint32) + o)
def ote(fs): retire.extend(fs)
# ---- formes de base ----
def nappe(mat, P, C, ferme_u=False, uv=(1, 1), retourne=False):
    """grille (m, n, 3) -> surface lissee"""
    m, n = P.shape[:2]; du = np.roll(P, -1, 1) - np.roll(P, 1, 1) if ferme_u else np.gradient(P, axis=1); dv = np.gradient(P, axis=0); N = np.cross(du, dv); l = np.linalg.norm(N, axis=-1, keepdims=True)
    for i in np.flatnonzero((l[..., 0] < 1e-9).any(1)): N[i] = N[i - 1 if i else 1]; l[i] = np.linalg.norm(N[i], axis=-1, keepdims=True)
    N = N / np.maximum(l, 1e-9) * (-1 if retourne else 1)
    if ferme_u: P = np.concatenate([P, P[:, :1]], 1); N = np.concatenate([N, N[:, :1]], 1); n += 1
    U = np.stack(np.meshgrid(np.linspace(0, uv[0], n), np.linspace(0, uv[1], m)), -1); i, j = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing='ij'); a = (i * n + j).ravel(); T = np.concatenate([np.stack([a, a + 1, a + n + 1], 1), np.stack([a, a + n + 1, a + n], 1)])
    p = P.reshape(-1, 3); ajoute(mat, p, U.reshape(-1, 2), N.reshape(-1, 3), C(p) if callable(C) else C, T)
def tour(mat, prof, centre, C, n=48, lobe=None, uv=(6, 1), lisse=0):
    """surface de revolution verticale ; lobe(th, i) module le rayon. Les aretes du profil sont doublees de pres pour rester nettes"""
    q = np.array(prof, float)
    if lisse:
        t = np.linspace(0, len(q) - 1, len(q) * lisse); k = np.clip(t.astype(int), 0, len(q) - 2); f = (t - k)[:, None]; g = np.concatenate([[2 * q[0] - q[1]], q, [2 * q[-1] - q[-2]]]); a, b, c, d = g[k], g[k + 1], g[k + 2], g[k + 3]; q = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3); q[:, 0] = np.maximum(q[:, 0], 0)
    th = np.arange(n) / n * 2 * np.pi; r = q[:, :1] * np.ones(n); r = r * (np.array([lobe(th, y) for y in q[:, 1]]) if lobe else 1)
    P = np.stack([centre[0] + r * np.cos(th), centre[1] + q[:, 1:] * np.ones(n), centre[2] + r * np.sin(th)], -1); nappe(mat, P, C, True, uv, retourne=False)
def tube(mat, pts, ray, C, n=10, ferme=False, aplati=1., haut=None, uv=None):
    p = np.array(pts, float); ray = np.broadcast_to(np.array(ray, float), len(p)); t = np.roll(p, -1, 0) - np.roll(p, 1, 0) if ferme else np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    a = np.array(haut, float) if haut is not None else (np.array([0, 1., 0]) if abs(t[:, 1]).mean() < .8 else np.array([1., 0, 0])); X = np.cross(t, a); X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-12; Y = np.cross(X, t); w = np.arange(n) / n * 2 * np.pi
    P = p[:, None] + (X[:, None] * np.cos(w)[None, :, None] + Y[:, None] * np.sin(w)[None, :, None] * aplati) * ray[:, None, None]; L = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
    if ferme: P = np.concatenate([P, P[:1]])
    else: P = np.concatenate([p[None, :1].repeat(n, 1), P, p[None, -1:].repeat(n, 1)])
    nappe(mat, P, C, True, uv or (1, L), retourne=True)
def boule(mat, c, r, C, n=12): th = np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1); tour(mat, np.stack([np.cos(th) * r, np.sin(th) * r], 1), c, C, n, uv=(1, 1))
def lisse_ligne(p, k=6):
    p = np.array(p, float); g = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); o = []
    for i in range(len(p) - 1):
        a, b, c, d = g[i:i + 4]
        for t in np.arange(k) / k: o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.array(o + [p[-1]])
# ---- maillage du jeu -> biseaux, lissage, relief ----
def maille(fs, soude=.004):
    bm = bmesh.new(); U = bm.loops.layers.uv.new(); mats = sorted({f['material'] for f in fs}); vs = {}; r = max(1, int(1 / soude))
    for f in fs:
        k = []
        for v in f['vertices']:
            q = tuple(int(round(c * r)) for c in v['p'])
            if q not in vs: vs[q] = bm.verts.new(v['p'])
            k.append(vs[q])
        if len(set(k)) < 3: continue
        try: g = bm.faces.new(k)
        except ValueError: continue
        g.material_index = mats.index(f['material'])
        for l, v in zip(g.loops, f['vertices']): l[U].uv = v['uv'][:2]
    bm.normal_update(); return bm, U, mats
def oriente(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
def verse(bm, U, mats, lum, angle=42.):
    """triangles, normales lissees par groupe d'angle, sommets partages"""
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
    co = np.array([v.co for v in bm.verts]); fv = np.array([[v.index for v in f.verts] for f in bm.faces]); 
    if not len(fv): return
    mi = np.array([f.material_index for f in bm.faces]); uv = np.array([[l[U].uv[:] for l in f.loops] for f in bm.faces]); cr = np.cross(co[fv[:, 1]] - co[fv[:, 0]], co[fv[:, 2]] - co[fv[:, 0]]); ar = np.linalg.norm(cr, axis=1); ok = ar > 1e-9; fn = cr / np.maximum(ar, 1e-12)[:, None]
    adj = [[] for _ in co]; ca = math.cos(math.radians(angle))
    for i, t in enumerate(fv):
        if ok[i]:
            for v in t: adj[v].append(i)
    col = lum(co) if callable(lum) else np.full(len(co), lum); vus = collections.defaultdict(dict); sorties = collections.defaultdict(lambda: ([], [], [], [], []))
    for i, t in enumerate(fv):
        if not ok[i]: continue
        s = sorties[mi[i]]; d = vus[mi[i]]; tri = []
        for k, v in enumerate(t):
            a = np.array(adj[v]); w = fn[a] @ fn[i] > ca; n = (cr[a] * w[:, None]).sum(0); n /= max(np.linalg.norm(n), 1e-12); q = (v, *np.round(n * 20).astype(int), *np.round(uv[i, k] * 500).astype(int))
            if q not in d: d[q] = len(s[0]); s[0].append(co[v]); s[1].append(uv[i, k]); s[2].append(n); s[3].append(col[v])
            tri.append(d[q])
        s[4].append(tri)
    for m, s in sorties.items(): ajoute(mats[m], *s)
def biseaute(fs, lum, larg=None, seg=2, angle=20.):
    bm, U, mats = maille(fs)
    if len(bm.faces) < 1: bm.free(); return
    bmesh.ops.dissolve_limit(bm, angle_limit=.012, use_dissolve_boundaries=False, verts=bm.verts[:], edges=bm.edges[:], delimit={'MATERIAL', 'UV'})
    P = np.array([v.co for v in bm.verts]); size = np.sort(np.ptp(P, 0))[1]; w = larg or float(np.clip(size * .022, .018, .075)); a = math.radians(angle)
    E = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > a]
    if E: bmesh.ops.bevel(bm, geom=E, offset=w, offset_type='OFFSET', segments=seg, profile=.5, affect='EDGES', clamp_overlap=True, loop_slide=True, miter_outer='SHARP', miter_inner='SHARP')
    verse(bm, U, mats, lum); bm.free()
def relief(p, taille):
    """rocher : grandes facettes usees, bancs, fissures, grain ; hauteur en metres"""
    q = p * .55; v, _ = noise.voronoi(q + Vector((3.1, 7.7, 1.3)), distance_metric='DISTANCE'); crack = v[1] - v[0]
    big = noise.fractal(p * .33 + Vector((9, 2, 5)), 1., 2., 3); rid = noise.ridged_multi_fractal(p * .8, 1., 2.1, 4, 1., 2.) - 1.1; fin = noise.fractal(p * 3.1, .9, 2.1, 4)
    ban = (p.y * 1.35 + .5 * noise.noise(p * .5)) % 1.; ban = min(ban, 1 - ban) * 2
    return taille * (.16 * big + .10 * rid + .055 * fin - .16 * max(0., 1 - crack / .16)**2 - .07 * max(0., 1 - ban / .22))
def rocher(fs, lum):
    bm, U, mats = maille(fs, .01); P = np.array([v.co for v in bm.verts]); haut = P[:, 1].max(); taille = float(np.clip(np.sort(np.ptp(P, 0))[1] / 3., .35, 1.25))
    for tours in range(5):
        E = [e for e in bm.edges if (e.calc_length() > (.42 if (e.verts[0].co.y + e.verts[1].co.y) / 2 > 239.2 else 1.6))]
        if not E: break
        bmesh.ops.subdivide_edges(bm, edges=E, cuts=1, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    dedans = [v for v in bm.verts if not v.is_boundary]
    for _ in range(3): bmesh.ops.smooth_vert(bm, verts=dedans, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update(); D = [(v, v.normal * (relief(v.co, taille) + .075 * taille)) for v in dedans]
    for v, d in D: v.co += d
    bm.normal_update(); verse(bm, U, mats, lum, 75.); bm.free()
# ---- objets neufs ----
def maillon(c, lum):
    P = np.unique(pos(c).reshape(-1, 3).round(3), axis=0); o = P.mean(0); w, V = np.linalg.eigh(np.cov((P - o).T)); z, y, x = V[:, 0], V[:, 1], V[:, 2]; o = o + sum(a * ((P - o) @ a).max() / 2 + a * ((P - o) @ a).min() / 2 for a in (x, y, z)); L, l, e = (np.ptp(P @ a) / 2 for a in (x, y, z)); r = min(max(e * .62, .10), l * .42); R = l - r; D = max(L - r - R, .02)
    a = np.concatenate([np.linspace(-np.pi / 2, np.pi / 2, 7), np.linspace(np.pi / 2, 3 * np.pi / 2, 7)]); s = np.r_[np.ones(7), -np.ones(7)]; T = o + ((np.cos(a) * R + s * D)[:, None] * x + (np.sin(a) * R)[:, None] * y); tube(W + 'chain-anchor', T, r, lum, 8, True, haut=z, uv=(1, 4))
def trepied(fs):
    P = pos(fs).reshape(-1, 3); c = (P.min(0) + P.max(0)) / 2; y = P[:, 1].min(); h = np.ptp(P[:, 1]) / 3.56; lum = Lumiere(fs).douce(); o = (c[0], y, c[2]); fer, or_ = W + 'fire-holder01', W + 'fire-holder03'
    canel = lambda th, yy: 1 - .085 * np.abs(np.cos(th * 6))**6; godron = lambda th, yy: 1 + .045 * np.abs(np.sin(th * 12))**.7 * np.clip((3.12 - yy) * 2.2, 0, 1) * np.clip((yy - 2.62) * 8, 0, 1)
    k = lambda q: [(r * h, a * h) for r, a in q]
    tour(fer, k([(.34, .55), (.42, .62), (.40, .80), (.34, 1.2), (.29, 1.8), (.27, 2.3), (.29, 2.42)]), o, lum, 96, canel, lisse=3)
    tour(or_, k([(.28, 2.38), (.36, 2.40), (.41, 2.46), (.36, 2.52), (.30, 2.54), (.37, 2.57), (.39, 2.61), (.33, 2.65)]), o, lum, 32, lisse=4)
    tour(or_, k([(.35, .50), (.47, .52), (.52, .60), (.46, .68), (.38, .72)]), o, lum, 32, lisse=4)
    tour(fer, k([(.30, 2.62), (.58, 2.66), (.88, 2.80), (1.10, 3.00), (1.22, 3.22), (1.27, 3.34)]), o, lum, 144, godron, lisse=3)
    tour(or_, k([(1.25, 3.30), (1.34, 3.33), (1.39, 3.40), (1.38, 3.48), (1.30, 3.53), (1.20, 3.50), (1.15, 3.40), (1.12, 3.28)]), o, lum, 48, lisse=4)
    tour(W + 'fire-coal', k([(1.14, 3.24), (.95, 3.30), (.6, 3.34), (.3, 3.36), (0, 3.37)]), o, lum, 40, lambda th, yy: 1 + 0 * th, lisse=3)
    bas = P[P[:, 1] < y + .16]; A = np.arctan2(bas[:, 2] - c[2], bas[:, 0] - c[0]); base = np.angle(np.exp(4j * A).mean()) / 4
    for q in range(4):
        a = base + q * np.pi / 2; d = np.array([math.cos(a), 0, math.sin(a)]); L = lisse_ligne([(.30, 1.22, .10), (.46, 1.24, .14), (.66, 1.02, .15), (.80, .62, .125), (.90, .28, .105), (1.05, .10, .115), (1.22, .10, .10), (1.30, .07, .04)], 5) * h; tube(fer, np.array(o) + d * L[:, :1] + np.array([0, 1, 0]) * L[:, 1:2], L[:, 2], lum, 10)
        for e in (-.32, 0, .32): b = a + e * .28; g = np.array([math.cos(b), 0, math.sin(b)]); L = lisse_ligne([(1.10, .13, .055), (1.24, .15, .06), (1.36, .07, .035), (1.42, .02, .008)], 4) * h; tube(or_, np.array(o) + g * L[:, :1] + np.array([0, 1, 0]) * L[:, 1:2], L[:, 2], lum, 8)
    for q in range(12):                      # palmettes dorees sous le rebord
        a = q * np.pi / 6; d = np.array([math.cos(a), 0, math.sin(a)]); L = lisse_ligne([(.86, 2.80, .02), (1.0, 2.90, .085), (1.14, 3.05, .10), (1.24, 3.20, .075), (1.31, 3.31, .03)], 4) * h; tube(or_, np.array(o) + d * L[:, :1] + np.array([0, 1, 0]) * L[:, 1:2], L[:, 2], lum, 8, aplati=.45, haut=np.cross(d, [0, 1, 0]))
def contour_haut(fs, tol=.10):
    """ligne du rebord : aretes entre une face presque horizontale tournee vers le haut et une face raide exterieure"""
    P = pos(fs); y = P[..., 1].max(); q = np.unique(P.reshape(-1, 3)[P.reshape(-1, 3)[:, 1] > y - tol].round(3), axis=0); c = q.mean(0); a = np.arctan2(q[:, 2] - c[2], q[:, 0] - c[0]); r = np.hypot(q[:, 2] - c[2], q[:, 0] - c[0]); o = np.argsort(a); L = []
    for i in o:
        if L and abs(a[L[-1]] - a[i]) < .06: L[-1] = i if r[i] > r[L[-1]] else L[-1]
        else: L.append(i)
    # enveloppe convexe : seul le tour exterieur
    q2 = q[np.lexsort((q[:, 2], q[:, 0]))]; 
    def demi(p):
        h = []
        for x in p:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (x[2] - h[-2][2]) - (h[-1][2] - h[-2][2]) * (x[0] - h[-2][0]) <= .003: h.pop()
            h.append(x)
        return h[:-1]
    return np.array(demi(q2) + demi(q2[::-1]))
def rebord(fs, r, mat, lum, clous=0.):
    q = contour_haut(fs); n = len(q); pts = []
    for i in range(n):                                  # coins arrondis
        a, b, c = q[i - 1], q[i], q[(i + 1) % n]; u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b); k = min(.22, np.linalg.norm(a - b) * .3, np.linalg.norm(c - b) * .3)
        for t in (0, .25, .5, .75, 1): pts.append((1 - t)**2 * (b + u * k) + 2 * t * (1 - t) * b + t * t * (b + v * k))
    tube(mat, pts, r, lum, 10, True, uv=(1, 12))
    if clous:
        for i in range(n):
            a, b = q[i], q[(i + 1) % n]; L = np.linalg.norm(b - a); m = int(L / clous)
            for k in range(m): boule(mat, a + (b - a) * (k + .5) / m + [0, -r * 2.6, 0], r * .8, lum, 8)
def anneau(q, n=120, arrondi=4):
    for _ in range(arrondi): r = np.roll(q, -1, 0); q = np.stack([q * .75 + r * .25, q * .25 + r * .75], 1).reshape(-1, 3)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.concatenate([q, q[:1]]), axis=0), axis=1))]; t = np.linspace(0, l[-1], n, endpoint=False); c = np.concatenate([q, q[:1]]); return np.stack([np.interp(t, l, c[:, k]) for k in range(3)], 1)
def vasque(fs, lum, godrons=26, epais=.09):
    """brasero mural ou suspendu : bassin bombe a godrons, levre, bandeau et culot dores, lit de braises. Garde l'emprise de l'ancien"""
    h = contour_haut(fs, .12); P = pos(fs).reshape(-1, 3); yb = P[:, 1].min(); b = P[P[:, 1] < yb + .12]; cb = b.mean(0); q = anneau(h[:, :]); q[:, 1] = h[:, 1].mean(); yt = q[0, 1]; d = yt - yb; c = q.mean(0); n = len(q)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.concatenate([q, q[:1]]), axis=0), axis=1))]; ph = l[:-1] / l[-1] * godrons * np.pi; T = np.roll(q, -1, 0) - np.roll(q, 1, 0); N = np.stack([T[:, 2], 0 * T[:, 0], -T[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); N *= np.sign(((q - c) * N).sum(1).mean()); fond = cb + (q - c) * .16
    def ligne(t, creux=True):
        w = t * np.pi / 2; r = q * math.cos(w)**.85 + fond * (1 - math.cos(w)**.85); r = r.copy(); r[:, 1] = yt - d * math.sin(w)**1.1; k = np.clip((t - .20) * 9, 0, 1) * np.clip((.97 - t) * 6, 0, 1)
        return r + N * ((np.abs(np.sin(ph)) ** .7 - .5) * .10 * k * math.cos(w))[:, None] if creux else r
    nappe(W + 'fire-holder01', np.array([ligne(t) for t in np.linspace(0, 1, 26)]), lum, True, (8, 1)); ajoute(W + 'fire-holder01', np.concatenate([[cb], ligne(1.)]), np.zeros((n + 1, 2)), np.tile([0, -1., 0], (n + 1, 1)), lum, [[0, i + 1, (i + 1) % n + 1] for i in range(n)])
    or_ = W + 'fire-holder03'; tube(or_, q + N * .01, epais, lum, 12, True, haut=(0, 1, 0), uv=(1, 14)); dd = q - N * .14; tube(or_, dd - [0, .02, 0], epais * .6, lum, 8, True, haut=(0, 1, 0), uv=(1, 14)); nappe(or_, np.array([dd, dd - [0, .30, 0]]), lum, True)
    tube(or_, ligne(.17, False) + N * .015, epais * .42, lum, 8, True, haut=(0, 1, 0), uv=(1, 14)); m = int(l[-1] / .34)
    for i in range(m): k = int(i * n / m); boule(or_, ligne(.095, False)[k] + N[k] * .02, .045, lum, 8)
    br = np.array([c + (dd - c) * k + [0, -.10 + .10 * (1 - k * k), 0] for k in (1., .8, .55, .3, .01)]); nappe(W + 'fire-coal', br, lum, True)
    tour(or_, [(0, -.62), (.03, -.54), (.075, -.40), (.05, -.30), (.13, -.22), (.17, -.12), (.12, -.03), (.24, .03), (.26, .12)], (cb[0], yb, cb[2]), lum, 24, lisse=4)
def coupe(fs_boite, fs):
    lum = Lumiere(fs); y1 = 270.4; o = (1998.0, 0., -446.4); P = pos([f for f in fs if f['material'] == W + 'fountain-base01']).reshape(-1, 3); o = ((P[:, 0].min() + P[:, 0].max()) / 2, 0., (P[:, 2].min() + P[:, 2].max()) / 2); y0, y1 = P[:, 1].min(), P[:, 1].max(); H = pos([f for f in fs if f['material'] == W + 'fountain-base02']).reshape(-1, 3); top = H[:, 1].max(); R = np.hypot(P[:, 0] - o[0], P[:, 2] - o[2]).max(); print('coupe', o, y0, y1, top, R)
    s = np.unique(np.concatenate([np.stack([np.hypot(P[:, 0] - o[0], P[:, 2] - o[2]), P[:, 1]], 1), np.stack([np.hypot(H[:, 0] - o[0], H[:, 2] - o[2]), H[:, 1]], 1)]).round(1), axis=0); print(s[np.argsort(s[:, 1])][:60].tolist())
# ==== tri de la salle ====
C0 = np.array([2009., 0, -461.]); interieur = lambda P: np.hypot(P[..., 0] - C0[0], P[..., 2] - C0[2]).max() < 84 and P[..., 1].min() > 180
T = collections.defaultdict(list); tf = [f for f in F if f['tree_type'] == 'tfrag']
for f in F:
    if f['tree_type'] == 'tie': T[f['proto'], f['instance']].append(f)
compte = collections.Counter(); debut = time.time()
PLANTES = {23, 24, 25, 26, 28}; ROCHES = {12, 13, 15, 16, 17, 20, 35, 36, 37, 38}
for (p, i), fs in sorted(T.items()):
    if p in PLANTES or p in (29, 30, 31): continue
    lum = Lumiere(fs)
    if p in ROCHES:
        for c in composantes(fs): rocher(c, lum)
    elif p == 11: trepied(fs)
    elif p in (32, 19, 14, 5):
        corps = [f for f in fs if f['material'] == W + 'fire-holder03'] if p in (5, 14) else []
        if corps: vasque(corps, lum.douce())
        for c in composantes([f for f in fs if f['material'] != W + 'fire-holder03'] if corps else fs):
            m = {f['material'] for f in c}
            if p == 32 or (p == 14 and m == {W + 'chain-anchor'} and len(c) in (36, 28, 32)): maillon(c, lum)
            else: biseaute(c, lum, .05 if p in (5, 14) else None, 3)
    elif p == 27:
        P = pos([f for f in fs if f['material'] == W + 'column-plate']).reshape(-1, 3); c = (P.min(0) + P.max(0)) / 2; y = P[:, 1].min(); h, r = np.ptp(P[:, 1]), np.ptp(P[:, 0]) / 2; l = lum.douce(); o = (c[0], y, c[2])
        tour(W + 'column-plate', [(r * a, h * b) for a, b in ((.55, 0), (.62, .03), (.60, .08), (.80, .22), (.96, .42), (1.0, .60), (.94, .76), (.84, .85))], o, l, 64, lisse=4); tour(W + 'fire-holder03', [(r * a, h * b) for a, b in ((.83, .83), (.92, .86), (.96, .92), (.93, .98), (.84, 1.0), (.76, .97), (.74, .88))], o, l, 48, lisse=4); tour(W + 'fire-holder03', [(r * a, h * b) for a, b in ((.965, .50), (1.02, .52), (1.02, .56), (.975, .58))], o, l, 48, lisse=3); tour(W + 'palm-dirt', [(r * .78, h * .86), (r * .4, h * .90), (0, h * .92)], o, l, 32, lisse=4)
    else:
        for c in composantes(fs): biseaute(c, lum)
    ote(fs); compte[p] += 1
print('objets', dict(compte), round(time.time() - debut), 's', flush=True)
# ==== plantes : tout est modele, feuille par feuille ====
VERT, SEC, TRONC = W + 'palmplant-leaf-02', W + 'palmtree-beard', W + 'palmtree-trunk-01'; ALEA = np.random.default_rng(11)
allp = Lumiere([f for f in F if f['tree_type'] == 'tie' and f['proto'] < 28])
def lum_ici(c, r=7.):
    k = np.flatnonzero(((allp.p - c)**2).sum(1) < r * r); return int(allp.c[k[np.argsort(allp.l[k])[int(len(k) * .72)]]]) if len(k) > 3 else allp.douce()
def lame(mat, axe, larg, cote, C, sorte, pli=.35, graine=0.):
    """une feuille : axe (n,3), demi-largeur (n), direction laterale ; pliee le long de la nervure. uv.x travers, uv.y sorte + longueur"""
    axe = np.asarray(axe, float); n = len(axe); t = np.gradient(axe, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; S = np.cross(np.cross(t, np.broadcast_to(cote, t.shape)), t); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9; H = np.cross(S, t); w = np.asarray(larg)[:, None]
    P = np.concatenate([axe - S * w + H * w * pli, axe, axe + S * w + H * w * pli]); g = np.linspace(0, .96, n); uv = np.concatenate([np.stack([np.full(n, x), sorte + g], 1) for x in (0., .5, 1.)]); uv[:, 0] += graine * 0
    N = np.concatenate([H - S * -pli * 1.2, H, H - S * pli * 1.2]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; i = np.arange(n - 1); T = np.concatenate([np.stack([a + i, a + i + 1, a + n + i], 1) for a in (0, n)] + [np.stack([a + i + 1, a + n + i + 1, a + n + i], 1) for a in (0, n)]); ajoute(mat, P, uv, N, C, T)
def eventail(o, dir_, L, C, sec=False, segs=22):
    """palme en eventail : petiole arque puis folioles rayonnantes plissees"""
    d = np.array(dir_, float); d /= np.linalg.norm(d); up = np.array([0, 1., 0]); side = np.cross(d, up); side /= np.linalg.norm(side) + 1e-9; pl = L * ALEA.uniform(.50, .62); tomb = .10 if not sec else .0
    t = np.linspace(0, 1, 6)[:, None]; pet = o + d * pl * t - up * pl * tomb * t**2 * 1.6; tube(SEC if sec else VERT, pet, np.linspace(.030, .014, 6) * L / 1.4, C, 5, uv=(1, .9) if not sec else (1, .9)); e = pet[-1]; f = pet[-1] - pet[-2]; f /= np.linalg.norm(f); nn = np.cross(side, f)
    A = np.linspace(-2.15, 2.15, segs)
    for a in A:
        a += ALEA.uniform(-.035, .035); u = f * math.cos(a) + side * math.sin(a) + nn * .16 * math.cos(a * .6); u /= np.linalg.norm(u); l = L * (.60 + .10 * math.cos(a)) * ALEA.uniform(.92, 1.05); s = np.linspace(0, 1, 5); mou = (.05 + .30 * ALEA.random()) if not sec else .75
        axe = e + u * (s * l)[:, None] - up * (l * mou * np.clip(s - .42, 0, 1)**2 * 1.5)[:, None] - f * (.10 * l * abs(math.sin(a)) * s**2)[:, None]; w = l * .052 * np.array([.35, .95, 1.0, .68, .03]) * 1.12 * (1.2 if not sec else .8); lame(SEC if sec else VERT, axe, w, np.cross(u, nn), C, 3 if sec else 0, .55)
def palmier(fs, feuilles, barbe):
    P = pos(fs).reshape(-1, 3); y0, y1 = P[:, 1].min(), P[:, 1].max(); ax = []
    for y in np.linspace(y0, y1, 7): k = np.abs(P[:, 1] - y) < (y1 - y0) / 7; q = P[k]; ax.append([*((q.min(0) + q.max(0)) / 2)[[0]], y, ((q.min(0) + q.max(0)) / 2)[2], np.sort(np.ptp(q, 0)[[0, 2]])[0] / 2])
    ax = np.array(ax); ax[:, 3] = np.clip(ax[:, 3], .12, .30); ax = lisse_ligne(ax, 6); C = lum_ici(ax[-1, :3]); tube(TRONC, ax[:, :3], ax[:, 3] * .92, C, 18, uv=(2, 6)); H = y1 - y0; n = int(H / .105)
    for i in range(n):                                   # bases des vieilles palmes, en ecailles montantes
        t = (i + .5) / n; j = min(int(t * (len(ax) - 1)), len(ax) - 2); c = ax[j]; r = c[3] * .95
        for k in range(6): a = k * 2 * np.pi / 6 + i * 2.399; d = np.array([math.cos(a), 0, math.sin(a)]); b = c[:3] + d * r * .80; s = r * ALEA.uniform(.85, 1.15); L = np.array([b - [0, s * .35, 0], b + d * s * .28 + [0, s * .25, 0], b + d * s * .52 + [0, s * .75, 0]]); tube(TRONC, L, np.array([.40, .40, .16]) * s, C, 6, aplati=.42, haut=np.cross(d, [0, 1., 0]), uv=(.5, .3))
    top = ax[-1, :3]; k = [f for f in feuilles if np.linalg.norm(f - top) < 2.6]; L = np.clip(H * .42, .95, 1.9) * ALEA.uniform(.9, 1.1); m = int(np.clip(H * 8, 15, 27)); a0 = ALEA.uniform(0, 6.28)
    for i in range(m): t = (i + .5) / m; el = math.radians(78 - 104 * t**.85) + ALEA.uniform(-.09, .09); a = a0 + i * 2.39996; eventail(top + [0, .10 - .28 * t, 0], [math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)], L * (.78 + .22 * math.sin(np.pi * min(t * 1.4, 1))), C)
    if barbe:
        for i in range(9): a = a0 + i * 2.39996; el = math.radians(-58 - 18 * ALEA.random()); eventail(top - [0, .30, 0], [math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)], L * .72, C, True, 12)
def fougere(c, R, C):
    for i in range(24):
        t = i / 24; a = i * 2.39996 + ALEA.uniform(-.2, .2); d = np.array([math.cos(a), 0, math.sin(a)]); L = R * (1.12 - .35 * (1 - t)) * ALEA.uniform(.85, 1.1); el = 1.30 - .75 * t; s = np.linspace(0, 1, 26)[:, None]; w = el - s * (1.15 + .55 * t); st = np.cumsum(np.concatenate([d * np.cos(w) + np.array([0, 1., 0]) * np.sin(w)], 0) * L / 26, 0); axe = c + st
        tube(VERT, axe[::3], np.linspace(.022, .005, len(axe[::3])) * R / 1.5, C, 5, uv=(1, .9)); side = np.cross(d, [0, 1., 0])
        for k in range(2, 26):
            g = k / 25; tan = axe[k] - axe[k - 1]; tan /= np.linalg.norm(tan); l = L * .25 * math.sin(np.pi * min(1, .16 + g * .86))**.8
            for z in (-1, 1): u = side * z * .93 + tan * .42; q = np.linspace(0, 1, 4)[:, None]; lame(VERT, axe[k] + u * l * q - np.array([0, 1., 0]) * l * .22 * q**2, l * .135 * np.array([.55, 1., .7, .04]), tan, C, 1, .25)
def larges(c, R, C):
    for i in range(20):
        t = i / 20; a = i * 2.39996; d = np.array([math.cos(a), 0, math.sin(a)]); L = R * ALEA.uniform(.85, 1.12) * (1.05 - .25 * (1 - t)); el = 1.38 - .80 * t; s = np.linspace(0, 1, 13)[:, None]; w = el - s**1.4 * (1.5 + .5 * t); axe = c + np.cumsum((d * np.cos(w) + np.array([0, 1., 0]) * np.sin(w)) * L / 13, 0); g = s[:, 0]; lame(VERT, axe, L * .085 * np.clip(np.where(g < .28, .16 + g * .5, np.sin(np.pi * np.clip((g - .12) / .90, 0, 1))**.75), .02, 1), np.cross(d, [0, 1., 0]), C, 4, .30)
def liane(P, C):
    q = P.reshape(-1, 3); y0, y1 = q[:, 1].min(), q[:, 1].max(); ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); pr = ar / ar.sum(); m = P.mean(1)
    for i in range(34):
        f = ALEA.choice(len(P), p=pr); b = ALEA.dirichlet([1, 1, 1]); o = (P[f] * b[:, None]).sum(0); o[1] = max(o[1], y0 + (y1 - y0) * ALEA.uniform(.45, 1)); L = min(o[1] - y0, (y1 - y0) * ALEA.uniform(.30, .75)); k = max(int(L / .115), 4); s = np.linspace(0, 1, k); bal = ALEA.uniform(0, 6.28); axe = np.stack([o[0] + .10 * np.sin(s * 5 + bal) * s**.5, o[1] - L * s, o[2] + .10 * np.cos(s * 4.3 + bal) * s**.5], 1); tube(VERT, axe[::2] if k > 5 else axe, .008, C, 4, uv=(1, .9))
        for j in range(k):
            a = ALEA.uniform(0, 6.28); d = np.array([math.cos(a), -.55 - .5 * ALEA.random(), math.sin(a)]); d /= np.linalg.norm(d); l = ALEA.uniform(.13, .23) * (1.05 - .45 * s[j]); r = np.linspace(0, 1, 5)[:, None]; lame(VERT, axe[j] + d * l * r - np.array([0, 1., 0]) * l * .22 * r**2, l * np.array([.10, .40, .36, .20, .01]), np.cross(d, [0, 1., 0]), C, 2, .28)
def galet(P, lum):
    q = P.reshape(-1, 3); c = q.mean(0); e = np.maximum(np.ptp(q, 0) / 2, .05); bm = bmesh.new(); bm.loops.layers.uv.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.); g = Vector(c)
    for v in bm.verts: n = v.co.copy(); k = 1 + .30 * noise.noise(n * 1.1 + g) + .10 * noise.noise(n * 2.7 + g); v.co = Vector([c[i] + n[i] * k * e[i] * .95 for i in range(3)])
    verse(bm, bm.loops.layers.uv[0], [W + 'cliff-rock-02'], lum, 80.); bm.free()
FE = [pos(fs).reshape(-1, 3).mean(0) for (p, i), fs in T.items() if p == 26]; BA = [pos(fs).reshape(-1, 3).mean(0) for (p, i), fs in T.items() if p == 24]
for (p, i), fs in sorted(T.items()):
    if p in (23, 28): t = pos(fs).reshape(-1, 3); t = t[t[:, 1] > t[:, 1].max() - .3].mean(0); palmier(fs, FE, any(np.linalg.norm(b - t) < 1.6 for b in BA))
    if p in PLANTES: ote(fs)
print('palmiers', sum(p in (23, 28) for p, i in T), round(time.time() - debut), 's', flush=True)
NS = [W + 'shrub-plant', 'for-shrub-moss', W + 'small-rocks']; G2 = collections.defaultdict(list)
for f in exporte(NS, ('shrub',), False): G2[f['material'], f['instance']].append(f)
for z, ((m, i), fs) in enumerate(sorted(G2.items())):
    P = pos(fs); q = P.reshape(-1, 3); c = (q.min(0) + q.max(0)) / 2; l = lum_ici(c)
    if m == NS[0]: c[1] = q[:, 1].min() + .05; R_ = max(np.ptp(q[:, 0]), np.ptp(q[:, 2])) * .5; (fougere if z % 3 else larges)(c, R_, l)
    elif m == NS[1]: liane(P, l)
    else:
        for c in composantes(fs): galet(pos(c), l)
    ote(fs)
print('plantes', len(G2), round(time.time() - debut), 's', flush=True)
# tfrag : architecture de la salle, statue, trone, coupe
arch = [f for f in tf if f['material'].startswith(W) and f['material'] not in (W + 'glass-03', W + 'corgmetal', W + 'lowres-desert-mount-01', W + 'water', W + 'pool-floor') and interieur(np.array([v['p'] for v in f['vertices']]))]
statue = [f for f in arch if f['material'] in (W + 'blue-01', W + 'red-01', W + 'yellow-01')]; lum = Lumiere(statue)
for c in composantes(statue):
    bm, U, mats = maille(c); P = np.array([v.co for v in bm.verts])
    bmesh.ops.dissolve_limit(bm, angle_limit=.01, use_dissolve_boundaries=False, verts=bm.verts[:], edges=bm.edges[:], delimit={'MATERIAL'})
    me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('s', me); bpy.context.collection.objects.link(o); q = bmesh.new(); q.from_mesh(me)
    cl = q.edges.layers.float.get('crease_edge') or q.edges.layers.float.new('crease_edge')
    for e in q.edges: a = e.calc_face_angle(0) if len(e.link_faces) == 2 else 3.; e[cl] = float(np.clip((math.degrees(a) - 38) / 40, 0, .82))
    q.to_mesh(me); q.free(); s = o.modifiers.new('s', 'SUBSURF'); s.levels = 2; s.uv_smooth = 'PRESERVE_BOUNDARIES'; ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); q = bmesh.new(); q.from_mesh(ev); verse(q, q.loops.layers.uv[0], mats, lum, 50.); q.free()
print('statue', len(statue), len(composantes(statue)), round(time.time() - debut), 's', flush=True)
ids = {id(f) for f in statue}; reste = [f for f in arch if id(f) not in ids]; roche = [f for f in reste if 'cliff-rock' in f['material']]; lum = Lumiere(roche)
for c in composantes(roche): rocher(c, lum)
ids |= {id(f) for f in roche}; reste = [f for f in arch if id(f) not in ids]; coupe(None, [f for f in reste if 'fountain-base0' in f['material'] and np.mean([v['p'][1] for v in f['vertices']]) > 258])
for c in composantes(reste): biseaute(c, Lumiere(c))
# trone : couronne solaire doree derriere le dossier
D = pos([f for f in reste if f['material'] == W + 'throne-back-02']).reshape(-1, 3); cx = (D[:, 0].min() + D[:, 0].max()) / 2; R = np.ptp(D[:, 0]) / 2; cy = D[:, 1].max() - R; z0, z1 = D[:, 2].min(), D[:, 2].max(); l = Lumiere([f for f in reste if 'throne' in f['material']]).douce(); print('trone', cx, cy, R, z0, z1)
a = np.linspace(0, np.pi, 40); arc = lambda r, z: np.stack([cx + np.cos(a) * r, cy + np.sin(a) * r, np.full(40, z)], 1)
for r, e in ((R + .02, .13), (R * .80, .05), (R * .54, .045)): tube(W + 'fire-holder03', arc(r, z0 - .03 if e > .1 else z0 - .05), e, l, 12)
for k in range(13):
    w = np.pi * (k + .0) / 12; d = np.array([math.cos(w), math.sin(w), 0]); long = 1.45 if k % 2 == 0 else .85; L = lisse_ligne([(R - .05, .10), (R + .15, .20), (R + long * .45, .17), (R + long * .8, .07), (R + long, .006)], 5); tube(W + 'fire-holder03', np.array([cx, cy, (z0 + z1) / 2 + .1]) + d * L[:, :1], L[:, 1], l, 8, aplati=.38, haut=[0, 0, 1]); 
    boule(W + 'fire-holder03', np.array([cx, cy, z0 - .10]) + d * R * .67, .075, l, 10)
ote(arch); print('architecture', len(reste), round(time.time() - debut), 's', flush=True)
# ==== sortie ====
modele = next(f for f in F if f['tree_type'] == 'tie' and f['material'] == W + 'cliff-rock-02'); noms = sorted(B); raw = b''; total = 0
for k, m in enumerate(noms):
    p, un, c, t = (np.concatenate(x) for x in B[m]); total += len(t); print(m, len(p), len(t)); raw += struct.pack('<5I', modele['draw'], 0xffffffff, k, len(p), t.size)
    a = np.zeros(len(p), np.dtype([('v', '<f4', 8), ('c', '<u4')])); a['v'] = np.concatenate([p, un], 1); a['c'] = c; raw += a.tobytes() + t.astype('<u4').tobytes()
(G / 'palais.bin').write_bytes(raw)
json.dump({'description': 'Salle du trone remodelee', 'add': [], 'add_bin': [{'geom': 0, 'tree': modele['tree'], 'file': str(G / 'palais.bin'), 'textures': noms}], 'remove': [{**{k: f[k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group', 'stream_index')}, 'original_positions': [v['p'] for v in f['vertices']]} for f in retire]}, open(G / 'palais-patch.json', 'w'), separators=(',', ':'))
print('TOTAL', total, 'triangles, retire', len(retire), round(time.time() - t0), 's')
if '--' in sys.argv:
    L = []
    P = {m: (np.concatenate(B[m][0]), np.concatenate(B[m][3])) for m in noms}; import colorsys
    def boite(n, a, b):
        t, c = [], []
        for i, m in enumerate(noms): q = P[m][0][P[m][1]]; k = ((q.mean(1) > a) & (q.mean(1) < b)).all(1); t.append(q[k]); c.append(np.tile(colorsys.hsv_to_rgb((i * .37) % 1, .35, .85), (k.sum(), 1)))
        L.append((n, np.concatenate(t), np.concatenate(c)))
    boite('trepied', [2019.9, 244, -416], [2023.4, 250, -412]); boite('vasque', [2028.3, 249, -425.5], [2032.6, 253.4, -421]); boite('palmier', [2035.5, 243.8, -404], [2042, 251.5, -397.5]); boite('plante', [2004.5, 269, -419.5], [2010.5, 273.5, -414]); boite('liane', [2033.4, 249.5, -425.6], [2036.2, 255, -422.9]); boite('suspendue', [2039, 257, -433], [2049, 265, -423]); boite('trone', [1995, 245.8, -417.5], [2007, 254, -411]); boite('statue', [2014, 244, -409], [2033, 267.5, -393]); boite('rochers', [2040, 240.8, -430], [2052, 247, -418]); boite('colonne', [2024, 241, -430], [2038, 262, -415]); boite('mur', [1971, 240, -404], [1987, 262, -392])
    pickle.dump(L, open(G / 'apercu.pkl', 'wb'))
