"""Deux simulations -> boucle sans couture : R voile de flamme, G coeur (combustible), B chaleur, A profondeur. <python> feu/atlas.py proj1 proj2 sortie"""
import numpy as np, sys, struct
from PIL import Image
DEB, BOUCLE, FONDU = 28, 84, 12; W, H = 192, 288; out = []
for f in sys.argv[1:3]:
    d = np.load(f); a = {k: d[k].astype(np.float32)[DEB:DEB + BOUCLE + FONDU] for k in 'HFTZ'}; print({k: float(v.max()) for k, v in a.items()}, a['H'].shape)
    n = np.stack([1 - np.exp(-a['H'] * 5.5), 1 - np.exp(-a['F'] * 7.), np.clip(a['T'] / 2.6, 0, 1), np.clip(a['Z'], 0, 1)], -1)
    for i in range(FONDU): t = (i + .5) / FONDU; t = t * t * (3 - 2 * t); n[i] = n[i] * t + n[BOUCLE + i] * (1 - t)
    for im in n[:BOUCLE]:
        c = [np.asarray(Image.fromarray(im[::-1, :, k]).resize((W, H), Image.BICUBIC)) for k in range(4)]; out.append(np.stack(c, -1))
A = (np.clip(np.array(out), 0, 1) * 255 + .5).astype(np.uint8); print(A.shape)
open(sys.argv[3], 'wb').write(struct.pack('<4I', W, H, len(A), BOUCLE) + A.tobytes())
