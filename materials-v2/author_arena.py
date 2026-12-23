"""Matieres neuves de l'arene (echafaudages) : bois equarri, tole ondulee, acier peint, rouille, tole striee, fer forge.

"C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" materials-v2/author_arena.py
Sorties : materials-v2/out/arn-*.rgba, planche materials-v2/out/arn-planche.png, materials-v2/arena/new-textures.json
(liste « new_textures » reprise par le patch de geometrie). Conventions des cartes : mv2lib.py.
"""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from mv2lib import *
OUT = HERE / 'out'; FAMILY, GT, MT = 'arena', 1.6, 11.
PAGE = f'mv2:{FAMILY}:{GT}:{MT}'
new = []


def aniso(w, h, beta, seed, sx, sy, lo=0., hi=1e9):
    """Bruit periodique etire : frequences comptees sx fois plus vite en u, sy en v."""
    rng = np.random.default_rng(seed); fx = np.fft.fftfreq(w) * w * sx; fy = np.fft.fftfreq(h) * h * sy
    f = np.hypot(*np.meshgrid(fx, fy)); amp = np.where((f >= max(lo, .5)) & (f <= hi), 1. / np.maximum(f, .5) ** (beta / 2), 0.)
    o = np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((h, w)))).real; return (o - o.mean()) / (o.std() + 1e-12)


def mix(a, b, k): return a + (b - a) * (k[..., None] if np.ndim(b) == 1 or np.ndim(a) == 1 or a.ndim == 3 else k)


def rgb(*c): return np.array(c, float) / 255.


def emit(name, tile, col, hm, rough, metal, grain=1., gain=1.4):
    h, w = hm.shape; px = tile[0] / w
    n = normal_from_height(hm, tile[0], tile[1], gain)
    cav = cavity(hm, .05 / px, .010) * cavity(hm, .012 / px, .004)
    col = col * (.55 + .45 * cav)[..., None]
    hn = (hm - hm.min()) / max(np.ptp(hm), 1e-9)
    alpha = np.full((h, w), 128, np.uint8)                     # 128 = opaque dans les textures du jeu
    new.append(dict(save(OUT, name, np.dstack([to8(np.clip(col, 0, 1)), alpha])), page='remaster-arena'))
    new.append(dict(save(OUT, name + '.n', pack_normal(n, hn, grain)), page=PAGE))
    new.append(dict(save(OUT, name + '.m', pack_matter(np.clip(rough, .2, .95), np.clip(metal, 0, 1), 0., cav)), page=PAGE))


def timber(w=2048, h=512, tile=(4., 1.)):
    """Bois equarri a l'herminette, sec et patine : fil, fentes de sechage, noeuds. u = sens du fil."""
    u, v = grid(w, h)
    warp = aniso(w, h, 3., 1, 6., 1., .5, 8) * .012
    rng = np.random.default_rng(3); knots = np.zeros((h, w)); push = np.zeros((h, w))
    for _ in range(7):
        ku, kv, r = rng.random(), rng.random(), rng.uniform(.018, .036)
        du = ((u - ku + .5) % 1 - .5) * tile[0]; dv = ((v - kv + .5) % 1 - .5) * tile[1]
        d = np.hypot(du * .55, dv); knots = np.maximum(knots, 1 - smooth(r * .6, r * 1.3, d)); push += np.exp(-(d / (r * 3)) ** 2) * np.sign(dv) * .035
    vv = v + warp + push
    # fil : somme de lignes le long de u, epaisseurs variees
    band = aniso(w, h, 1.1, 4, 26., 1., 6, 200); fine = aniso(w, h, .6, 5, 30., 1., 40, 400)
    ring = .5 + .5 * np.sin(2 * np.pi * (vv * 14 + .5 * aniso(w, h, 2.4, 6, 8., 1., 1, 20)))
    crack = smooth(1.75, 2.5, aniso(w, h, 1.6, 7, 22., 1., 3, 60)); crack2 = smooth(2.1, 2.7, aniso(w, h, 1.4, 8, 14., 1., 8, 120))
    adze = aniso(w, h, 2.2, 9, 1., 2.6, 6, 22)                  # facettes d'herminette, en travers
    hm = band * .0009 + fine * .00035 + ring * .0011 + adze * .0011 - crack * .010 - crack2 * .004 + knots * .003
    tone = fft_noise(w, h, 2.8, 10, 1, 14)
    base = mix(rgb(118, 84, 58), rgb(150, 118, 88), smooth(-1.2, 1.4, band + tone * .7))
    base = mix(base, rgb(128, 116, 102), smooth(.1, 1.9, tone + .5 * fine) * .42)          # gris du bois expose
    base = base * (1 - .28 * (1 - ring) ** 2)[..., None]; base = mix(base, rgb(62, 38, 24), knots * .75)
    base = mix(base, rgb(34, 22, 15), np.maximum(crack, crack2 * .8) * .9)
    emit('arn-timber', tile, base, hm, .80 + .05 * tone * .5 - .06 * adze * .3, 0., .55, 1.5)


