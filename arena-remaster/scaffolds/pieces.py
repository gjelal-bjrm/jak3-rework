"""Les pieces de l'echafaudage redessinees, dans le repere propre de chaque prototype d'origine (memes appuis, memes
encombrements : ni les collisions ni les raccords ne changent). python pieces.py -> nouvelles.npz (apercu)."""
from pathlib import Path
import numpy as np
from kit import Piece
X, Y, Z = np.eye(3)
rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def p0():                                  # plancher 4,1 x 4,1 m : tole striee dans un cadre, solives dessous
    s = Piece(10); x0, x1, z0, z1, top = -4.08, .02, -3.99, .005, .2344; f = .17
    s.plate((x0, top - .05, z1), X, -Z, rect(f, f, x1 - x0 - f, z1 - z0 - f), .035, .01, 'deck', uv0=(0, 0))
    for a, b in (((x0, z0), (x1, z0)), ((x0, z1), (x1, z1))): s.beam((a[0], .0, a[1] + (f / 2 if a[1] < -2 else -f / 2)), (b[0], .0, b[1] + (f / 2 if a[1] < -2 else -f / 2)), .4688, f, Y, .018, 'iron', caps=False)
    for x in (x0 + f / 2, x1 - f / 2): s.beam((x, .0, z0 + f), (x, .0, z1 - f), .4680, f, Y, .018, 'iron', caps=False)
    for x in (-2.75, -1.35): s.beam((x, .06, z0 + f), (x, .06, z1 - f), .20, .16, X, .02, 'timber', caps=False)
    for x in (x0 + .09, x1 - .09):
        for z in (z0 + .09, -2., z1 - .09): s.bolt((x, top, z), Y, .05)
    return s


def timber_post(s, a, b, w, h, side=X, bands=(.06, .94), rings=3, taper=.95, bolts=2):
    s.beam(a, b, w, h, side, min(w, h) * .13, 'timber', taper, rings, .010)
    for t in bands: s.band(a, b, t, w * (1 + (taper - 1) * t), h * (1 + (taper - 1) * t), .16, .022, side, min(w, h) * .13, 'iron', bolts)


def p1(): s = Piece(11); timber_post(s, (0, 0, 0), (0, 7.98, 0), .60, .42, bands=(.045, .955)); return s
def p2(): s = Piece(12); timber_post(s, (-.04, 0, .03), (-.04, 3.98, .03), .90, .66, bands=(.07, .93), taper=.97); return s


