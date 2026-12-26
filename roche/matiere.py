"""Matieres de pierre et de metal, tirees des images generees pour Spargus (city-remaster/environment/masters).
Avant, ces images etaient plaquees a plat et repetees. Ici chacune devient une vraie matiere : raccord sans couture, lumiere peinte
retiree, relief et creux retrouves, puis posee en metres dans le monde (rock_matter.glsl).
Deux couches par matiere, RGBA8 : couleur / moyenne x 0,5 + creux (1 = expose, 0 = fond de fissure) ; pente u, pente v (echelle 1,25), hauteur, libre.
  <python de Blender> roche/matiere.py sortie.rgba|- [apercu.png] [numeros]"""
import sys, numpy as np
from PIL import Image
N = 2048; D = 'city-remaster/environment/masters/'; A = 'city-remaster/staging/market-block-001/project/custom_assets/jak3/texture_replacements/waspala-tfrag/'
#        image, cadrage (haut, bas), cote du carreau (m), relief (m), ombre peinte retiree, doubler en hauteur ; COLOR : part de couleur propre gardee
SOURCES = [(D + 'wascity-ocean-shore-rocks.png', (0, 1), 7.0, .20, .55, 0),          # 0 falaise de gres
           (D + 'wascity-rock-small.png', (0, 1), 4.0, .075, .40, 0),                # 1 roche massive
           (A + 'waspala-cliff-rock-top.png', (0, 1), 4.0, .030, .45, 0),            # 2 dessus use, dalle
           (D + 'wascity-stone-plain-wall-3.png', (0, 1), 5.0, .028, .35, 0),        # 3 enduit ecaille
           (D + 'wascitya-stone-bottom.png', (.565, .995), 3.6, .080, .35, 1),       # 4 moellons
           (D + 'wascity-ditch-wall-top-to-ground.png', (.12, .92), 6.0, .13, .40, 1),   # 5 gres rouge en bancs
           (D + 'wascity-metal-dirty.png', (0, 1), 4.0, .006, .20, 1),               # 6 metal peint use
           (D + 'wascity-ground-2-ditch-04.png', (0, 1), 4.0, .050, .40, 0)]         # 7 terre et cailloux
