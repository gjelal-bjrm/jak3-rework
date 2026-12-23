"""Pieces dans leur repere propre : bornes, echelle des exemplaires, regularite de l'ordre des triangles -> pieces.npz"""
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
A = Path(__file__).resolve().parents[1]
J = json.loads((A / 'uv/wasstadb-native.json').read_text())
inv = {(r['geom'], r['instance']): np.array(r['matrix_columns']) for r in J['instance_inventory'] if r['tree_type'] == 'tie' and r['tree'] == 0}
by = defaultdict(lambda: defaultdict(list))
for f in J['faces']:
    if f['tree_type'] == 'tie' and f['geom'] == 0: by[f['proto']][f['instance']].append(f)
out = {}
for proto, insts in sorted(by.items()):
    scales, errs, ref, bad = [], [], None, 0
    for i, fs in insts.items():
        M = inv[(0, i)]; R, t = M[:3, :3], M[3, :3]          # colonnes : axes locaux dans le monde
        P = np.array([[v['p'] for v in f['vertices']] for f in fs]).reshape(-1, 3)
        L = np.linalg.solve(R.T, (P - t).T).T
        scales.append(np.linalg.norm(R, axis=1))
        if ref is None: ref = L; mats = [f['material'][5:] for f in fs]; uv = np.array([[v['uv'] for v in f['vertices']] for f in fs]).reshape(-1, 2)
        elif ref.shape != L.shape: bad += 1
        else: errs.append(np.abs(ref - L).max())
    s = np.array(scales); u = np.unique(np.round(ref, 2), axis=0)
    print(proto, 'ex', len(insts), 'echelle', s.min(0).round(4), s.max(0).round(4), 'ecart', np.round(max(errs or [0]), 4), 'differents', bad,
          'min', ref.min(0).round(4), 'max', ref.max(0).round(4), 'pts', len(u))
    out[f'p{proto}'] = ref; out[f'm{proto}'] = np.array(mats); out[f'u{proto}'] = uv
np.savez(Path(__file__).with_name('pieces.npz'), **out)