def p3():                                  # paroi de recuperation 8,6 x 8,9 m : poteaux, traverses, toles posees par rangs
    s = Piece(13); L, R, B, T = -4.32, 4.18, -4.38, 4.42
    for x in (L + .22, -.07, R - .22): s.beam((x, B, .12), (x, T, .12), .40, .36, X, .05, 'timber', .97, 2, .008)
    for y in (B + .85, -1.55, 1.35, T - .55): s.beam((L, y, .40), (R, y, .40), .30, .22, Y, .035, 'timber', 1., 2, .006)
    w = R - L; zf = .53
    # rang du bas : grandes plaques ; milieu : tole ondulee et plaques ; haut : tole ondulee ; toles legerement decalees
    def cell(x0, x1, y0, y1, m, tilt, z):
        W, h = x1 - x0, y1 - y0; c = ((x0 + x1) / 2, (y0 + y1) / 2); a = np.radians(tilt); ux, uy = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
        if m == 'tin': s.sheet(np.array([c[0], c[1], z + .06]) - ux * W / 2 - uy * h / 2, ux, uy, W, h, .36, .05, 'tin', 4)
        else:
            k = .16; pts = [(-W / 2, -h / 2), (W / 2 - k, -h / 2), (W / 2, -h / 2 + k), (W / 2, h / 2), (-W / 2 + k * .7, h / 2), (-W / 2, h / 2 - k * .7)]
            s.plate((c[0], c[1], z), ux, uy, pts, .05, .014, m, rivets=.62)
    # quatre travees de largeurs inegales, joints decales, du haut vers le bas (chaque tole recouvre celle du dessous)
    for i, (x0, x1, cells) in enumerate((
            (L, L + 2.45, ((4.32, .70, 'tin', .5), (.95, -1.55, 'plate', -.8), (-1.30, -4.28, 'rust', .5))),
            (L + 2.30, L + 4.35, ((4.38, 2.15, 'rust', -.9), (2.40, -2.35, 'tin', .3), (-2.10, -4.32, 'plate', .7))),
            (L + 4.20, L + 6.75, ((4.30, -.35, 'plate', .4), (-.10, -2.05, 'rust', -1.0), (-1.80, -4.28, 'tin', -.3))),
            (L + 6.60, R, ((4.36, 1.75, 'tin', -.4), (2.0, -.95, 'rust', .7), (-.70, -4.30, 'plate', -.4))))):
        for j, (hi, lo, m, tilt) in enumerate(cells): cell(x0, x1, lo, hi, m, tilt, zf + .03 * (i % 2) + .085 * j)
    # contre-face : le dos se voit aussi
    for i, (x0, x1, cells) in enumerate(((L + .03, L + 2.9, ((T - .15, .4, 'plate'), (.6, B + .2, 'tin'))), (L + 2.8, L + 5.4, ((T - .1, 1.9, 'tin'), (2.1, -2.0, 'plate'), (-1.8, B + .15, 'rust'))), (L + 5.3, R - .03, ((T - .2, -1.2, 'tin'), (-1.0, B + .2, 'plate'))))):
        for j, (hi, lo, m) in enumerate(cells):
            z = -.10 - .02 * (i % 2) - .055 * j
            if m == 'tin': s.sheet((x1, lo, z - .05), -X, Y, x1 - x0, hi - lo, .36, .045, 'tin', 4)
            else: s.plate((x1, lo, z), -X, Y, rect(0, 0, x1 - x0, hi - lo), .045, .014, m, back=False, rivets=1.1)
    return s


def p4():                                  # pied metallique tourne
    s = Piece(14); q = 2 ** .5
    s.lathe((0, 0, 0), Y, [(.50, -.015), (.50, .16), (.44, .22), (.34, .50), (.25, .74), (.25, .80), (.30, .84), (.30, .94), (.235, .98), (.205, 1.6), (.215, 2.25), (.29, 2.30), (.29, 2.42), (.24, 2.47), (.30, 2.75), (.47, 3.16), (.50, 3.18), (.50, 3.31), (.44, 3.312), (.30, 2.95), (0., 2.95)], 14, 'iron')
    for a in range(6): t = a * np.pi / 3; d = np.array([np.cos(t), 0, np.sin(t)]); s.bolt(d * .295 + Y * .89, d, .035); s.bolt(d * .28 + Y * 2.36, d, .035)
    return s


def p5():                                  # garde-corps 11 x 5,3 m : trois toles ondulees sur cadre, legerement cintre
    s = Piece(15); z0, z1, y0, y1 = -5.52, 5.52, -.13, 5.30; cx = lambda z: .05 + .36 * (1 - (z / 5.53) ** 2)
    knots = [z0, -1.84, 1.84, z1]
    for a, b in zip(knots, knots[1:]):
        for y in (y0 + .24, 2.6, y1 - .16): s.beam((cx(a) - .13, y, a), (cx(b) - .13, y, b), .24 if y > 5 else .20, .18, Y, .03, 'timber', caps=(a == z0 or b == z1))
    for z in knots: zz = np.clip(z, z0 + .16, z1 - .16); s.beam((cx(zz) - .10, y0, zz), (cx(zz) - .10, y1 - .02, zz), .30, .26, Z, .04, 'timber', 1., 1)
    rng = np.random.default_rng(5)
    for i, (a, b) in enumerate(zip(knots, knots[1:])):
        A, B = np.array([cx(a) + .085 + .02 * i, 0, a]), np.array([cx(b) + .085 + .02 * i, 0, b]); d = B - A; L = np.linalg.norm(d); d /= L; e = .10 if i < 2 else 0.
        lo, hi = y0 + .02 + rng.uniform(0, .10), y1 - .10 - rng.uniform(0, .12)
        s.sheet(B + d * e, -d, Y, L + e, 1., .36, .055, 'tin', 4, 1, 0., cut=lambda u, lo=lo, hi=hi: (np.full(len(u), lo), np.full(len(u), hi)))
        n = np.cross(-d, Y)
        for y in (y0 + .24, 2.6, y1 - .26):
            for t in (.08, .36, .64, .92): s.bolt(A + d * L * t + Y * y + n * .06, n, .05)
    return s


