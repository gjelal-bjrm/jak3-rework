"""Textures des plantes de Spargus (Python de Blender : numpy + PIL) : peau de cactus, aiguilles, petales, brins d'herbe."""
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
rng = np.random.default_rng(11)


def noise(h, w, cy, cx, seed, wrap=True):
    r = np.random.default_rng(seed); g = r.random((cy, cx))
    y = np.linspace(0, cy, h, False); x = np.linspace(0, cx, w, False)
    yi, xi = y.astype(int), x.astype(int); fy, fx = y - yi, x - xi; fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[yi][:, xi]; b = g[yi][:, (xi + 1) % cx]; c = g[(yi + 1) % cy][:, xi]; d = g[(yi + 1) % cy][:, (xi + 1) % cx]
    return (a * (1 - fx) + b * fx) * (1 - fy)[:, None] + (c * (1 - fx) + d * fx) * fy[:, None]


def fbm(h, w, cy, cx, seed, n=4): return sum(noise(h, w, cy * 2 ** i, cx * 2 ** i, seed + i) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]


def save(name, rgb):
    rgba = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), np.full(rgb.shape[:2], 255, np.uint8)])
    (HERE / f'{name}.rgba').write_bytes(rgba.tobytes()); Image.fromarray(rgba).save(HERE / f'{name}.png')


def skin():
    H = W = 1024; v = np.linspace(0, 1, H, False)[:, None]; u = np.linspace(0, 4, W, False)[None]
    f = u % 1; rib = 1 - np.abs(f - .5) * 2                       # 0 creux, 1 crete
    big = fbm(H, W, 5, 4, 1); mid = fbm(H, W, 16, 14, 5); fine = fbm(H, W, 90, 90, 9, 3)
    c = np.broadcast_to(np.array([58., 78, 58]), (H, W, 3)).copy()
    c = mix(c, [96, 116, 82], step(.05, .75, rib + 0 * v)); c = mix(c, [142, 150, 104], step(.78, 1, rib + 0 * v) * .62)
    c = mix(c, [120, 142, 124], .42 * step(.42, .72, mid) * step(.15, .6, rib + 0 * v))                 # pruine (voile cireux)
    c *= (.84 + .32 * big)[..., None]; c *= (.93 + .14 * fine)[..., None]
    c *= (1 + .045 * np.sin(v * 2 * np.pi * 46 + 5 * mid))[..., None]                                    # fines rides de croissance
    scar = step(.74, .80, fbm(H, W, 22, 30, 40, 3)); c = mix(c, [150, 124, 82], scar * .55)               # cicatrices liegeuses
    base = step(.74, 1.0, v + .16 * (mid - .5) + .05 * rib); c = mix(c, [139, 112, 76], base * .82)       # pied liegeux
    c = mix(c, [150, 84, 78], .30 * step(.35, .12, v + 0 * u) * step(.55, .75, big))                      # jeunes cotes rougies par le soleil
    for k in range(4):                                                                                  # areoles : coussinets de laine
        for j in range(10):
            cv = (j + .5) / 10 + .006 * rng.normal(); cu = k + .5 + .02 * rng.normal()
            d = np.hypot((u - cu) / .085, (v - cv) / .0165); d = d + .35 * (fine - .5)
            c = mix(c, [44, 62, 40], .55 * step(1.75, 1.0, d)); c = mix(c, np.array([214, 200, 164]) * rng.uniform(.88, 1.04), step(1.0, .62, d))
    c = mix(c, [205, 192, 158], step(.045, .012, v + .02 * (fine - .5) + 0 * u))                          # sommet laineux
    save('cactus-skin', c)


def spine():
    H, W = 128, 32; v = np.linspace(0, 1, H)[:, None]; u = np.linspace(-1, 1, W)[None]
    c = np.broadcast_to(np.array([226., 206, 156]), (H, W, 3)).copy(); c = mix(c, [150, 78, 44], step(.55, 0, v + 0 * u)); c = mix(c, [122, 92, 58], step(.86, 1, v + 0 * u))
    save('cactus-spine', c * (1 - .22 * np.abs(u) + 0 * v)[..., None])


def bloom():
    # gauche : petale (v = 1 a la gorge, 0 a la pointe) ; droite : etamines et boutons
    H, W = 256, 512; v = np.linspace(0, 1, H)[:, None]; u = np.linspace(-1, 1, 256)[None]; n = fbm(H, 256, 3, 26, 60)
    p = np.broadcast_to(np.array([206., 74, 134]), (H, 256, 3)).copy()
    p = mix(p, [234, 148, 184], step(.25, 1, np.abs(u) + .25 * (n - .5)) * .8); p = mix(p, [158, 38, 96], step(.24, .02, np.abs(u)) * step(1, .3, v) * .7)
    p = mix(p, [246, 222, 176], step(.62, .97, v + .12 * (n - .5))); p = mix(p, [176, 58, 92], step(.12, 0, v + 0 * u) * .6)
    p *= (.86 + .28 * n)[..., None]
    q = np.broadcast_to(np.array([238., 190, 62]), (H, 256, 3)).copy(); q = mix(q, [250, 232, 150], step(.5, 0, v + 0 * u)); q = mix(q, [206, 90, 60], .0 * (v + 0 * u))
    half = np.linspace(0, 1, 256)[None] > .5
    bud = mix(np.broadcast_to(np.array([116., 128, 76]), (H, 256, 3)).copy(), [196, 70, 120], step(.55, .15, v + .1 * (n - .5)))
    q = np.where((half + 0 * v)[..., None] > 0, bud, q)
    save('cactus-bloom', np.concatenate([p, q], 1))


