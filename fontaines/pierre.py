"""Fontaines de Haven : pierre tournee et sculptee a la place des baquets a dix cotes. Meme place, meme encombrement (collisions du jeu).
  <python de Blender> fontaines/pierre.py [niveau ...]      -> fontaines/geo/<niveau>-fontaine-patch.json + textures .rgba"""
import json, sys, hashlib, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
H = Path(__file__).resolve().parent; R = H.parent; G = H / 'geo'; G.mkdir(exist_ok=True); FR3 = (R / '../../active/jak3/data/out/jak3/fr3').resolve()
# profils (rayon, hauteur au-dessus de y0), de l'exterieur vers le centre ; None = nouvelle piece
BAQUET = [(3.72, -.35), (3.84, -.02), (3.86, .12), (3.80, .20), (3.66, .25), (3.60, .31), (3.60, .42), (3.64, .62), (3.72, .82), (3.80, .99), (3.88, 1.12), (3.90, 1.18), (3.87, 1.22), (3.93, 1.27), (4.05, 1.31),
          (4.13, 1.37), (4.16, 1.45), (4.14, 1.53), (4.06, 1.59), (3.94, 1.62), (3.80, 1.62), (3.70, 1.59), (3.64, 1.53), (3.61, 1.44), (3.58, 1.30), (3.52, 1.05), (3.38, .82), (3.05, .69), (2.0, .66), (.95, .69)]
FUT = [(1.00, .60), (1.00, .84), (.94, .93), (.80, .99), (.70, 1.04), (.66, 1.12), (.70, 1.20), (.66, 1.28), (.52, 1.36), (.44, 1.48), (.41, 1.70), (.45, 2.05), (.55, 2.42), (.61, 2.75), (.58, 3.05), (.47, 3.36), (.37, 3.64),
       (.33, 3.86), (.36, 3.97), (.45, 4.02), (.47, 4.09), (.43, 4.16), (.36, 4.20), (.40, 4.28), (.62, 4.40), (.95, 4.58), (1.24, 4.82), (1.43, 5.08), (1.52, 5.28), (1.56, 5.40), (1.54, 5.47), (1.47, 5.50), (1.38, 5.46), (1.28, 5.36),
       (.95, 5.26), (.50, 5.23), (.32, 5.27), (.25, 5.36), (.21, 5.52), (.25, 5.66), (.33, 5.76), (.34, 5.87), (.27, 5.97), (.15, 6.03), (.02, 6.05)]
BAQUET_C = [(10.10, -.9), (10.16, -.05), (10.20, .16), (10.12, .28), (9.98, .36), (9.96, .50), (10.02, .85), (10.14, 1.18), (10.30, 1.46), (10.40, 1.58), (10.38, 1.64), (10.46, 1.70), (10.62, 1.76), (10.74, 1.86), (10.78, 1.98),
            (10.73, 2.09), (10.58, 2.16), (10.38, 2.19), (10.14, 2.18), (10.00, 2.13), (9.93, 2.02), (9.90, 1.80), (9.84, 1.45), (9.62, 1.18), (9.20, 1.08), (6.0, 1.06), (3.55, 1.08)]
FUT_C = [(3.62, 1.02), (3.62, 1.28), (3.50, 1.38), (3.22, 1.44), (2.95, 1.52), (2.86, 1.64), (2.80, 1.78), (2.55, 1.98), (2.28, 2.24), (2.12, 2.52), (2.04, 2.85), (1.98, 3.25), (1.90, 3.62), (1.84, 3.80), (1.88, 3.90), (1.84, 4.00), (1.62, 4.06),
         (1.34, 4.10), (1.22, 4.22), (1.17, 4.45), (1.20, 4.70), (1.34, 4.90), (1.52, 4.98), (1.58, 5.08), (1.54, 5.20), (1.46, 5.34), (1.44, 5.75), (1.50, 6.15), (1.64, 6.60), (1.92, 7.10), (2.40, 7.52), (3.05, 7.90), (3.72, 8.18), (4.20, 8.38),
         (4.42, 8.55), (4.48, 8.72), (4.42, 8.86), (4.28, 8.95), (4.10, 8.96), (3.96, 8.88), (3.80, 8.78), (3.2, 8.74), (2.35, 8.80)]