def p6():                                  # palier 1,8 x 2,4 m
    s = Piece(16); s.plate((-.96, .0, .04), X, -Z, rect(0, 0, 1.81, 2.42), .245, .03, 'plate', rivets=.55, inset=.12); s.beam((-.05, -.06, -2.3), (-.05, -.06, -.05), .5, .12, X, .02, 'timber'); return s


def p7():                                  # passerelle 2,7 x 5,3 m : madriers jointifs, deux longerons, cornieres
    s = Piece(17); z0, z1, x0, x1 = -5.19, .08, -1.40, 1.26; n = 11; st = (z1 - z0) / n
    for i in range(n):
        z = z0 + st * (i + .5); j = s.rng.uniform(-.05, .05, 2); s.beam((x0 + .03 + abs(j[0]), .20, z), (x1 - .03 - abs(j[1]), .20, z), .19, st - .028, Y, .022, 'timber')
        for x in (x0 + .42, x1 - .42): s.bolt((x, .295, z), Y, .035)
    for x in (x0 + .42, x1 - .42): s.beam((x, .0, z0 + .05), (x, .0, z1 - .05), .22, .21, X, .03, 'timber')
    return s


def p8():                                  # faisceau de trois poteaux liés par des cordages
    s = Piece(18); a = [((.18, -.05, -.02), (-1.24, 10.05, -.50), .74, .50), ((.02, -.05, -.40), (.02, 8.45, -.52), .52, .46), ((.36, -.05, -.10), (.34, 6.25, -.18), .42, .52)]
    a[0] = ((-.18, -.05, -.18), (-1.24, 10.05, -.48), .70, .46); a[1] = ((.18, -.05, -.50), (.16, 8.45, -.50), .50, .44); a[2] = ((.30, -.05, .00), (.30, 6.25, -.06), .46, .40)
    for p, q, w, h in a: s.beam(p, q, w, h, X, .07, 'timber', .93, 4, .012); s.band(p, q, .965, w * .93, h * .93, .14, .02, X, .07)
    for t, c, w, h in ((.10, (.02, -.25), 1.30, .98), (.36, (-.10, -.27), 1.42, .98), (.57, (-.20, -.28), 1.52, .96)):
        s.lashing((c[0], 0, c[1]), (c[0], 10, c[1]), t, w, h, 5, .05)
    return s


def p10():                                 # croix de contreventement : deux diagonales, un poincon, un gousset boulonne
    s = Piece(19); c = np.array([-.10, .16, .05])
    s.beam((.55, -3.35, -7.95), (-.10, 3.25, 7.35), .46, .42, X, .06, 'timber', 1., 5, .010); s.beam((-.62, -3.42, 7.20), (.05, 3.10, -8.30), .46, .42, X, .06, 'timber', 1., 5, .010)
    s.beam((-.60, .0, -.05), (-.66, 9.25, -.02), .48, .44, X, .06, 'timber', .94, 4, .010); s.band((-.60, 0, -.05), (-.66, 9.25, -.02), .97, .46, .42, .16, .02, X, .06)
    o = [(np.cos(a) * r, np.sin(a) * r * .72) for a, r in zip(np.arange(8) * np.pi / 4 + .39, [.92] * 8)]
    s.plate((.36, .05, -.15), -Z, Y, o, .05, .015, 'plate', rivets=.45, inset=.14, rr=.045); s.plate((-.92, .05, -.15), Z, Y, o, .05, .015, 'plate', rivets=.45, inset=.14, rr=.045)
    for a, b in (((.55, -3.35, -7.95), (-.10, 3.25, 7.35)), ((-.62, -3.42, 7.20), (.05, 3.10, -8.30))):
        for t in (.03, .97): s.band(a, b, t, .46, .42, .16, .02, X, .06, 'iron', 2)
    return s


