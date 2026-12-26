"""Motifs sculptes du palais (dessines en vectoriel, puis relief) : R hauteur, G B pente, A dorure/incrustation."""
import numpy as np, sys
from PIL import Image
from pathlib import Path
N = 1024; R = Path(__file__).resolve().parents[1]
Y, X = np.mgrid[0:N, 0:N].astype(np.float32); U, V = (X + .5) / N, (Y + .5) / N
def trait(p, r, asp=(1, 1), rep=(1, 1)):
    """distance signee a une ligne d'epaisseur variable ; rep : le motif se repete sur les bords"""
    p = np.array(p, float); r = np.broadcast_to(np.array(r, float), len(p)); d = np.full((N, N), 9., np.float32)
    for ox in ((-1, 0, 1) if rep[0] else (0,)):
        for oy in ((-1, 0, 1) if rep[1] else (0,)):
            for a, b, ra, rb in zip(p, p[1:], r, r[1:]):
                ax, ay = (a[0] + ox) * asp[0], (a[1] + oy) * asp[1]; bx, by = (b[0] + ox) * asp[0], (b[1] + oy) * asp[1]; dx, dy = bx - ax, by - ay
                t = np.clip(((U * asp[0] - ax) * dx + (V * asp[1] - ay) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1); np.minimum(d, np.hypot(U * asp[0] - ax - t * dx, V * asp[1] - ay - t * dy) - (ra + (rb - ra) * t), out=d)
    return d
def poly(p, asp=(1, 1)):
    p = np.array(p, float) * asp; x, y = U * asp[0], V * asp[1]; d = np.full((N, N), 9., np.float32); s = np.zeros((N, N), bool)
    for a, b in zip(p, np.roll(p, -1, 0)):
        e = b - a; t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / (e @ e), 0, 1); np.minimum(d, np.hypot(x - a[0] - t * e[0], y - a[1] - t * e[1]), out=d)
        c = ((a[1] <= y) & (b[1] > y)) | ((b[1] <= y) & (a[1] > y)); s ^= c & (x < a[0] + (y - a[1]) / (b[1] - a[1] + 1e-12) * e[0])
    return np.where(s, -d, d)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
bombe = lambda d, l: np.sqrt(np.clip(1 - (1 - np.clip(-d / l, 0, 1))**2, 0, 1))        # relief arrondi, comme taille au ciseau
def lisse(p, n=16):
    p = np.array(p, float); q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); o = []
    for i in range(len(p) - 1):
        a, b, c, d = q[i:i + 4]
        for t in np.arange(n) / n: o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.array(o + [p[-1]])
def courbe(f, n=60): return [f(t) for t in np.linspace(0, 1, n)]
L = []
def volutes():                                                    # 0 : vague courante doree (bandeau des arcs)
    a = (2, 1); h = np.zeros((N, N), np.float32); g = h.copy()
    for x0 in (0., .5):
        # tige qui monte puis s'enroule
        def f(t):
            if t < .5: s = t / .5; return (x0 - .02 + .30 * s, .86 - .60 * np.sin(s * np.pi / 2) ** 1.15)
            s = (t - .5) / .5; w = -np.pi / 2 + s * 4.4 * np.pi / 2 * 1.35; rr = .235 * (1 - s) ** .8 + .03; return (x0 + .28 + np.cos(w) * rr * .5, .26 + .235 + np.sin(w) * rr)
        p = courbe(f, 70); t = np.linspace(0, 1, 70); r = np.where(t < .5, .10 - .03 * np.abs(t - .25) * 4, .075 * (1 - (t - .5) * 1.35) + .012); d = trait(p, r, a, (1, 0)); h = np.maximum(h, bombe(d, .07)); g = np.maximum(g, ss(.006, -.004, d))
    for v in (.055, .945): d = np.abs(V - v) - .032; h = np.maximum(h, bombe(d, .03) * .8); g = np.maximum(g, ss(.004, -.004, d))
    return h, g
def spirale():                                                    # 1 : spirale, creusee et incrustee
    p = []
    t = np.linspace(0, 1, 110); w = t * 2.65 * 2 * np.pi + .6; r = .030 + .325 * t**.92; p = np.stack([.49 + np.cos(w) * r, .49 + np.sin(w) * r], 1); e = np.where(t > .9, .026 * (1 - (t - .9) * 8), .026) + .010 * np.exp(-(t / .06)**2)
    d = trait(p, e, rep=(0, 0)); c = np.maximum(np.abs(U - .5), np.abs(V - .5)) - .455; h = .8 * np.ones((N, N)) - .8 * ss(.012, -.010, d) + .35 * ss(-.012, -.03, d); h = h - .6 * ss(.0, .014, c) * ss(.045, .03, c); return h, ss(.0, -.012, d)
def vagues():                                                     # 2 : vagues gravees (bord de l'estrade)
    h = .75 * np.ones((N, N)); g = np.zeros((N, N))
    for k in range(7):
        v = .13 + k * .118; y = v + .055 * np.sin(U * 2 * np.pi + k * .55) * (1 - .25 * np.cos(2 * np.pi * U)); d = np.abs(V - y) - .011 - .009 * np.sin(2 * np.pi * U + k); h = np.minimum(h, .75 - .7 * ss(.012, -.006, d)); h += .20 * np.exp(-((V - y - .035) / .02)**2) * (.5 + .5 * np.sin(2 * np.pi * U + k)); g = np.maximum(g, ss(.004, -.006, d))
    return h, g