COLOR = [.65, .8, .9, .35, .35, .5, .9, .8]
def lum(c): return c @ np.array([.2126, .7152, .0722])
def join(b_, a_, k):                        # colle a_ apres b_ : couture qui suit le dessin (chemin de moindre difference)
    H = len(a_); a, b = a_[:, :k], b_[:, -k:]; cost = ((np.sqrt(a) - np.sqrt(b)) ** 2).sum(-1) + .02 * np.abs(np.linspace(-1, 1, k)) ** 4
    acc = np.vstack([cost, cost])
    for y in range(1, len(acc)):
        p = np.pad(acc[y - 1], 1, constant_values=1e9); acc[y] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
    path = np.zeros(2 * H, int); path[-1] = acc[-1].argmin()
    for y in range(2 * H - 2, -1, -1): x = path[y + 1]; lo = max(x - 1, 0); path[y] = lo + acc[y, lo:x + 2].argmin()
    cut = np.roll(path[H // 2:H // 2 + H], H // 2)[:, None]; w = np.clip((np.arange(k)[None] - cut) / 6. + .5, 0, 1)[..., None]
    return b * (1 - w) + a * w
def seam(im): W = im.shape[1]; k = int(W * .20); return np.concatenate([join(im, im, k), im[:, k:W - k]], 1)      # repetition gauche-droite
def seam_v(im): return seam(im.transpose(1, 0, 2)).transpose(1, 0, 2)
def stack(a, b): k = int(len(a) * .18); t = lambda x: x.transpose(1, 0, 2); return np.vstack([a[:-k], t(join(t(a), t(b), k)), b[k:]])
def load(k):
    path, (t, b), side, relief, unlit, twice = SOURCES[k]; im = np.asarray(Image.open(path).convert('RGB')).astype(np.float64) / 255; H = len(im); im = im[int(t * H):int(b * H)] ** 2.2
    im = seam(im)
    if twice: im = stack(im, np.roll(im, im.shape[1] * 38 // 100, 1))
    im = seam_v(im)
    pad = 24; big = np.pad(im, ((pad, pad), (pad, pad), (0, 0)), mode='wrap'); h, w = im.shape[:2]; out = []
    for c in range(3):
        o = Image.fromarray(big[..., c].astype(np.float32)).resize((N, N), Image.BICUBIC, box=(pad, pad, pad + w, pad + h)); out.append(np.asarray(o))
    return np.clip(np.stack(out, -1), .002, 1)[::-1].astype(np.float64)              # ligne 0 = bas
fx = np.fft.fftfreq(N, 1 / N); fy = np.fft.rfftfreq(N, 1 / N); KY, KX = np.meshgrid(fx, fy, indexing='ij'); K = np.hypot(KX, KY)
def blur(h, px): return np.fft.irfft2(np.fft.rfft2(h) * np.exp(-2 * (np.pi * K * px / N) ** 2), (N, N))
def noise(beta, lo, hi, seed):
    s = np.fft.rfft2(np.random.default_rng(seed).standard_normal((N, N))); a = np.where(K > 0, np.maximum(K, 1e-6) ** -beta, 0) * np.exp(-(lo / np.maximum(K, 1e-6)) ** 4) * np.exp(-(K / hi) ** 4)
    v = np.fft.irfft2(s * a, (N, N)); return v / v.std()
def pack(k):
    path, _, side, relief, unlit, _ = SOURCES[k]; px = side / N; im = load(k); L = np.log(lum(im)); L -= L.mean()
    # hauteur : le sombre est en creux ; chaque taille de detail pese selon sa largeur, les tres larges taches (couleur) presque pas
    h = np.zeros((N, N)); last = L
    for s, w in ((1.5, .10), (3, .20), (6, .36), (12, .62), (25, 1.), (50, 1.35), (100, 1.3), (200, .8)): b = blur(L, s); d = last - b; h += w * np.tanh(d / (2.2 * d.std())) * 2.2 * d.std(); last = b
    h = h / h.std() * relief * .28; h += noise(1.1, 150, 1000, 7 + k) * relief * .0022       # grain plus fin que l'image
    ao = np.zeros((N, N))
    for m, w in ((8, .30), (28, .40), (100, .40)): d = (h - blur(h, m)) / (m * px); ao += w * np.clip(d * 1.7, -1.3, .45)
    hole = np.clip(.76 + ao * .8, 0, 1)
    # couleur : ombres peintes retirees (elles viennent maintenant du relief), taches geantes attenuees pour ne pas voir la repetition
    wide = blur(L, 260); flat = np.exp(-(L - wide) * unlit - wide * .75)[..., None]; c = im * flat; c = c / c.reshape(-1, 3).mean(0); chroma = c / lum(c)[..., None]; big = np.stack([blur(chroma[..., i], 260) for i in range(3)], -1); c = c * (1 + .5 * (1 / big - 1))
    c = lum(c)[..., None] * (1 - COLOR[k]) + c * COLOR[k]; c *= 1 + 0.035 * noise(.9, 180, 1000, 40 + k)[..., None]; c = c / c.reshape(-1, 3).mean(0)
    sv = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px); su = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); m = np.hypot(su, sv); f = np.where(m > .5, (.5 + .75 * (1 - np.exp(-(m - .5) / .75))) / np.maximum(m, 1e-6), 1)
    print(k, path.split('/')[-1], 'pente %.2f' % m.mean(), 'relief %.1f cm' % (h.std() * 100), 'creux %.2f' % hole.mean(), 'contraste %.2f' % lum(c).std(), flush=True)
    a = np.concatenate([np.clip(c * .5, 0, 1), hole[..., None]], -1); b = np.stack([su * f / 1.25 * .5 + .5, sv * f / 1.25 * .5 + .5, np.clip(.5 + h / (h.std() * 6), 0, 1), np.ones((N, N))], -1)
    return [(x * 255 + .5).astype(np.uint8) for x in (a, b)], im.reshape(-1, 3).mean(0)
if __name__ == '__main__':
    todo = [int(c) for c in sys.argv[3].split(',')] if len(sys.argv) > 3 else range(len(SOURCES))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex: out = list(ex.map(pack, todo))
    if sys.argv[1] != '-': open(sys.argv[1], 'wb').write(np.array([N, 2 * len(SOURCES)], np.uint32).tobytes() + b''.join(l.tobytes() for o, _ in out for l in o))
    if len(sys.argv) > 2:
        S = np.array([-.55, .55, .63]); S /= np.linalg.norm(S); sheets = []
        for (a, b), mean in out:
            a = a / 255.; s = (b[..., :2] / 255. - .5) * 2.5; n = np.stack([-s[..., 0], -s[..., 1], np.ones((N, N))], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); lit = .42 + .95 * np.clip(n @ S, 0, 1)
            c = mean * 1.6 * a[..., :3] * 2 * (lit * (.35 + .80 * a[..., 3]))[..., None]; c = np.roll(np.clip(c, 0, 1) ** (1 / 2.2), (N // 2, N // 2), (0, 1)); sheets.append(c[::-1][::2, ::2])      # decale : la couture est au milieu
        rows = [np.hstack(sheets[i:i + 4] + [np.zeros((N // 2, N // 2, 3))] * (4 - len(sheets[i:i + 4]))) for i in range(0, len(sheets), 4)]
        Image.fromarray((np.vstack(rows) * 255).astype(np.uint8)).save(sys.argv[2])