def grass():
    # quatre brins cote a cote : paille, roux dore, vert olive passe, brun sec (v = 1 au pied)
    H, W = 512, 256; v = np.linspace(0, 1, H)[:, None]; out = []
    sets = [((222, 200, 146), (196, 164, 98), (124, 116, 66)), ((216, 166, 92), (190, 128, 60), (112, 92, 50)),
            ((190, 178, 112), (146, 142, 82), (98, 102, 60)), ((178, 146, 104), (142, 106, 66), (92, 70, 46))]
    for i, (tip, mid, root) in enumerate(sets):
        u = np.linspace(-1, 1, 64)[None]; streak = noise(H, 64, 3, 22, 80 + i); spot = fbm(H, 64, 26, 6, 90 + i)
        c = np.broadcast_to(np.array(tip, float), (H, 64, 3)).copy(); c = mix(c, mid, step(.08, .5, v + .12 * (streak - .5))); c = mix(c, root, step(.62, .97, v + .16 * (streak - .5)))
        c = mix(c, [120, 82, 50], step(.09, .0, v + .10 * (streak - .5)) * .8)                                          # pointe brulee
        c *= (.86 + .28 * streak)[..., None]; c *= (1 - .20 * step(.22, 0, np.abs(u)) + .06 * np.abs(u))[..., None]        # nervure creuse
        out.append(mix(c, [112, 80, 52], .5 * step(.70, .84, spot)))
    save('grass-blade', np.concatenate(out, 1))


skin(); spine(); bloom(); grass()


def scales(name, W, H, base=False, pal=((52, 96, 80), (102, 152, 122), (164, 190, 150)), rows=4):
    """Peau du grand cactus : ecailles charnues qui se recouvrent, bord clair, creux d'ombre, pointe brune."""
    v = np.linspace(0, 1, H, False)[:, None] + np.zeros((1, W)); u = np.linspace(0, 1, W, False)[None] + np.zeros((H, 1))
    n = fbm(H, W, 4, 3, 101); f = fbm(H, W, 34, 20, 105, 3); stri = noise(H, W, 5, 44, 109)
    d0, d1, d2 = (np.array(x, float) for x in pal); c = np.zeros((H, W, 3)); done = np.zeros((H, W))
    for k in range(rows + 2, -3, -1):                                 # du bas vers le haut : l'ecaille du dessus recouvre
        cu = .5 + (.0 if k % 2 else .5); x = ((u - cu + .5) % 1) - .5
        top = (k - 1.25) / rows; tip = (k + .62) / rows; edge = tip - (np.abs(x) * 2) ** 1.25 * 1.05 / rows + .012 * (n - .5)
        inside = (v < edge) & (v > top - .6 / rows)
        s = np.clip((edge - v) * rows, 0, 2); mid = 1 - np.abs(x) * 2
        col = mix(np.broadcast_to(d0, c.shape).copy(), d1, step(1.35, .25, s) * (.55 + .45 * n)); col = mix(col, d2, step(.34, .06, s) * .70)
        col = mix(col, [118, 78, 52], step(.13, .0, s) * step(.55, .95, mid) * .85); col *= (.90 + .20 * stri)[..., None]
        col *= (1 - .16 * step(.10, .0, np.abs(x)) * step(.1, .5, s))[..., None]
        out = np.clip((v - edge) * rows, 0, 9); c *= (1 - .52 * np.exp(-(out / .16)) * (~inside))[..., None]                     # ombre portee sur l'ecaille du dessous
        c = np.where(inside[..., None], col, c)
    c *= (.86 + .28 * f)[..., None]; c = mix(c, [160, 180, 160], .28 * step(.5, .8, n))
    c = mix(c, [140, 116, 82], .7 * step(.72, .80, fbm(H, W, 12, 8, 130, 3)))                                                    # cicatrices
    if base:
        t = step(.30, .85, v + .22 * (n - .5)); bark = np.array([124., 100, 72]) * (.72 + .5 * noise(H, W, 26, 7, 140) * (.6 + .6 * f))[..., None]; c = c * (1 - t[..., None]) + bark * t[..., None]
    save(name, c)


scales('cactus-tall', 512, 1024); scales('cactus-tall-base', 512, 1024, True)
import json
(HERE / 'textures.json').write_text(json.dumps({'textures': [{'name': n, 'width': 512, 'height': 1024, 'rgba_file': str(HERE / f'{f}.rgba')} for n, f in (('wascity-cactus-tall', 'cactus-tall'), ('wascity-cactus-tall-base', 'cactus-tall-base'))]}, indent=1))