def lance(): # 3 : fer de lance (dossiers)
    c1 = lisse([(.0, .02), (.07, .20), (.15, .42), (.20, .60), (.185, .74), (.12, .80), (.055, .77), (.02, .70)], 8); c2 = lisse([(.02, .72), (.06, .82), (.13, .99)], 8)
    f = lambda s: [(.5 + s * x, y) for x, y in [*c1, *c2, (0., .99)]]
    d = np.minimum(poly(f(1)), poly(f(-1))); o = lisse([(.0, .15), (.03, .28), (.05, .44), (.04, .60), (.0, .71)], 8); t = poly([(.5 + x, y) for x, y in o] + [(.5 - x, y) for x, y in o[::-1][1:-1]]); d = np.maximum(d, -t); return bombe(d, .06), ss(.004, -.004, d)
def flamme(): # 4 : virgule doree (plafond, dossier)
    p = lisse([(.16, .10, .012), (.30, .13, .05), (.42, .22, .085), (.46, .36, .095), (.43, .52, .075), (.36, .66, .05), (.33, .80, .026), (.40, .90, .004)], 14); d = trait(p[:, :2], np.maximum(p[:, 2], .003), rep=(0, 0)); b = np.abs(V - .035) - .028; h = np.maximum(bombe(d, .07), bombe(b, .03) * .8); return h, np.maximum(ss(.004, -.004, d), ss(.004, -.004, b))
def cadre(): # 5 : panneau encadre et nervure
    c = np.maximum(np.abs(U - .5), np.abs(V - .5)); h = .4 + .5 * bombe(np.abs(c - .40) - .035, .03) - .35 * ss(.36, .35, c) + .30 * ss(.35, .33, c) * (.5 + .5 * np.sin(U * 2 * np.pi * 14)) ** .5; return h, ss(.004, -.004, np.abs(c - .40) - .035)
def ecailles(): # 6 : ecailles en vagues qui se recouvrent (globe)
    h = np.zeros((N, N))
    for k in range(-1, 6):
        y = (k + .5) / 5 + .045 * np.abs(np.sin(np.pi * (U * 3 + k * .5))) * 1.6; t = (V - y) * 5; h = np.where(t > 0, np.clip(.25 + .75 * np.exp(-t * 1.1), 0, 1) * ss(0, .08, t), h)
    return h, np.zeros((N, N))
def dents(): # 7 : dents de scie dorees sur bandeau
    t = np.abs((U * 4) % 1 - .5) * 2; d = (V - .05 - .42 * (1 - t)) * .55; i = d; h = bombe(i, .06) * (V < .5) + (V >= .5) * .15; b = np.abs(V - .53) - .03; h = np.maximum(h, bombe(b, .03)); return h, np.maximum(ss(.004, -.004, i) * (V < .5), ss(.004, -.004, b))
def vitrail(): # 8 : vitrail : octogones et rectangles sertis de plomb (A = plomb)
    w, r, h1, h2 = .32, .18, .20, .30; z = [(w, -h1), (w, h1), (r, h2), (r, 1 - h2), (w, 1 - h1)]; S = []
    for x in (.25,):
        for k in (1, -1): S += [((x + k * a, .5 + b), (x + k * c, .5 + e)) for (a, b), (c, e) in zip(z, z[1:])]
        S += [((x - r, .5 + y), (x + r, .5 + y)) for y in (-h2, h2)]; S += [((x + .5 - r, y), (x + .5 + r, y)) for y in (-h2, h2)]
    d = np.minimum.reduce([trait(q, .0) for q in S])
    b = np.abs(d) - .0135; h = bombe(b, .0135); return h, ss(.003, -.003, b)
def dalles(): # 9 : sol du trone : grands medaillons
    d = np.abs(np.hypot(U - .5, V - .0) - .40) - .02; d = np.minimum(d, np.abs(np.hypot(U - .0, V - 1.) - .42) - .014); d = np.minimum(d, np.abs(np.hypot(U - 1., V - 1.) - .42) - .014); d = np.minimum(d, np.abs(np.hypot(U - .5, V - 1.) - .10) - .014); return .7 - .6 * ss(.008, -.006, d) + .3 * ss(-.004, -.012, d), ss(.0, -.006, d)
F = [volutes, spirale, vagues, lance, flamme, cadre, ecailles, dents, vitrail, dalles]
if __name__ == '__main__':
    out = []
    for f in F:
        h, g = f(); h = np.clip(h, 0, 1).astype(np.float32); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * N / 2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * N / 2
        out.append(np.stack([h, np.clip(gx / 60 + .5, 0, 1), np.clip(gy / 60 + .5, 0, 1), np.clip(g, 0, 1)], -1))
    A = (np.array(out) * 255 + .5).astype(np.uint8); (R / 'palais/motifs.rgba').write_bytes(A.tobytes()); print(A.shape)
    s = []
    for a in out:
        n = np.stack([-(a[..., 1] - .5) * 3, -(a[..., 2] - .5) * 3, np.ones((N, N))], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); l = np.clip(n @ np.array([-.5, -.6, .62]), 0, 1); c = np.where(a[..., 3:] > .5, [.85, .62, .28], [.33, .38, .46]) * (.25 + .9 * l[..., None]) * (.6 + .4 * a[..., :1]); s.append(c[::3, ::3])
    n = len(s[0]); I = np.concatenate([np.concatenate(s[i:i + 5], 1) for i in (0, 5)], 0); Image.fromarray((np.clip(I, 0, 1) * 255).astype(np.uint8)).save(R / 'qa/_m.png')