def rust_mask(w, h, seed, streak=0.):
    m = fft_noise(w, h, 2.5, seed, 1, 90) + .35 * fft_noise(w, h, 1.6, seed + 1, 12, 200)
    return m + streak * aniso(w, h, 2.2, seed + 2, 1., 9., 2, 90)


def rust_colour(w, h, seed):
    a = fft_noise(w, h, 2.2, seed, 2, 120); b = fft_noise(w, h, 1.7, seed + 1, 10, 300)
    c = mix(rgb(78, 46, 34), rgb(128, 76, 50), smooth(-1.2, 1.3, a + .4 * b)); return mix(c, rgb(156, 100, 64), smooth(.9, 2.4, b + .4 * a) * .5)


def painted(name, paint, dark, seed, amount, tile=(3., 3.), w=1024, streak=.6, metal=.55):
    """Tole peinte qui s'ecaille : peinture (epaisseur 0,6 mm), rouille dessous, coulures vers le bas, rayures, metal nu."""
    h = w; m = rust_mask(w, h, seed, streak); k = smooth(amount, amount + .12, m); near = smooth(amount - .9, amount, m)
    rc = rust_colour(w, h, seed + 20); tone = fft_noise(w, h, 2.8, seed + 30, 1, 10); fine = fft_noise(w, h, 1.2, seed + 31, 60, 400)
    sc = blur(scratches(w, h, 60, seed + 40, (.03, .3), 1.4), .7); dent = fft_noise(w, h, 3.2, seed + 50, 2, 9)
    c = mix(paint, dark, smooth(-1.4, 1.5, tone + .15 * fine)); run = smooth(.6, 2.2, aniso(w, h, 1.9, seed + 60, 1., 14., 3, 120))
    c = mix(c, rgb(120, 70, 42), np.clip(near * .45 + run * .30, 0, 1)); c = mix(c, rgb(172, 168, 158), sc * .55); c = mix(c, rc, k)
    lip = np.clip(blur(k, 2.) - k, 0, 1)
    hm = -k * .0013 + lip * .0012 + k * fft_noise(w, h, 1.6, seed + 70, 20, 300) * .0005 + dent * .0016 - sc * .0006 + fine * .00006
    emit(name, tile, c, hm, .46 + .34 * k + .10 * near + .04 * tone, metal * (1 - .75 * k) * .6 + sc * .3, .8, 1.7)