# le dome cannele d'ou jaillit l'eau (a la place d'une cloche de metal a facettes)
DOME_C = [(2.95, 8.74), (3.00, 8.92), (2.90, 9.04), (2.70, 9.10), (2.58, 9.18), (2.56, 9.40), (2.55, 9.80), (2.50, 10.30), (2.38, 10.85), (2.17, 11.45), (1.90, 12.00), (1.60, 12.45), (1.28, 12.80), (.98, 13.06), (.80, 13.18), (.78, 13.28), (.84, 13.36), (.80, 13.45), (.62, 13.50), (.02, 13.52)]
MODELES = {'b': dict(y0=4.55, eau=5.75, pieces=[(BAQUET, 24, (.31, 1.16), .085), (FUT, 12, (4.36, 5.44), .075)], fut=(FUT, 10, (1.66, 3.50), .034), nom='fontaine-quartier', tour=8, taille=(1024, 2048)),
           'c': dict(y0=4.10, eau=5.70, pieces=[(BAQUET_C, 40, (.50, 1.50), .085), (FUT_C, 16, (6.6, 8.55), .075), (DOME_C, 18, (9.2, 13.1), .11)], fut=(FUT_C, 14, (1.98, 3.62), .045), nom='fontaine-place', tour=16, taille=(1024, 2048))}
LIEUX = {'ctyslumb': [('b', 620.937, -246.729)], 'slumbset': [('b', None, None)], 'ctyslumc': [('c', 558.4, -556.4)]}


def fin(points, pas):
    """Profil lisse (Catmull-Rom), points tous les « pas » metres."""
    P = np.array(points, float); out = [P[0]]
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]; n = max(1, int(np.ceil(np.linalg.norm(c - b) / pas)))
        for k in range(1, n + 1):
            t = k / n; m0, m1 = (c - a) * .42, (d - b) * .42; out.append((2*t**3-3*t**2+1)*b + (t**3-2*t**2+t)*m0 + (-2*t**3+3*t**2)*c + (t**3-t**2)*m1)
    return np.array(out)


def godron(x, n): c = np.abs(np.cos(x * n / 2)); return np.sqrt(np.clip(c, 0, 1)) - .62      # cotes bombees, creux fins


def tourne(points, n, bande, creux, extra, cotes, pas):
    q = fin(points, pas); th = np.linspace(0, 2 * np.pi, cotes + 1); r = q[:, 0:1] * np.ones(len(th)); y = q[:, 1:2] * np.ones(len(th))
    def fenetre(b): t = np.clip((q[:, 1] - b[0]) / (b[1] - b[0]), 0, 1); return np.where((q[:, 1] > b[0]) & (q[:, 1] < b[1]), np.sin(t * np.pi) ** .5, 0)
    f = fenetre(bande); som = q[:, 0].argmax() if points[0][0] < 2 or len(points) > 40 else len(q); dehors = np.arange(len(q)) <= (som if n in (12, 16) else np.argmax(q[:, 1]))
    rel = (f * dehors)[:, None] * godron(th, n); r = r + creux * rel
    if extra: _, m, b2, c2 = extra; r = r + (c2 * fenetre(b2))[:, None] * -np.abs(np.sin(th * m / 1.)) ** .7; rel = rel - (fenetre(b2))[:, None] * np.abs(np.sin(th * m)) ** .7 * .6
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    P = np.stack([r * np.cos(th), y, r * np.sin(th)], -1)
    du = np.empty_like(P); du[:, 1:-1] = P[:, 2:] - P[:, :-2]; du[:, 0] = du[:, -1] = P[:, 1] - P[:, -2]; dv = np.gradient(P, axis=0); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    # la normale sort de la matiere : vers l'exterieur pour la paroi du dehors
    k = np.argmin(np.abs(q[:, 1] - (points[0][1] + .5))); N *= np.sign((N[k, 0] * [np.cos(th[0]), 0, np.sin(th[0])]).sum()) or 1
    return P, N, s, th, q, rel


