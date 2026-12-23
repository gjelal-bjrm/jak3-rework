"""Petit atelier de modelisation (numpy) : poutres, plaques, toles ondulees, boulons, cerclages. Unites : metres."""
import numpy as np
TILE = {'timber': (4., 1.), 'tin': (3., 3.), 'plate': (3., 3.), 'rust': (3., 3.), 'deck': (1.6, 1.6), 'iron': (2., 2.), 'hull': (20., 20.), 'girder': (13., 13.), 'rope': (.12, .12)}
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)


class Piece:
    """Sommets (position, uv, normale) et triangles ranges par matiere."""
    def __init__(s, seed=0): s.parts = {}; s.rng = np.random.default_rng(seed)
    def add(s, mat, P, U, N, T):
        q = s.parts.setdefault(mat, [[], [], [], [], 0]); P = np.asarray(P, float).reshape(-1, 3)
        q[0].append(P); q[1].append(np.asarray(U, float).reshape(-1, 2) / TILE[mat]); q[2].append(np.asarray(N, float).reshape(-1, 3)); q[3].append(np.asarray(T, int).reshape(-1, 3) + q[4]); q[4] += len(P)
    def quad(s, mat, a, b, c, d, uv, n):
        """a b c d dans le sens direct vu de l'exterieur."""
        s.add(mat, [a, b, c, d], uv, [n] * 4, [[0, 1, 2], [0, 2, 3]])
    def poly(s, mat, pts, uv, n):
        k = len(pts); s.add(mat, pts, uv, [n] * k, [[0, i, i + 1] for i in range(1, k - 1)])
    def arrays(s): return {m: (np.concatenate(q[0]), np.concatenate(q[1]), np.concatenate(q[2]), np.concatenate(q[3])) for m, q in s.parts.items()}
    def triangles(s): return sum(sum(len(t) for t in q[3]) for q in s.parts.values())

    # ---- poutre a aretes chanfreinees de a vers b ; w selon « side », h selon l'autre axe
    def beam(s, a, b, w, h, side=(1, 0, 0), ch=.05, mat='timber', taper=1., rings=1, rough=.0, caps=True):
        a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); d = (b - a) / L
        x = np.asarray(side, float); x = unit(x - d * (x @ d)); y = np.cross(d, x)
        o = np.array([[w / 2 - ch, -h / 2], [w / 2, -h / 2 + ch], [w / 2, h / 2 - ch], [w / 2 - ch, h / 2], [-w / 2 + ch, h / 2], [-w / 2, h / 2 - ch], [-w / 2, -h / 2 + ch], [-w / 2 + ch, -h / 2]])
        u0, v0 = s.rng.random(2) * TILE[mat]; along = np.linspace(0, 1, rings + 1); R = []
        for i, t in enumerate(along):
            k = 1 + (taper - 1) * t; j = s.rng.normal(0, rough, 2) if 0 < i < rings else np.zeros(2); R.append(a + d * (L * t) + (o[:, :1] * k + j[0]) * x + (o[:, 1:] * k + j[1]) * y)
        per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(o, -1, 0) - o, axis=1))]); wood = mat == 'timber'
        for i in range(rings):
            for j in range(8):
                k = (j + 1) % 8; p = [R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]]; n = unit(np.cross(p[1] - p[0], p[3] - p[0]))
                A = [(L * along[i], per[j]), (L * along[i], per[j + 1]), (L * along[i + 1], per[j + 1]), (L * along[i + 1], per[j])]
                if not wood: A = [(v, u) for u, v in A]
                s.quad(mat, *p, [(u + u0, v + v0) for u, v in A], n)
        if caps:
            for r, n, inv in ((R[0], -d, 1), (R[-1], d, 0)):
                c = r.mean(0); q = c + (r - c) * .90; q = q + n * min(ch, .04)                                    # bout legerement bombe
                for j in range(8):
                    k = (j + 1) % 8; p = [r[j], r[k], q[k], q[j]] if not inv else [r[k], r[j], q[j], q[k]]; m = unit(np.cross(p[1] - p[0], p[3] - p[0])); s.quad(mat, *p, [(u0 + (z - c) @ x * .3, v0 + (z - c) @ y) for z in p], m)
                z = q[::-1] if inv else q; s.poly(mat, z, [(u0 + (p - c) @ x * .3, v0 + (p - c) @ y) for p in z], n)

    def band(s, a, b, t, w, h, width=.14, th=.025, side=(1, 0, 0), ch=.05, mat='iron', bolts=0):
        """Cerclage de fer autour d'une poutre, a la fraction t de sa longueur."""
        a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); c = a + (b - a) * t
        s.beam(c - d * width / 2, c + d * width / 2, w + 2 * th, h + 2 * th, side, ch, mat)
        x = unit(np.asarray(side, float) - d * (np.asarray(side, float) @ d)); y = np.cross(d, x)
        for q in range(bolts): n = (y, -y, x, -x)[q]; s.bolt(c + n * ((h if q < 2 else w) / 2 + th), n, .045)

    def bolt(s, c, n, r=.05, h=.6, mat='iron'):
        n = unit(n); x = unit(np.cross(n, (.3, .9, .2) if abs(n[1]) < .9 else (1, 0, 0))); y = np.cross(n, x); c = np.asarray(c, float); a = np.arange(6) * np.pi / 3; D = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y
        P = np.concatenate([c + D * r, c + D * r * .7 + n * r * h * .75, [c + n * r * h]]); N = np.concatenate([D * .9 + n * .4, D * .5 + n * .85, [n]]); N /= np.linalg.norm(N, axis=1, keepdims=True)
        T = [q for i in range(6) for q in ([i, (i + 1) % 6, 6 + (i + 1) % 6], [i, 6 + (i + 1) % 6, 6 + i], [6 + i, 6 + (i + 1) % 6, 12])]
        s.add(mat, P, (P - c) @ np.stack([x, y], 1) + s.rng.random(2) * 2, N, T)

    def plate(s, o, x, y, pts, th=.06, bev=.02, mat='plate', back=True, rivets=0, inset=.09, rr=.032, rmat='iron', uv0=None, sag=None):
        """Plaque : contour convexe pts (x, y) direct, dans le repere o, x, y ; epaisseur th vers x^y ; bord biseaute."""
        x, y = unit(x), unit(y); n = np.cross(x, y); o = np.asarray(o, float); pts = np.asarray(pts, float); k = len(pts); c = pts.mean(0)
        e = np.roll(pts, -1, 0) - pts; e /= np.linalg.norm(e, axis=1, keepdims=True); nn = np.stack([e[:, 1], -e[:, 0]], 1); pr = np.roll(nn, 1, 0)
        off = (nn + pr) / (1 + (nn * pr).sum(1, keepdims=True)); ins = pts - off * bev
        W = lambda q, z: o + q[:, :1] * x + q[:, 1:] * y + z * n
        u0 = s.rng.random(2) * TILE[mat] if uv0 is None else np.asarray(uv0); A, B, C = W(ins, th), W(pts, th - bev), W(pts, 0.)
        s.poly(mat, A, ins + u0, n)
        for i in range(k):
            j = (i + 1) % k; on = nn[i, 0] * x + nn[i, 1] * y; u = [pts[i] + u0, pts[j] + u0]
            s.quad(mat, B[i], B[j], A[j], A[i], [u[0], u[1], ins[j] + u0, ins[i] + u0], unit(on + n)); s.quad(mat, C[i], C[j], B[j], B[i], [u[0] + off[i] * th, u[1] + off[j] * th, u[1], u[0]], on)
        if back: s.poly(mat, C[::-1], (pts + u0)[::-1], -n)
        if rivets:
            q = pts - off * inset
            for i in range(k):
                j = (i + 1) % k; m = max(1, int(round(np.linalg.norm(q[j] - q[i]) / rivets)))
                for t in np.arange(m) / m: s.bolt(W((q[i] + (q[j] - q[i]) * t)[None], th)[0], n, rr, .7, rmat)

    def sheet(s, o, x, y, w, h, wave=.34, amp=.055, mat='tin', seg=6, rows=1, bow=0., cut=None, th=.02):
        """Tole ondulee (ondes verticales, vraie geometrie) ; bow : fleche (m) ; cut(u) : hauteur basse et haute selon x."""
        x, y = unit(x), unit(y); n = np.cross(x, y); o = np.asarray(o, float); m = max(2, int(round(w / wave))) * seg; u = np.linspace(0, w, m + 1); a = 2 * np.pi * u / wave
        z = np.sin(a) * amp; dz = np.cos(a) * amp * 2 * np.pi / wave; lo = np.zeros(m + 1); hi = np.full(m + 1, float(h))
        if cut is not None: lo, hi = cut(u)
        T = np.linspace(0, 1, rows + 1); u0 = s.rng.random(2) * 3; P, N, U = [], [], []
        for t in T:
            v = lo + (hi - lo) * t; b = bow * (1 - (2 * u / w - 1) ** 2); db = -bow * 4 * (2 * u / w - 1) / w
            P.append(o + u[:, None] * x + v[:, None] * y + (z + b)[:, None] * n); N.append(n[None] - (dz + db)[:, None] * x); U.append(np.stack([u * 1.15, -v], 1) + u0)
        P, N, U = map(np.concatenate, (P, N, U)); N /= np.linalg.norm(N, axis=1, keepdims=True); W = m + 1
        F = [q for r in range(rows) for i in range(m) for q in ([r * W + i, r * W + i + 1, (r + 1) * W + i + 1], [r * W + i, (r + 1) * W + i + 1, (r + 1) * W + i])]
        s.add(mat, P + N * th / 2, U, N, F); s.add(mat, P - N * th / 2, U, -N, np.array(F)[:, ::-1])
        for r, sg in ((0, -1), (rows, 1)):                                                                            # tranche visible
            i = np.arange(W) + r * W; Q = np.concatenate([P[i] + N[i] * th / 2, P[i] - N[i] * th / 2]); E = [q for j in range(m) for q in ([j, W + j, W + j + 1], [j, W + j + 1, j + 1])]
            s.add('rust', Q, np.concatenate([U[i], U[i] + .02]), [y * sg] * (2 * W), np.array(E) if sg < 0 else np.array(E)[:, ::-1])

    def lathe(s, c, axis, prof, n=16, mat='iron', side=(1, 0, 0), square=0.):
        """Piece tournee : prof = [(rayon, hauteur)...] ; facettes adoucies autour, aretes nettes entre les moulures."""
        ax = unit(axis); x = np.asarray(side, float); x = unit(x - ax * (x @ ax)); y = np.cross(ax, x); c = np.asarray(c, float); a = np.arange(n + 1) * 2 * np.pi / n + np.pi / n
        D = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y; u0 = s.rng.random(2) * TILE[mat]; run = 0.; wood = mat == 'timber'
        for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
            ln = np.hypot(r1 - r0, h1 - h0); nr, nh = (h1 - h0) / ln, -(r1 - r0) / ln; P = np.concatenate([c + ax * h0 + D * r0, c + ax * h1 + D * r1]); N = np.tile(D * nr + ax * nh, (2, 1)); arc = a * max(r0, r1)
            arc = arc * (np.ceil(max(arc[-1] - arc[0], .01) / TILE[mat][1 if wood else 0]) * TILE[mat][1 if wood else 0] / max(arc[-1] - arc[0], 1e-3)) if max(r0, r1) > .3 else arc
            U = np.concatenate([np.stack([np.full(n + 1, run), arc], 1), np.stack([np.full(n + 1, run + ln), arc], 1)]); U = U if wood else U[:, ::-1]
            s.add(mat, P, U + u0, N, [q for i in range(n) for q in ([i, i + 1, n + 2 + i], [i, n + 2 + i, n + 1 + i])]); run += ln

    def horn(s, pts, radii, n=10, mat='iron'):
        """Tube lisse le long de points (cornes, dents)."""
        pts = np.asarray(pts, float); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); x = unit(np.cross(t[0], (.31, .2, .93))); u0 = s.rng.random(2) * 2; P, N, U = [], [], []; run = 0.
        a = np.arange(n + 1) * 2 * np.pi / n
        for i, (p, r) in enumerate(zip(pts, radii)):
            x = unit(x - t[i] * (x @ t[i])); y = np.cross(t[i], x); D = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y; run += np.linalg.norm(p - pts[i - 1]) if i else 0
            P.append(p + D * r); N.append(D); U.append(np.stack([np.full(n + 1, run), a / 6.283], 1) if mat == 'timber' else np.stack([a / 6.283 * 2, np.full(n + 1, run)], 1))
        W = n + 1; F = [q for r in range(len(pts) - 1) for i in range(n) for q in ([r * W + i, r * W + i + 1, (r + 1) * W + i + 1], [r * W + i, (r + 1) * W + i + 1, (r + 1) * W + i])]
        s.add(mat, np.concatenate(P), np.concatenate(U) + u0, np.concatenate(N), F)

    def lashing(s, a, b, t, w, h, turns=4, r=.045, side=(1, 0, 0)):
        """Cordage : tours serres autour d'un faisceau de poutres."""
        a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); x = unit(np.asarray(side, float) - d * (np.asarray(side, float) @ d)); y = np.cross(d, x); n = 10
        for k in range(turns):
            c = a + (b - a) * t + d * (k - turns / 2) * r * 1.85; an = np.arange(n + 1) * 2 * np.pi / n; q = lambda v: np.sign(v) * np.abs(v) ** .6
            pts = c + (q(np.cos(an)) * w / 2)[:, None] * x + (q(np.sin(an)) * h / 2)[:, None] * y; P, N, U = [], [], []
            for i, p in enumerate(pts):
                o = unit(p - c); al = np.arange(5) * np.pi / 2; D = np.cos(al)[:, None] * o + np.sin(al)[:, None] * d; P.append(p + D * r); N.append(D); U.append(np.stack([np.full(5, i / n * (w + h) * 2), al / 6.283 * .12], 1))
            s.add('rope', np.concatenate(P), np.concatenate(U), np.concatenate(N), [z for i in range(n) for j in range(4) for z in ([i * 5 + j, (i + 1) * 5 + j + 1, i * 5 + j + 1], [i * 5 + j, (i + 1) * 5 + j, (i + 1) * 5 + j + 1])])
