"""Matiere du sable, calculee une fois : rides de vent simulees (couche 0), sable souple, tasse (couche 1), grandes
vagues sans grain (couche 2).
Chaque couche se repete sans couture (4,2 m). RGBA : pente x, pente z (0,5 = plat, echelle 1), hauteur, eclat du grain (0,5 = neutre).
  <python de Blender> sable/matiere.py sortie.rgba [apercu.png]"""
import sys, numpy as np
from PIL import Image
N, SIDE = 2048, 4.2
rng = np.random.default_rng(20261226)
fx = np.fft.fftfreq(N, 1 / N); fy = np.fft.rfftfreq(N, 1 / N); KX, KY = np.meshgrid(fx, fy, indexing='ij'); K = np.hypot(KX, KY)
def spectrum(beta, lo, hi, seed):          # relief naturel : energie 1/f^beta entre lo et hi cycles par carreau
    r = np.random.default_rng(seed); s = np.fft.rfft2(r.standard_normal((N, N)))
    amp = np.where(K > 0, np.maximum(K, 1e-6) ** -beta, 0) * np.exp(-(lo / np.maximum(K, 1e-6)) ** 4) * np.exp(-(K / hi) ** 4)
    v = np.fft.irfft2(s * amp, (N, N)); return v / v.std()
def ripples(n, waves, steps, seed):        # equation de Swift-Hohenberg orientee : cretes paralleles qui se rejoignent et se dedoublent
    r = np.random.default_rng(seed); u = r.standard_normal((n, n)) * .1
    kx, ky = np.meshgrid(np.fft.fftfreq(n, 1 / n), np.fft.rfftfreq(n, 1 / n), indexing='ij'); k2 = (kx ** 2 + ky ** 2) / waves ** 2
    lin = .35 - (1 - k2) ** 2 - .55 * (ky / waves) ** 2 * 1.6; dt = .5; den = 1 / (1 - dt * lin)
    for _ in range(steps): u = np.fft.irfft2((np.fft.rfft2(u) - dt * np.fft.rfft2(u ** 3)) * den, (n, n))
    s = np.fft.fftshift(np.fft.fft2(u)); big = np.zeros((N, N), complex); a = (N - n) // 2; big[a:a + n, a:a + n] = s
    u = np.real(np.fft.ifft2(np.fft.ifftshift(big))); return u / u.std()
def sample(h, dx, dy):                     # deplace une image, avec repetition
    i, j = np.meshgrid(np.arange(N), np.arange(N), indexing='ij'); x = (i + dx) % N; y = (j + dy) % N; i0 = x.astype(int); j0 = y.astype(int); f = x - i0; g = y - j0; i1 = (i0 + 1) % N; j1 = (j0 + 1) % N
    return h[i0, j0] * (1 - f) * (1 - g) + h[i1, j0] * f * (1 - g) + h[i0, j1] * (1 - f) * g + h[i1, j1] * f * g
def slope(h, px): return (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px), (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px)
def grain(seed):                           # quartz clairs, grains bruns, poussiere : taches rondes de 2 a 6 mm
    fine = spectrum(0., 1, 520, seed); mid = spectrum(.4, 60, 260, seed + 1); g = .55 * fine + .45 * mid; g /= g.std()
    return .11 * g + .10 * np.clip(g - 1.7, 0, 2) - .14 * np.clip(-g - 1.7, 0, 2) + .035 * spectrum(1., 3, 60, seed + 2)
px = SIDE / N; out = np.zeros((3, N, N, 4), np.uint8)
r = ripples(512, 21, 420, 3); bend = spectrum(2.2, 1, 9, 11); r = sample(r, bend * 17, spectrum(2.2, 1, 9, 12) * 12)
r = sample(r, -r * N / 21 * .10, 0)        # dos long au vent, front court
force = .45 + .55 * np.clip(.5 + .45 * spectrum(2., 1, 5, 13), 0, 1)
h0 = r * .0062 * force + spectrum(1.9, 2, 70, 14) * .0035 + spectrum(1.25, 40, 420, 15) * .00055
soft = spectrum(2.05, 2, 160, 21); soft = np.sign(soft) * np.abs(soft) ** 1.12
h1 = soft * .0100 + spectrum(1.3, 25, 420, 22) * .00085
dents = spectrum(1.2, 9, 26, 23); h1 -= .006 * np.clip(dents - .9, 0, 1.6)   # creux de vieux pas a demi combles
# grandes vagues et dunes : autre tirage, cretes pures sans aucun grain (la couche est agrandie 6 a 80 fois)
w = ripples(512, 13, 520, 41); w = sample(w, spectrum(2.4, 1, 7, 42) * 30, spectrum(2.4, 1, 7, 43) * 18); w = sample(w, -w * N / 13 * .11, 0)
h2 = w * .0105 * (.35 + .65 * np.clip(.5 + .5 * spectrum(2.2, 1, 4, 44), 0, 1)) + spectrum(2.6, 1, 6, 45) * .010
for k, h in enumerate((h0, h1, h2)):
    sx, sz = slope(h, px); sx, sz = [np.clip(v, -.95, .95) for v in (sx, sz)]; g = grain(31 + 7 * k) * (k < 2)
    hn = np.clip(.5 + (h - h.mean()) / (h.std() * 6), 0, 1)
    out[k] = np.stack([(sx * .5 + .5), (sz * .5 + .5), hn, np.clip(.5 + g * .5, 0, 1)], -1) * 255 + .5
    print(k, 'pente moyenne %.3f' % np.hypot(sx, sz).mean(), 'hauteur %.1f mm' % (h.std() * 1000))
open(sys.argv[1], 'wb').write(np.array([N, 3], np.uint32).tobytes() + out.tobytes())
if len(sys.argv) > 2:
    L = np.array([.70, .45, .55]); L /= np.linalg.norm(L); sheets = []
    for k in range(3):
        s = (out[k, ..., :2] / 255. - .5) * 2; n = np.stack([-s[..., 0], np.ones((N, N)), -s[..., 1]], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        lit = .42 + 1.15 * np.clip(n @ L, 0, 1); c = np.array([.84, .70, .50]) * lit[..., None] * (1 + (out[k, ..., 3:4] / 255. - .5) * 2); sheets.append(np.clip(c, 0, 1)[:1100, :1100])
    Image.fromarray((np.hstack(sheets) ** (1 / 1.0) * 255).astype(np.uint8)).save(sys.argv[2])