def bruit(w, h, fx, fy, seed):
    g = np.random.default_rng(seed).random((fy, fx)); x = np.arange(w) * fx / w; y = np.arange(h) * fy / h; i, j = x.astype(int), y.astype(int); a, b = x - i, y - j; a, b = a*a*(3-2*a), (b*b*(3-2*b))[:, None]
    t = lambda q, p: g[np.ix_(q % fy, p % fx)]; return (t(j, i) * (1-a) + t(j, i+1) * a) * (1-b) + (t(j+1, i) * (1-a) + t(j+1, i+1) * a) * b


def texture(mod, morceaux):
    """v = tout le profil deplie (pieces l'une sous l'autre), u = un « tour » repete. Calcaire clair, creux sombres, coulures, mousse."""
    w, h = mod['taille']; img = np.zeros((h, w, 3)); total = sum(m[2][-1] for m in morceaux); v0 = 0
    fbm = sum(bruit(w, h, 4 * 2**k, 8 * 2**k, 11 + k) * .5**(k + 1) for k in range(6)); grain = bruit(w, h, 512, 1024, 5) * .5 + bruit(w, h, 256, 512, 6) * .5; veine = sum(bruit(w, h, 3 * 2**k, 20 * 2**k, 40 + k) * .5**(k + 1) for k in range(4))
    coul = bruit(w, h, 48, 6, 77) * .6 + bruit(w, h, 110, 10, 78) * .4
    for P, N, s, th, q, rel in morceaux:
        a, b = int(v0 / total * h), int((v0 + s[-1]) / total * h); y = np.interp(np.linspace(0, s[-1], b - a), s, q[:, 1]); ny = np.interp(np.linspace(0, s[-1], b - a), s, N[:, 0, 1])
        d2 = np.gradient(np.gradient(q, s + np.arange(len(s)) * 1e-6, axis=0), s + np.arange(len(s)) * 1e-6, axis=0); n2 = np.stack([N[:, 0, 0], N[:, 0, 1]], -1); cav = np.interp(np.linspace(0, s[-1], b - a), s, np.clip((d2 * n2).sum(-1), -8, 8))
        img[a:b] = np.array([.770, .700, .585]) * (.90 + .20 * fbm[a:b, :, None])
        img[a:b] *= (1 - .10 * (veine[a:b] > .56) * np.clip((veine[a:b] - .56) * 10, 0, 1))[..., None]
        occ = np.clip(1 - np.clip(cav, 0, 8) * .055, .55, 1) * np.clip(.80 + .20 * ny + .05, .62, 1); img[a:b] *= occ[:, None, None]                                                # creux des moulures et dessous
        ligne = mod['eau'] - mod['y0']; humide = np.exp(-((y - ligne) / .13) ** 2) + (y < ligne) * (np.interp(np.linspace(0, s[-1], b - a), s, q[:, 0]) < max(q[:, 0]) * .93) * .9; dehors = np.linspace(0, len(q) - 1, b - a) < (np.argmax(q[:, 1]) if q[0, 0] > 3.7 else 0); humide = np.where(dehors, np.clip(1 - (y - q[0, 1]) / .55, 0, 1) * .30, humide)
        m = np.clip(humide[:, None] * (.55 + .9 * (fbm[a:b] - .3)), 0, 1)[..., None]; img[a:b] = img[a:b] * (1 - m * .75) + np.array([.30, .36, .25]) * m * .75                          # mousse et pierre mouillee
        c = np.clip((coul[a:b] - .52) * 3, 0, 1) * np.clip(1 - np.abs(ny), 0, 1)[:, None]; img[a:b] *= (1 - .20 * c)[..., None]                                                       # coulures
        img[a:b] *= (1 + np.clip(-cav, 0, 8) * .018)[:, None, None]; v0 += s[-1]                                                                                                      # aretes usees plus claires
    img *= (1 + (grain - .5) * .10)[..., None]; trous = np.clip((bruit(w, h, 180, 360, 90) - .86) * 9, 0, 1); img *= (1 - .28 * trous)[..., None]
    q = np.dstack([np.clip(img, 0, 1) * 255, np.full((h, w), 255)]).astype(np.uint8); return q, total