def hull(w=2048, tile=(12., 12.)):
    """Coque des tribunes (posee sur 20 m, voir kit.TILE) : 12 m de toles irregulieres soudees et rivetees, chacune vieillie a sa facon ; coulures vers le bas."""
    h = w; px = tile[0] / w; rng = np.random.default_rng(500); x = (np.arange(w) + .5) * px; y = x
    d = np.full((h, w), 9.); top = np.zeros((h, w)); ident = np.zeros((h, w), int); riv = np.zeros((h, w)); n = 0; y0 = 0.
    wob = fft_noise(w, h, 3., 501, 1, 12) * .012                                       # joints pas tout a fait droits
    X, Y = np.meshgrid(x, y)
    for hh in (2.3, 1.5, 2.7, 1.4, 2.2, 1.9):
        cuts = [rng.uniform(0, 2.)]
        while cuts[-1] - cuts[0] < tile[0] - 4.4: cuts.append(cuts[-1] + rng.uniform(1.7, 4.2))
        cuts.append(cuts[0] + tile[0]); cuts = np.array(cuts)
        for a, b in zip(cuts, cuts[1:]):
            u = (X - a) % tile[0]; v = Y - y0; m = (u < b - a) & (v >= 0) & (v < hh)
            e = np.minimum(np.minimum(u, b - a - u), np.minimum(v, hh - v))
            d = np.where(m, e, d); top = np.where(m, v, top); ident = np.where(m, n, ident); n += 1
            # rivets : une file a 9 cm du bord, tous les 30 cm environ
            nu, nv = max(int((b - a - .18) / .32), 1), max(int((hh - .18) / .32), 1); su, sv = (b - a - .18) / nu, (hh - .18) / nv
            ru = np.abs((u - .09 + su / 2) % su - su / 2); rv = np.abs((v - .09 + sv / 2) % sv - sv / 2)
            r = np.minimum(np.hypot(ru, np.minimum(np.abs(v - .09), np.abs(hh - .09 - v))), np.hypot(rv, np.minimum(np.abs(u - .09), np.abs(b - a - .09 - u))))
            riv = np.where(m, np.sqrt(np.clip(1 - (r / .034) ** 2, 0, 1)), riv)
        y0 += hh
    d = np.clip(d + wob, 0, 9)
    kinds = np.array([rgb(92, 112, 124), rgb(80, 98, 110), rgb(104, 114, 110), rgb(96, 104, 86), rgb(86, 88, 92), rgb(118, 82, 60)])
    pick = rng.choice(6, n, p=[.36, .32, .16, .06, .06, .04]); tone = rng.uniform(.90, 1.08, n); age = rng.uniform(-.45, .55, n); age[pick == 5] = 1.9; lift = rng.uniform(0, 1, n)
    paint = (kinds[pick] * tone[:, None])[ident]; wear = age[ident]
    rm = fft_noise(w, h, 2.3, 510, 2, 260) + .35 * fft_noise(w, h, 1.6, 511, 30, 500)
    near = np.exp(-d / .16)                                                             # la rouille part des joints
    k = smooth(1.75, 1.95, rm + wear + 1.1 * near); halo = smooth(.9, 1.85, rm + wear + 1.1 * near)
    rc = rust_colour(w, h, 520)
    col1 = np.repeat(smooth(.3, 1.9, fft_noise(w, h, 1.5, 530, 8, 400)[:1]), h, 0)      # coulures : larges de quelques cm, sous chaque joint
    run = col1 * np.exp(-top / 1.0) * smooth(0., .08, top) * (.75 + .25 * fft_noise(w, h, 2.4, 531, 2, 20))
    dirt = smooth(-.8, 1.8, fft_noise(w, h, 2.7, 532, 1, 14)); sc = blur(scratches(w, h, 90, 540, (.02, .12), 1.2), .6)
    c = paint * (1.05 - .22 * dirt)[..., None]; c = mix(c, rgb(118, 70, 44), np.clip(halo * .40 + run * .62, 0, .85)); c = mix(c, rgb(168, 164, 154), sc * .4); c = mix(c, rc, k)
    seam = smooth(.0, .022, d); weld = np.exp(-((d - .012) / .012) ** 2)
    c = c * (.42 + .58 * seam)[..., None]; c = mix(c, rgb(140, 128, 116), (riv > .75) * .25)
    dent = fft_noise(w, h, 3., 550, 3, 24)
    hm = lift[ident] * .012 * seam + weld * .004 * (1 + .5 * fft_noise(w, h, 1.2, 551, 60, 400)) + riv * .014 + dent * .0045 * seam - k * .0015 + k * fft_noise(w, h, 1.6, 552, 40, 600) * .0008
    emit('arn-hull', tile, c, hm, .48 + .32 * k + .08 * halo + .05 * dirt, .5 * (1 - .8 * k) + sc * .2, .8, 1.5)


