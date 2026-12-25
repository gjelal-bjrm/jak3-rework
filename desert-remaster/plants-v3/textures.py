"""Textures des plantes du desert v3 (Python de Blender) : eventail, tige, palme morte, roseau, massette."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent


def noise(h, w, cy, cx, seed):
    r = np.random.default_rng(seed); g = r.random((cy, cx)); y = np.linspace(0, cy, h, False); x = np.linspace(0, cx, w, False)
    yi, xi = y.astype(int), x.astype(int); fy, fx = y - yi, x - xi; fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[yi][:, xi]; b = g[yi][:, (xi + 1) % cx]; c = g[(yi + 1) % cy][:, xi]; d = g[(yi + 1) % cy][:, (xi + 1) % cx]
    return (a * (1 - fx) + b * fx) * (1 - fy)[:, None] + (c * (1 - fx) + d * fx) * fy[:, None]
def fbm(h, w, cy, cx, s, n=4): return sum(noise(h, w, cy * 2 ** i, cx * 2 ** i, s + i) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]
def save(name, c):
    rgba = np.dstack([np.clip(c, 0, 255).astype(np.uint8), np.full(c.shape[:2], 255, np.uint8)]); (HERE / f'{name}.rgba').write_bytes(rgba.tobytes()); Image.fromarray(rgba).save(HERE / f'{name}.png')


def strip(name, W, H, root, mid, tip, burn, vein, veins, seed, spots=.3, amp=.22):
    """v = 1 au pied, 0 a la pointe ; quatre variantes cote a cote."""
    v = np.linspace(0, 1, H)[:, None]; out = []
    for k in range(4):
        w = W // 4; u = np.linspace(-1, 1, w)[None]; s = noise(H, w, 3, veins, seed + k * 9); n = fbm(H, w, 14, 4, seed + 40 + k)
        c = np.broadcast_to(np.array(mid, float), (H, w, 3)).copy(); c = mix(c, tip, step(.42, .06, v + .14 * (s - .5))); c = mix(c, root, step(.66, .98, v + .10 * (s - .5)))
        c = mix(c, burn, step(.10 + .05 * k, 0, v + .10 * (s - .5) + .05 * (n - .5)) * .9)
        c = mix(c, vein, step(.16, .02, np.abs(u) + 0 * v) * .55 * step(0, .25, v + 0 * u))
        c *= (1 - amp / 2 + amp * s)[..., None]; c *= (.88 + .24 * n)[..., None]; c = mix(c, burn, spots * step(.66, .82, n)); c *= (1 - .18 * step(.8, 1, np.abs(u) + 0 * v))[..., None]
        out.append(c * (1 + .05 * (k - 1.5)))
    save(name, np.concatenate(out, 1))


strip('fan-leaf', 512, 1024, (150, 150, 96), (116, 136, 78), (150, 156, 92), (186, 156, 100), (172, 178, 120), 30, 3)
strip('fan-dead', 512, 512, (120, 88, 58), (158, 122, 80), (182, 150, 104), (126, 94, 64), (198, 166, 118), 26, 70, .45, .40)
strip('reed', 512, 1024, (178, 164, 116), (142, 154, 92), (182, 178, 112), (204, 176, 118), (188, 194, 134), 22, 120, .30)
# tige d'eventail : verte au bout, orangee et fibreuse au pied, bords rouille
H, W = 512, 128; v = np.linspace(0, 1, H)[:, None]; u = np.linspace(-1, 1, W)[None]; s = noise(H, W, 5, 24, 200); n = fbm(H, W, 10, 4, 210)
c = np.broadcast_to(np.array([132., 146, 78]), (H, W, 3)).copy(); c = mix(c, [178, 128, 70], step(.35, .85, v + .2 * (n - .5))); c = mix(c, [118, 76, 46], step(.85, 1, v + .1 * (s - .5)))
c = mix(c, [150, 86, 48], step(.72, .95, np.abs(u) + 0 * v) * .7); c *= (.86 + .28 * s)[..., None]; save('fan-stem', c * (.9 + .2 * n)[..., None])
# massette : velours brun, tige claire en bas
H, W = 256, 128; v = np.linspace(0, 1, H)[:, None]; f = fbm(H, W, 60, 40, 300, 2); n = fbm(H, W, 6, 5, 310)
c = np.broadcast_to(np.array([112., 72, 44]), (H, W, 3)).copy(); c = mix(c, [148, 104, 66], .6 * step(.45, .75, n)); c = mix(c, [176, 144, 98], step(.12, 0, v + .1 * (f - .5))); c *= (.70 + .6 * f)[..., None]; save('cattail', c)