def p11():                                 # dent recourbee : corne de fer dans une douille
    s = Piece(20); t = np.linspace(0, 1, 9); P = np.stack([.24 + .14 * t ** 2.2 - .10 * np.sin(np.pi * t), -.02 + 2.09 * t, .17 + .0 * t], 1); r = np.array([.165, .165, .160, .150, .135, .115, .088, .055, .012]); s.horn(P, r, 10, 'rust')
    s.lathe((.235, -.03, .17), Y, [(.24, 0), (.24, .10), (.20, .14), (.20, .30), (.225, .33), (.225, .40), (.17, .43)], 12, 'iron'); return s


def p12():                                 # plaque-bouclier : contour d'origine, cadre riveté et plaque centrale
    s = Piece(21); z = np.load(Path(__file__).with_name('pieces.npz')); P = np.unique(np.round(z['p12'], 3), axis=0); q = P[P[:, 2] > np.median(P[:, 2])][:, :2] if len(P[P[:, 2] > np.median(P[:, 2])]) >= 3 else P[:, :2]
    c = P[:, :2].mean(0); pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): m = P[np.argmax((P[:, 0] - c[0]) * sx + (P[:, 1] - c[1]) * sy)]; pts.append(m[:2])
    pts = np.array(pts); s.plate((0, 0, -.16), X, Y, pts, .20, .035, 'plate', rivets=.42, inset=.13, rr=.04); ci = pts.mean(0); s.plate((0, 0, .035), X, Y, ci + (pts - ci) * .66, .06, .025, 'rust', back=False); s.plate((0, 0, -.155), -X, Y, (pts * [-1, 1])[::-1], .02, .006, 'rust', back=False); return s


def p13():                                 # grande pile 23 m : faisceau de madriers cercle de fer, dans une gaine de plaques
    s = Piece(22); c0, c1 = np.array([.0, 6.3, -.05]), np.array([.05, 29.3, .05]); ax = c1 - c0
    for k in range(6):
        a = k * np.pi / 3 + .26; d = np.array([np.cos(a), 0, np.sin(a)]); tg = np.array([-np.sin(a), 0, np.cos(a)]); H = 29.3 - [0, .9, .3, 1.5, .5, 1.1][k]
        s.beam(np.array([0, 15.5, 0]) + d * .86, np.array([.05, H, .05]) + d * .62, .92, .74, tg, .11, 'timber', .86, 4, .015)
    s.lathe((0, 15.5, 0), Y, [(.75, 0), (.55, 13.2), (0, 13.2)], 8, 'timber')
    for y, r in ((18.4, 1.33), (21.6, 1.24), (24.8, 1.15), (27.4, 1.07)): s.lathe((.02, y, .02), Y, [(r - .1, 0), (r, .02), (r, .30), (r - .1, .32)], 18, 'iron'); [s.bolt((.02 + np.cos(a) * r, y + .16, .02 + np.sin(a) * r), (np.cos(a), 0, np.sin(a)), .06) for a in np.arange(6) * np.pi / 3]
    # gaine : huit pans, trois etages de plaques qui se recouvrent, evasee vers le bas
    lev = [(6.3, 2.95), (9.6, 2.45), (12.9, 1.98), (16.3, 1.52)]
    for i, ((y0, r0), (y1, r1)) in enumerate(zip(lev, lev[1:])):
        for k in range(8):
            a0, a1 = (k - .5) * np.pi / 4, (k + .5) * np.pi / 4; r0b, r1b = r0 + .05 * (2 - i), r1 + .05 * (2 - i); e = lambda a, r, y: np.array([np.cos(a) * r, y, np.sin(a) * r]); A, B, C, D = e(a1, r0b, y0), e(a0, r0b, y0), e(a0, r1b, y1 + .25), e(a1, r1b, y1 + .25)
            u = (B - A) / np.linalg.norm(B - A); m = (C + D) / 2 - (A + B) / 2; hh = np.linalg.norm(m); m /= hh; wb, wt = np.linalg.norm(B - A) / 2 + .02, np.linalg.norm(C - D) / 2 + .02
            s.plate((A + B) / 2, u, m, [(-wb, 0), (wb, 0), (wt, hh), (-wt, hh)], .06, .018, ['plate', 'plate', 'rust', 'plate', 'iron', 'plate', 'rust', 'plate'][(k + i * 3) % 8], back=False, rivets=1.5, inset=.15, rr=.06)
    s.lathe((0, 16.25, 0), Y, [(1.62, 0), (1.72, .05), (1.72, .42), (1.55, .50), (1.0, .50)], 16, 'iron'); s.lathe((0, 6.32, 0), Y, [(3.20, 0), (3.20, .34), (3.02, .42), (2.6, .42)], 8, 'iron'); return s