def girder(w=2048, tile=(12., 12.)):
    """Coque des tribunes (posee sur 20 m, voir kit.TILE) : 12 m de toles irregulieres soudees et rivetees, chacune vieillie a sa facon ; coulures vers le bas."""
    h = w; px = tile[0] / w; rng = np.random.default_rng(600); x = (np.arange(w) + .5) * px; y = x
    d = np.full((h, w), 9.); top = np.zeros((h, w)); ident = np.zeros((h, w), int); riv = np.zeros((h, w)); n = 0; y0 = 0.
    wob = fft_noise(w, h, 3., 601, 1, 12) * .012                                       # joints pas tout a fait droits
    X, Y = np.meshgrid(x, y)
    for hh in (2.3, 1.5, 2.7, 1.4, 2.2, 1.9):
        cuts = [rng.uniform(0, 2.)]
        while cuts[-1] - cuts[0] < tile[0] - 4.4: cuts.append(cuts[-1] + rng.uniform(1.7, 4.2))
        cuts.append(cuts[0] + tile[0]); cuts = np.array(cuts)
        for a, b in zip(cuts, cuts[1:]):
            u = (X - a) % tile[0]; v = Y - y0; m = (u < b - a) & (v >= 0) & (v < hh)
            e = np.minimum(np.minimum(u, b - a - u), np.minimum(v, hh - v))
            d = np.where(m, e, d); top = np.where(m, v, top); ident = np.where(m, n, ident); n += 1
            # rivets : une file a 9 cm du bord, tous les 30 cm environ
            nu, nv = max(int((b - a - .18) / .32), 1), max(int((hh - .18) / .32), 1); su, sv = (b - a - .18) / nu, (hh - .18) / nv
            ru = np.abs((u - .09 + su / 2) % su - su / 2); rv = np.abs((v - .09 + sv / 2) % sv - sv / 2)
            r = np.minimum(np.hypot(ru, np.minimum(np.abs(v - .09), np.abs(hh - .09 - v))), np.hypot(rv, np.minimum(np.abs(u - .09), np.abs(b - a - .09 - u))))
            riv = np.where(m, np.sqrt(np.clip(1 - (r / .034) ** 2, 0, 1)), riv)
        y0 += hh
    d = np.clip(d + wob, 0, 9)
    kinds = np.array([rgb(74, 78, 76), rgb(68, 80, 74), rgb(84, 80, 72), rgb(72, 86, 79), rgb(60, 62, 66), rgb(100, 72, 54)])   # acier noirci, vert-de-gris
    pick = rng.choice(6, n, p=[.36, .32, .16, .06, .06, .04]); tone = rng.uniform(.90, 1.08, n); age = rng.uniform(-.45, .55, n); age[pick == 5] = 1.9; lift = rng.uniform(0, 1, n)
    paint = (kinds[pick] * tone[:, None])[ident]; wear = age[ident]
    rm = fft_noise(w, h, 2.3, 610, 2, 260) + .35 * fft_noise(w, h, 1.6, 611, 30, 600)
    near = np.exp(-d / .16)                                                             # la rouille part des joints
    k = smooth(1.75, 1.95, rm + wear + 1.1 * near); halo = smooth(.9, 1.85, rm + wear + 1.1 * near)
    rc = rust_colour(w, h, 620)
    col1 = np.repeat(smooth(.3, 1.9, fft_noise(w, h, 1.5, 630, 8, 400)[:1]), h, 0)      # coulures : larges de quelques cm, sous chaque joint
    run = col1 * np.exp(-top / 1.0) * smooth(0., .08, top) * (.75 + .25 * fft_noise(w, h, 2.4, 631, 2, 20))
    dirt = smooth(-.8, 1.8, fft_noise(w, h, 2.7, 632, 1, 14)); sc = blur(scratches(w, h, 90, 640, (.02, .12), 1.2), .6)
    c = paint * (1.05 - .22 * dirt)[..., None]; c = mix(c, rgb(118, 70, 44), np.clip(halo * .40 + run * .62, 0, .85)); c = mix(c, rgb(168, 164, 154), sc * .4); c = mix(c, rc, k)
    seam = smooth(.0, .022, d); weld = np.exp(-((d - .012) / .012) ** 2)
    c = c * (.42 + .58 * seam)[..., None]; c = mix(c, rgb(140, 128, 116), (riv > .75) * .25)
    dent = fft_noise(w, h, 3., 650, 3, 24)
    hm = lift[ident] * .012 * seam + weld * .004 * (1 + .5 * fft_noise(w, h, 1.2, 651, 60, 400)) + riv * .014 + dent * .0045 * seam - k * .0015 + k * fft_noise(w, h, 1.6, 652, 40, 600) * .0008
    emit('arn-girder', tile, c, hm, .48 + .32 * k + .08 * halo + .05 * dirt, .5 * (1 - .8 * k) + sc * .2, .8, 1.5)