def patch(level):
    src = R / f'remaster-build/bases/{level}.fr3'; b = src.read_bytes(); sel = {'level': level, 'with_palettes': True, 'source_fr3': {'path': str(src), 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}, 'materials': ['ctyslumc-wall', 'cityslumc-door-plate'], 'tree_types': ['tie']}
    (G / f'sel-{level}.json').write_text(json.dumps(sel)); e = G / f'export-{level}.json'
    subprocess.run([str(R / 'engine-build/bin/Release/palace_mesh_bridge.exe'), '--export-selected', str(src), str(G / f'sel-{level}.json'), str(e)], check=True, capture_output=True)
    faces = json.load(open(e))['faces']; remove, add, tex = [], [], []
    for cle, cx, cz in LIEUX[level]:
        mod = MODELES[cle]; ref = {}
        for f in faces: ref.setdefault((f['geom'], f['tree'], f['proto'], f['instance']), []).append(f)
        if cx is None:                                                 # copie du decor de cinematique : meme fontaine, trouvee par sa forme
            for k, fs in ref.items():
                P = np.array([v['p'] for f in fs if f['geom'] == 0 for v in f['vertices']])
                if len(P) and abs(np.ptp(P[:, 0]) - 8.3) < .5 and abs(np.ptp(P[:, 2]) - 8.3) < .5 and 5 < np.ptp(P[:, 1]) < 6: cx, cz = (P[:, 0].min() + P[:, 0].max()) / 2, (P[:, 2].min() + P[:, 2].max()) / 2; mod = {**mod, 'y0': P[:, 1].min()}; print('trouvee', level, cx, cz, P[:, 1].min(), P[:, 1].max())
            if cx is None: print('pas de fontaine', level); return
        rayon = max(p[0] for p in mod['pieces'][0][0]) + .4; vus = []
        for k, fs in ref.items():
            P = np.array([v['p'] for f in fs for v in f['vertices']]); d = np.hypot(P[:, 0] - cx, P[:, 2] - cz)
            if d.max() < rayon + 3 and P[:, 1].min() > mod['y0'] - 2:       # la bordure de la pelouse (au-dela du bassin) reste celle du jeu
                vus += [f for f in fs if f['material'] in ('ctyslumc-wall', 'cityslumc-door-plate') and max(np.hypot(v['p'][0] - cx, v['p'][2] - cz) for v in f['vertices']) < rayon]
        assert vus, level; morceaux = [tourne(p, n, bd, cr, mod['fut'] if i else None, 96 if cle == 'b' else 160, .07 if cle == 'b' else .12) for i, (p, n, bd, cr) in enumerate(mod['pieces'])]
        q, total = texture(mod, morceaux); nom = f"remaster-{mod['nom']}"; q.tofile(H / f'{nom}.rgba'); Image.fromarray(q[..., :3]).save(H / f'{nom}.png'); tex.append({'name': nom, 'page': 'remaster-fontaines', 'width': q.shape[1], 'height': q.shape[0], 'rgba_file': str(H / f'{nom}.rgba')})
        remove += [{**{k: f[k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group', 'stream_index')}, 'original_positions': [v['p'] for v in f['vertices']]} for f in vus]
        for geom in sorted({f['geom'] for f in vus}):
            fs = [f for f in vus if f['geom'] == geom]; O, C, ON = [], [], []
            for f in fs:
                p = np.array([v['p'] for v in f['vertices']]); n = np.cross(p[1] - p[0], p[2] - p[0]); n /= max(np.linalg.norm(n), 1e-9); m = p.mean(0) - [cx, 0, cz]; r0 = np.hypot(m[0], m[2]); n *= 1 if (n[0] * m[0] + n[2] * m[2]) + n[1] * .5 > 0 else -1
                for v in f['vertices']: O.append(v['p']); C.append(v['color']); ON.append(n)
            O, ON, C = np.array(O), np.array(ON), np.array(C); base = {k: fs[0][k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group')}; v0 = 0; sx, sy = [(1, 1), (1, 2), (2, 3), (4, 5)][min(geom, 3)]
            rr = np.hypot(O[:, 0] - cx, O[:, 2] - cz); haut = ON[:, 1] > .6; rmax = max(p[0] for p in mod['pieces'][0][0])
            def couronne(r0, r1, y0, y1):          # lumiere du jeu relevee sur le dessus d'un rebord, tout autour ; suivie en continu
                k = np.flatnonzero(haut & (rr >= r0) & (rr <= r1) & (O[:, 1] >= y0) & (O[:, 1] <= y1)); a = np.arctan2(O[k, 2] - cz, O[k, 0] - cx) % (2 * np.pi); o = np.argsort(a); a, k = a[o], C[k[o]]; g = np.r_[True, np.diff(a) > .05]; return a[g], k[g]
            bord = couronne(rmax * .84, rmax * 1.1, mod['y0'] + max(p[1] for p in mod['pieces'][0][0]) - .35, mod['y0'] + 3); yv = mod['y0'] + max(p[1] for p in mod['pieces'][1][0] if p[0] > .6); vasque = couronne(.3, rmax * .6, yv - .7, yv + .7)
            if len(vasque[0]) < 3: vasque = bord
            # les 8 couleurs d'un sommet sont des groupes d'eclairage (0 = ciel, 2 et 3 = soleil), pas des heures : garder le mieux expose
            pal = {v['color']: np.array(v['pal'], float).reshape(8, 3).mean(1) for f in fs for v in f['vertices']}; clairs = sorted(pal, key=lambda c: -(pal[c][0] + pal[c][2] + pal[c][3]))[:3]
            print(geom, clairs, (sum(pal[q] for q in clairs) / 3).round())
            for n_, (P, N, s, th, qf, rel) in enumerate(morceaux):
                W = P + [cx, mod['y0'], cz]; I = list(range(0, len(s), sy)); I += [len(s) - 1] * (I[-1] != len(s) - 1); J = list(range(0, len(th), sx)); V = {}; ca, ck = vasque if n_ else bord; assert len(ca) >= 3, (level, geom, len(ca))
                k3 = clairs; w3 = [.3334, .3333, .3333]      # une seule lumiere du jeu pour toute la pierre : pas de moitie orange ni de ligne sombre
                for j in J:
                    for i in I: V[i, j] = {'p': [round(float(x), 4) for x in W[i, j]], 'uv': [round(float(th[j] / (2 * np.pi) * mod['tour']), 5), round(float((v0 + s[i]) / total), 6)], 'normal': [round(float(x), 4) for x in N[i, j]], 'color_indices': k3, 'color_weights': w3}
                for a, b_ in zip(I, I[1:]):
                    for c, d in zip(J, J[1:]): add += [{**base, 'texture': nom, 'vertices': [V[a, c], V[b_, c], V[b_, d]]}, {**base, 'texture': nom, 'vertices': [V[a, c], V[b_, d], V[a, d]]}]
                v0 += s[-1]
    out = G / f'{level}-fontaine-patch.json'; json.dump({'description': 'Fontaines de Haven en pierre sculptee', 'new_textures': tex, 'remove': remove, 'add': add}, open(out, 'w'), separators=(',', ':')); print(out.name, len(remove), '->', len(add), 'triangles'); e.unlink()


for l in sys.argv[1:] or LIEUX: patch(l)
