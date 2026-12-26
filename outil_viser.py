"""Quelle matiere se trouve sous un pixel ? outil_viser.py oeil cible px py [fichier.fr3 ...]   (oeil et cible : x,y,z comme dans qa_vues)"""
import sys, json, hashlib, subprocess, tempfile, numpy as np
from pathlib import Path
R = Path(__file__).resolve().parent; B = R / 'engine-build/bin/Release/palace_mesh_bridge.exe'
o, c = (np.array([float(x) for x in a.split(',')]) for a in sys.argv[1:3]); px, py = float(sys.argv[3]), float(sys.argv[4]); fs = sys.argv[5:]
F = c - o; F /= np.linalg.norm(F); D = np.cross(F, [0, 1, 0]); D /= np.linalg.norm(D); U = np.cross(D, F)
import os; t = np.tan(np.radians(float(os.environ.get('FOV', 65)) / 2)); d = F + D * (px - 960) / 960 * t + U * (540 - py) / 960 * t; d /= np.linalg.norm(d); loin = 150
a, b = np.minimum(o, o + d * loin), np.maximum(o, o + d * loin)
for f in fs:
    f = Path(f); raw = f.read_bytes(); s = {'with_palettes': False, 'geoms': [0], 'source_fr3': {'path': str(f.resolve()), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}, 'bounds_xz_m': [a[0], b[0], a[2], b[2]]}
    w = Path(tempfile.mkdtemp()); (w / 's.json').write_text(json.dumps(s)); r = subprocess.run([str(B), '--export-selected', str(f), str(w / 's.json'), str(w / 'e.json')], capture_output=True, text=True)
    if r.returncode: print(r.stderr[-300:]); continue
    G = json.load(open(w / 'e.json'))['faces']; P = np.array([[v['p'] for v in g['vertices']] for g in G]); e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; h = np.cross(d, e2); det = (e1 * h).sum(1); det[abs(det) < 1e-12] = 1e-12; q = o - P[:, 0]; u = (q * h).sum(1) / det; k = np.cross(q, e1); v = (k @ d) / det; T = (e2 * k).sum(1) / det
    ok = np.nonzero((u >= 0) & (v >= 0) & (u + v <= 1) & (T > .1))[0]
    for i in ok[T[ok].argsort()][:5]: g = G[i]; print(f.stem, f"{T[i]:.1f} m", g['material'], g['tree_type'], 'proto', g['proto'], 'inst', g['instance'], 'draw', g['draw'], (o + d * T[i]).round(1))