def rusted(w=1024, tile=(3., 3.)):
    h = w; c = rust_colour(w, h, 101); steel = smooth(.2, 1.3, fft_noise(w, h, 2.6, 105, 1, 40)); a = fft_noise(w, h, 1.7, 103, 15, 300)
    c = mix(c, rgb(112, 98, 90), steel * .65); c = c * (1 + .06 * fft_noise(w, h, 2.6, 106, 1, 12))[..., None]
    hm = a * .0006 + fft_noise(w, h, 2.4, 104, 3, 40) * .0011 - smooth(1.4, 2.4, fft_noise(w, h, 1.4, 107, 25, 200)) * .0022
    emit('arn-rust', tile, c, hm, .80 - .25 * steel, .15 + .5 * steel, .9, 1.6)


def tread(w=1024, tile=(1.6, 1.6)):
    """Tole striee : barrettes lenticulaires alternees a +/-45 degres, usees et brillantes au centre des passages."""
    h = w; u, v = grid(w, h); n = 8; H = np.zeros((h, w))
    for j in range(n):
        for i in range(n):
            cu, cv = (i + .5) / n, (j + .5) / n; du = ((u - cu + .5) % 1 - .5) * tile[0]; dv = ((v - cv + .5) % 1 - .5) * tile[1]
            s = 1 if (i + j) % 2 else -1; a = (du + s * dv) / 2 ** .5; b = (du - s * dv) / 2 ** .5
            r = (a / .074) ** 2 + (b / .021) ** 2; H = np.maximum(H, 1 - smooth(.55, 1.05, r))
    wear = smooth(-1., 1.6, fft_noise(w, h, 3., 141, 1, 6)); dirt = fft_noise(w, h, 2.2, 142, 3, 120); k = smooth(1.5, 1.9, rust_mask(w, h, 143)) * (1 - H * .6)
    c = mix(rgb(84, 98, 104), rgb(112, 124, 126), smooth(-1.3, 1.3, dirt)); c = mix(c, rgb(150, 156, 152), H * (.35 + .5 * wear))
    c = mix(c, rgb(104, 82, 60), (1 - H) * smooth(-.6, 1.6, dirt) * .42); c = mix(c, rust_colour(w, h, 145), k * .85)
    hm = H * .0060 + dirt * .00022 - k * .0006
    emit('arn-deck', tile, c, hm, .52 - .16 * H * wear + .28 * k + .08 * (1 - H), .55 * (1 - .8 * k), .6, 1.3)


def iron(w=1024, tile=(2., 2.)):
    h = w; ham = splats(w, h, 900, 18, 161); ham = (ham - ham.mean()) / ham.std(); t = fft_noise(w, h, 2.6, 162, 1, 30); k = smooth(1.2, 1.7, rust_mask(w, h, 163))
    c = mix(rgb(58, 54, 52), rgb(92, 84, 78), smooth(-1.2, 1.6, ham * .6 + t)); c = mix(c, rust_colour(w, h, 165) * .85, k * .8)
    emit('arn-iron', tile, c, ham * .0013 + fft_noise(w, h, 1.8, 164, 20, 200) * .0002, .50 - .05 * ham * .5 + .3 * k, .8 * (1 - .7 * k), .8, 1.3)


def rope(w=512, h=512, tile=(.12, .12)):
    u, v = grid(w, h); s = (u + v) * 3; f = s % 1; hm = np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1)) * .010 + aniso(w, h, 1.2, 181, 1., 1., 20, 200) * .0004
    c = mix(rgb(112, 84, 52), rgb(176, 142, 96), smooth(.15, .9, np.sin(np.pi * f))) * (1 + .10 * fft_noise(w, h, 1.4, 182, 6, 200))[..., None]
    emit('arn-rope', tile, c, hm, np.full((h, w), .9), 0., .1, .8)


