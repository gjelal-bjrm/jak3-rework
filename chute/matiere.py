# Matiere de l'eau qui tombe. Une cascade n'est pas faite de traits : l'eau se casse en paquets, chacun en forme de comete (tete ronde
# et dense en bas, longue traine effilochee en haut). Des milliers de paquets de cinq tailles, groupes, sont poses sur un carreau
# de 6 m x 14 m qui se repete sans couture. Deux couches (deux tirages). R masse d'eau, G poussiere de gouttes, B pente en travers, A pente en long.
# python(Blender) chute/matiere.py chute/matiere.rgba [apercu.png]
import sys, numpy as np
from PIL import Image
N = 1024; W, H = 6., 14.; pu, pv = W / N, H / N
fu = np.fft.fftfreq(N, pu)[:, None].T; fv = np.fft.fftfreq(N, pv)[:, None]           # v vers le bas
du = ((np.arange(N) + N // 2) % N - N // 2) * pu; dv = ((np.arange(N) + N // 2) % N - N // 2) * pv; U, V = np.meshgrid(du, dv)
def conv(a, k): return np.fft.ifft2(np.fft.fft2(a) * np.fft.fft2(k)).real
def aniso(rng, su, sv, beta=1.):          # bruit etire : su, sv = taille typique en travers et en long (m)
    K = np.sqrt((fu * su) ** 2 + (fv * sv) ** 2); s = np.fft.fft2(rng.standard_normal((N, N))) * 1. / (1. + K ** 2) ** (.75 * beta + .5)
    v = np.fft.ifft2(s).real; v -= v.mean(); return v / v.std()
def comet(w, l):          # v > 0 : sous la tete ; la traine monte (v < 0) en s'elargissant un peu puis se vide
    up = np.maximum(-V, 0); wide = w * (.75 + .45 * np.minimum(up / l, 1.2)); across = np.exp(-(U / wide) ** 2 * 1.6)
    along = np.where(V > 0, np.exp(-(V / (w * .55)) ** 2 * 2.), np.exp(-up / l * 1.7)); return across * along
def warp(a, x, y):          # deplace l'image de (x, y) metres, lecture bilineaire qui boucle
    i, j = np.meshgrid(np.arange(N), np.arange(N)); u = i + x / pu; v = j + y / pv; a0, b0 = np.floor(u).astype(int), np.floor(v).astype(int); s, t = u - a0, v - b0
    r = lambda dy, dx: a[(b0 + dy) % N, (a0 + dx) % N]
    return (r(0, 0) * (1 - s) + r(0, 1) * s) * (1 - t) + (r(1, 0) * (1 - s) + r(1, 1) * s) * t
def layer(seed):
    rng = np.random.default_rng(seed); h = np.zeros((N, N)); crowd = aniso(rng, 1.6, 5.)
    for w, l, per_m2, weight in ((.42, 3.6, .55, 1.0), (.20, 2.3, 2.4, .80), (.095, 1.35, 11., .62), (.045, .72, 48., .42), (.022, .36, 190., .25)):
        dens = np.exp(.50 * crowd + .35 * np.tanh(h * .8)); dens /= dens.mean(); hits = rng.poisson(dens * per_m2 * pu * pv) * rng.gamma(2.2, .45, (N, N))
        c = conv(hits, comet(w, l)); c = warp(c, aniso(rng, w * 5, l * 1.2) * w * .35, aniso(rng, w * 2.5, l) * l * .12)
        c = c / (1 + .55 * c); h = h * (1 - .35 * c * weight) + c * weight; crowd = .6 * crowd + .5 * (c - c.mean()) / c.std()
    fibre = aniso(rng, .035, .9) * .6 + aniso(rng, .10, 2.2) * .5; relief = h * (1 + .018 * fibre); h = h * (1 + .06 * fibre) + .02 * fibre
    rank = np.empty(N * N); rank[np.argsort(h.ravel(), kind='stable')] = np.linspace(0, 1, N * N); flat = rank.reshape(N, N); z = (h - h.mean()) / h.std()
    mass = np.clip(.5 + z * .19, 0, 1) * .55 + flat * .45          # contraste connu : la moitie de l'image est sous 0,5
    drops = aniso(rng, .016, .030, .6) + .8 * aniso(rng, .05, .12, .8); dust = np.clip(.5 + drops * .2 + (mass - .5) * .35, 0, 1)
    relief = .8 * conv(relief, np.exp(-(U / .022) ** 2 - (V / .07) ** 2) / np.exp(-(U / .022) ** 2 - (V / .07) ** 2).sum()) + .2 * relief      # ecume douce, pas de l'ecorce
    deep = relief / relief.std() * .110; su = (np.roll(deep, -1, 1) - np.roll(deep, 1, 1)) / (2 * pu); sv = (np.roll(deep, -1, 0) - np.roll(deep, 1, 0)) / (2 * pv)
    soft = lambda s: np.tanh(s / 1.6) * .5 + .5
    print('masse %.2f +- %.2f  pente %.2f %.2f' % (mass.mean(), mass.std(), np.abs(su).mean(), np.abs(sv).mean()), flush=True)
    return (np.stack([mass, dust, soft(su), soft(sv)], -1) * 255 + .5).astype(np.uint8)
if __name__ == '__main__':
    out = [layer(11), layer(47)]
    open(sys.argv[1], 'wb').write(np.array([N, 2], np.uint32).tobytes() + b''.join(o.tobytes() for o in out))
    if len(sys.argv) > 2:
        o = np.vstack([out[0]] * 1) / 255.; n = np.stack([-(o[..., 2] - .5) * 2.4, (o[..., 3] - .5) * 2., np.ones(o.shape[:2])], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); s = np.array([-.5, .6, .62]); lit = np.clip(n @ s, 0, 1)
        a = np.clip((o[..., 0] - .30) / .35, 0, 1)[..., None]; c = np.array([.10, .28, .33]) * (1 - a) + a * (np.array([.45, .62, .72]) * (1 - lit[..., None]) + lit[..., None] * np.array([1.05, 1.05, 1.03]))
        Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).resize((900, 2100), Image.LANCZOS).crop((0, 0, 900, 1600)).save(sys.argv[2])
