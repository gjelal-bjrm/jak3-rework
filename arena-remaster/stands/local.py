"""Tribunes et trone (wasstada) dans leur repere propre -> pieces-t<arbre>.npz ; memes conventions que scaffolds/local.py"""
import json, pickle
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; A = HERE.parent
J = json.loads((A / 'objects/wasstada-all-native.json').read_text())
inv = {(r['tree'], r['instance']): np.array(r['matrix_columns']) for r in J['instance_inventory'] if r['tree_type'] == 'tie' and r['geom'] == 0}
by = defaultdict(lambda: defaultdict(list))
for f in J['faces']:
    if f['tree_type'] == 'tie' and f['geom'] == 0 and 'rock' not in f['material']: by[(f['tree'], f['proto'])][f['instance']].append(f)
pickle.dump({k: dict(v) for k, v in by.items()}, open(HERE / 'faces.pkl', 'wb')); pickle.dump(inv, open(HERE / 'inv.pkl', 'wb'))
out = {}
for (tree, proto), insts in sorted(by.items()):
    ref, bad, scales, area = None, 0, [], 0
    for i, fs in insts.items():
        M = inv[(tree, i)]; R, t = M[:3, :3], M[3, :3]; P = np.array([[v['p'] for v in f['vertices']] for f in fs]).reshape(-1, 3)
        L = np.linalg.solve(R.T, (P - t).T).T; scales.append(np.linalg.norm(R, axis=1)); q = P.reshape(-1, 3, 3); area += np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum() / 2
        if ref is None: ref = L
        elif ref.shape != L.shape or np.abs(ref - L).max() > .01: bad += 1
    k = f'{tree}_{proto}'; out['p' + k] = ref; s = np.array(scales)
    print(k, 'ex', len(insts), 'm2', int(area), 'echelle', s.min(0).round(2), s.max(0).round(2), 'differents', bad, 'min', ref.min(0).round(2), 'max', ref.max(0).round(2))
np.savez(HERE / 'pieces.npz', **out)
