"""Matiere de la lave (v2) : une dalle de lac de lave de 14 m qui se repete sans couture.

  mv2-lava.n : rv = normale, b = hauteur de la croute (0 = niveau de la lave liquide), a = creux (1 = degage)
  mv2-lava.m : r = distance a la grande fissure la plus proche (0 = dans la fissure, 1 = coeur de plaque),
               v = idem pour les fractures fines, b = nature de la plaque (0..1), a = rugosite
Le moteur (tfrag3.frag, shadeModernLava) ouvre et referme les fissures avec le temps a partir des distances : la
lumiere vient de la lave liquide SOUS la croute, pas d'une couleur peinte.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from mv2lib import smooth, grid, fft_noise, blur, normal_from_height, cavity, save, to8

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
N = 2048
TILE = 14.0


def voronoi(x, y, n, seed, jitter=.92):
    """Voronoi periodique n x n : distance au bord entre plaques (exacte), numero de plaque, vecteur vers le centre."""
    rng = np.random.default_rng(seed)
    off = .5 + (rng.random((n, n, 2)) - .5) * jitter
    ident = rng.random((n, n))
    gx, gy = x * n, y * n
    cx, cy = np.floor(gx).astype(int), np.floor(gy).astype(int)
    best = np.full(x.shape, 1e9); mx = np.zeros_like(x); my = np.zeros_like(x); pid = np.zeros_like(x)
    cells = [(i, j) for j in range(-2, 3) for i in range(-2, 3)]
    def vec(i, j):
        a, b = (cx + i) % n, (cy + j) % n
        return cx + i + off[b, a, 0] - gx, cy + j + off[b, a, 1] - gy, ident[b, a]
    for i, j in cells:
        dx, dy, k = vec(i, j); d = dx * dx + dy * dy
        m = d < best
        best = np.where(m, d, best); mx = np.where(m, dx, mx); my = np.where(m, dy, my); pid = np.where(m, k, pid)
    edge = np.full(x.shape, 1e9)
    for i, j in cells:
        dx, dy, _ = vec(i, j)
        ex, ey = dx - mx, dy - my; l = np.hypot(ex, ey)
        d = np.where(l > 1e-6, ((mx + dx) * .5 * ex + (my + dy) * .5 * ey) / np.maximum(l, 1e-6), 1e9)
        edge = np.minimum(edge, d)
    return edge / n, pid, mx / n, my / n      # en fraction de dalle


def lava():
    u, v = grid(N, N)
    m = TILE                                                         # metres par dalle
    # bords dechiquetes : deformation large (forme des plaques) + fine (dents de la croute cassee)
    wx = fft_noise(N, N, 3.2, 1, 1, 9) * .020 + fft_noise(N, N, 2.0, 2, 10, 90) * .0030
    wy = fft_noise(N, N, 3.2, 3, 1, 9) * .020 + fft_noise(N, N, 2.0, 4, 10, 90) * .0030
    x, y = u + wx, v + wy
    e1, id1, dx, dy = voronoi(x, y, 4, 11)
    e2, id2, _, _ = voronoi(x + .013 * wy / .02, y - .013 * wx / .02, 11, 12)
    e1, e2 = e1 * m, e2 * m                                          # metres
    big = np.clip(e1 / .90, 0., 1.); small = np.clip(e2 / .34, 0., 1.)
    # plis cordes : bourrelets concentriques pousses vers le bord, deformes, presents sur une partie des plaques
    amount = smooth(.35, .75, id1 * .6 + .4 * (fft_noise(N, N, 3., 20, 1, 6) * .25 + .5))
    phase = e1 * 2 * np.pi / .17 + 2.6 * fft_noise(N, N, 3., 21, 2, 14) + id1 * 40.
    ropes = np.abs(np.sin(phase * .5)) ** .65                        # sillon net, dos rond
    band = smooth(.05, .16, e1) * (1. - smooth(.75, 1.25, e1))
    # croute : bombee, bord releve (la plaque se retourne en touchant sa voisine), blocs fins, bulles
    h = .55 * smooth(0., .16, e1) + .16 * np.exp(-((e1 - .13) / .09) ** 2) + .10 * smooth(.1, .9, e1)
    h += (id1 - .5) * .10 * smooth(0., .2, e1)
    h += ropes * band * amount * .20
    h += .10 * (smooth(0., .07, e2) - 1.) * smooth(.05, .3, e1) + (id2 - .5) * .05 * smooth(0., .08, e2)
    h += fft_noise(N, N, 2.4, 30, 8, 120) * .030 + fft_noise(N, N, 1.6, 31, 90, 700) * .010
    pits = fft_noise(N, N, .6, 32, 90, 260)
    h -= smooth(1.5, 2.6, pits) * .055 * smooth(.12, .4, e1)         # vesicules (bulles de gaz crevees)
    h = np.clip(h, 0., None); h /= np.percentile(h, 99.9); h = np.clip(h, 0., 1.)
    rough = np.clip(.62 - .22 * amount * ropes * band + .12 * fft_noise(N, N, 2., 33, 2, 60) * .5
                    + .2 * smooth(1.3, 2.4, pits), .25, .95)         # croute vitreuse sur le dos des plis
    n = normal_from_height(h * .26, m, m)                              # 26 cm de relief
    return n, h, cavity(h, 14., .30), big, small, id1 * .7 + id2 * .3, rough


if __name__ == '__main__':
    n, h, cav, big, small, ident, rough = lava()
    print('normale', n.shape, n[..., 2].min().round(3), 'fissures', float((big < .12).mean()).__round__(3))
    A = np.dstack([to8(n[..., 0] * .5 + .5), to8(n[..., 1] * .5 + .5), to8(h), to8(cav)])
    B = np.dstack([to8(np.sqrt(big)), to8(np.sqrt(small)), to8(ident), to8(rough)])
    page = f'mv2liquid:{TILE}'
    maps = [dict(save(OUT, 'mv2-lava.n', A), page=page), dict(save(OUT, 'mv2-lava.m', B), page=page)]
    (HERE / 'liquids').mkdir(exist_ok=True)
    (HERE / 'liquids/materials.json').write_text(json.dumps(
        {'family': 'liquids', 'levels': ['wasstada'], 'albedo': [], 'maps': [], 'world': maps, 'always': True}, indent=1))
    # apercu : croute eclairee de biais + chaleur des fissures
    L = np.array([-.5, -.4, .77]); d = np.clip((n * L).sum(-1), 0, 1)
    heat = (1. - smooth(.0, .16, big)) + .6 * (1. - smooth(0., .12, small)) * smooth(.5, .7, ident)
    rgb = d[..., None] * np.array([.20, .17, .16]) * cav[..., None] + np.clip(heat, 0, 1)[..., None] * np.array([1.3, .38, .05])
    p = Image.fromarray(to8(np.clip(rgb, 0, 1) ** (1 / 2.2))); p.resize((1100, 1100), Image.LANCZOS).save(HERE.parent / 'qa/lava-v2-dalle.png')
