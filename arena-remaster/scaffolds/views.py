"""Vues orthographiques rapides (numpy + PIL) de pieces locales. python views.py pieces.npz sortie.png 3 8 10 ..."""
import sys
import numpy as np
from PIL import Image, ImageDraw
def draw(P, T, axes, depth, sign, S=420, cols=None):
    p = P.reshape(-1, 3, 3); a = p[:, :, axes]; lo, hi = P[:, axes].min(0), P[:, axes].max(0); k = (S - 30) / max((hi - lo).max(), 1e-6)
    im = Image.new('RGB', (S, S), (40, 40, 44)); d = ImageDraw.Draw(im)
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    L = np.array([.4, .75, .5]); order = np.argsort(p[:, :, depth].mean(1) * sign)
    for i in order:
        q = (a[i] - lo) * k + 15; sh = .35 + .65 * abs(n[i] @ L); c = tuple(int(v * sh) for v in (cols[i] if cols is not None else (200, 190, 170)))
        d.polygon([(float(x), float(S - y)) for x, y in q], fill=c, outline=None if cols is not None else (20, 20, 20))
    d.text((4, 4), f'{T} {np.round(hi - lo, 1)}', fill=(255, 255, 0)); return im
if __name__ == '__main__':
    z = np.load(sys.argv[1]); ids = sys.argv[3:]; W = Image.new('RGB', (420 * 3, 420 * len(ids)))
    for r, i in enumerate(ids):
        P = z['p' + i]; cols = z['c' + i] if 'c' + i in z else None
        W.paste(draw(P, i + ' xy', [0, 1], 2, 1, cols=cols), (0, 420 * r)); W.paste(draw(P, i + ' zy', [2, 1], 0, 1, cols=cols), (420, 420 * r)); W.paste(draw(P, i + ' xz', [0, 2], 1, 1, cols=cols), (840, 420 * r))
    W.save(sys.argv[2])