def p14():                                 # grand mur 11 x 18 m : ossature bois, lits de tole et de plaques
    s = Piece(23); z0, z1, y0, y1 = -5.50, 5.62, -.12, 17.98; xb = .02
    for z in (z0 + .24, -1.85, 1.95, z1 - .24): s.beam((xb, y0, z), (xb, y1, z), .44, .42, Z, .06, 'timber', .98, 3, .01)
    rows = np.linspace(y0 + .3, y1 - .3, 6)
    for y in rows: s.beam((.30, y, z0), (.30, y, z1), .30, .20, Y, .035, 'timber', 1., 2, .006)
    cols = ((z0, -2.55, ((17.7, 12.6, 'tin'), (12.9, 9.2, 'rust'), (9.5, 4.4, 'plate'), (4.7, .1, 'tin'))),
            (-2.70, -.10, ((17.8, 14.9, 'plate'), (15.2, 9.9, 'tin'), (10.2, 6.6, 'rust'), (6.9, 2.6, 'tin'), (2.9, .05, 'plate'))),
            (-.25, 2.95, ((17.6, 13.4, 'rust'), (13.7, 8.3, 'plate'), (8.6, 5.3, 'tin'), (5.6, .1, 'rust'))),
            (2.80, z1, ((17.8, 11.6, 'tin'), (11.9, 7.4, 'plate'), (7.7, 3.4, 'rust'), (3.7, .05, 'tin'))))
    for c, (a, b, cells) in enumerate(cols):
        for r, (hi, lo, m) in enumerate(cells):
            x = .42 + .03 * (c % 2) + .035 * r
            if m == 'tin': s.sheet((x + .05, lo, b), -Z, Y, b - a, hi - lo, .38, .05, 'tin', 4)
            else: s.plate((x, lo, b), -Z, Y, rect(0, 0, b - a, hi - lo), .05, .015, m, rivets=.75)
    s.plate((-.20, y0 + .1, z0 + .05), Z, Y, rect(0, 0, z1 - z0 - .1, y1 - y0 - .2), .05, .015, 'plate', rivets=1.6); return s


PIECES = {0: p0, 1: p1, 2: p2, 3: p3, 4: p4, 5: p5, 6: p6, 7: p7, 8: p8, 10: p10, 11: p11, 12: p12, 13: p13, 14: p14}
if __name__ == '__main__':
    COL = {'timber': (150, 112, 78), 'tin': (120, 138, 96), 'plate': (104, 126, 142), 'rust': (172, 88, 48), 'deck': (140, 150, 152), 'iron': (90, 84, 80), 'rope': (190, 158, 108)}; out = {}; old = np.load(Path(__file__).with_name('pieces.npz'))
    for k, f in PIECES.items():
        s = f(); P, C = [], []
        for m, (p, u, n, t) in s.arrays().items():
            P.append(p[t].reshape(-1, 3)); C.append(np.tile(COL[m], (len(t), 1))); g = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); wrong = ((g * n[t[:, 0]]).sum(1) < -1e-9).sum()
            if wrong: print('  sens inverse', k, m, wrong, '/', len(t))
        P = np.concatenate(P); out[f'p{k}'] = P; out[f'c{k}'] = np.concatenate(C); o = old[f'p{k}']; print(k, 'tri', s.triangles(), 'ecart min', (P.min(0) - o.min(0)).round(2), 'max', (P.max(0) - o.max(0)).round(2))
    np.savez(Path(__file__).with_name('nouvelles.npz'), **out)