def world(w=1024):
    px = GT / w; a = fft_noise(w, w, 1.9, 201, 10, 200) * .00016; pits = np.clip(splats(w, w, 700, .0025 / px, 202) , 0, 1); fine = blur(scratches(w, w, 200, 203, (.03, .2), 1.), .7)
    hm = a - pits * .0003 - fine * .00012; n = normal_from_height(hm, GT, GT, 1.); sl = np.sqrt(((np.hypot(n[..., 0], n[..., 1]) / n[..., 2]) ** 2).mean()); n = normal_from_height(hm, GT, GT, .06 / sl)
    new.append(dict(save(OUT, f'mv2-grain-{FAMILY}', np.dstack([to8(n[..., 0] * .5 + .5), to8(n[..., 1] * .5 + .5), to8(np.clip(1 - pits * .6 - fine * .2, 0, 1)), to8(.5 + .10 * fft_noise(w, w, 2.2, 204, 3, 60) + .1 * pits)])), page=PAGE))
    c1, c2, hue = fft_noise(w, w, 3.2, 211, 1, 12), fft_noise(w, w, 2.4, 212, 5, 60), fft_noise(w, w, 3., 213, 1, 8); k = smooth(-1.6, 1.6, c1 + .3 * c2)
    tint = mix(np.array([1.10, 1.08, 1.04]), np.array([.84, .82, .82]), k) * mix(np.array([1.04, .99, .94]), np.array([.97, 1.01, 1.04]), smooth(-1.4, 1.4, hue))
    new.append(dict(save(OUT, f'mv2-macro-{FAMILY}', np.dstack([to8(tint * .5), to8(.5 + (k - .5) * .3)])), page=PAGE))
    # reflets : ciel au-dessus, horizon clair, roche ocre puis lave en dessous (racine(radiance / 4))
    H, W = 256, 512; up = np.cos((np.arange(H) + .5) / H * np.pi)[:, None, None]; lon = (np.arange(W) + .5) / W
    sky, hor, rock, lava = rgb(120, 150, 200) * .9, rgb(255, 214, 160) * .9, rgb(120, 76, 50) * .45, np.array([1.3, .38, .07])
    e = np.where(up > 0, hor + (sky - hor) * np.clip(up * 2.2, 0, 1), hor * .5 + (rock - hor * .5) * np.clip(-up * 5, 0, 1)); e = np.where(up < -.35, rock + (lava - rock) * np.clip((-up - .35) * 1.6, 0, .8), e)
    e = np.repeat(e, W, 1) * (1 + .18 * fft_noise(W, H, 2.6, 221, 1, 20))[..., None]
    new.append(dict(save(OUT, f'mv2-env-{FAMILY}', np.dstack([to8(np.sqrt(np.clip(e, 0, 4) / 4)), np.full((H, W), 255, np.uint8)])), page=PAGE))


if __name__ == '__main__':
    if len(sys.argv) > 1:                                    # ex. « author_arena.py girder » : seulement ces matieres, le reste de la liste est garde
        for f in sys.argv[1:]: globals()[f]()
        path = HERE / 'arena/new-textures.json'; done = {t['name']: t for t in new}; old = json.loads(path.read_text())
        path.write_text(json.dumps([done.pop(t['name'], t) for t in old] + list(done.values()), indent=1)); print(len(new), 'cartes refaites'); sys.exit()
    timber(); painted('arn-tin', rgb(112, 124, 88), rgb(86, 102, 82), 300, 1.45); painted('arn-plate', rgb(92, 112, 124), rgb(68, 84, 98), 400, 1.6, streak=.3)
    rusted(); tread(); iron(); rope(); hull(); girder(); world()
    (HERE / 'arena').mkdir(exist_ok=True); (HERE / 'arena/new-textures.json').write_text(json.dumps(new, indent=1))
    names = ['timber', 'tin', 'plate', 'rust', 'deck', 'iron', 'rope', 'hull', 'girder']; sheet = Image.new('RGB', (4 * 400, 3 * 400))
    for i, n in enumerate(names):
        c = np.asarray(Image.open(OUT / f'arn-{n}.png'), float) / 255; nn = np.asarray(Image.open(OUT / f'arn-{n}.n.png'), float) / 255 * 2 - 1
        nz = np.sqrt(np.clip(1 - nn[..., 0] ** 2 - nn[..., 1] ** 2, .05, 1)); l = np.clip(-.45 * nn[..., 0] - .55 * nn[..., 1] + .70 * nz, 0, 1) / .70
        sheet.paste(Image.fromarray(to8(np.clip(c * l[..., None] * 1.3, 0, 1))).resize((400, 100 if n == 'timber' else 400), Image.LANCZOS), (i % 4 * 400, i // 4 * 400))
    sheet.save(OUT / 'arn-planche.png'); print(len(new), 'cartes')
