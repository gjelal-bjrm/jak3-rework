"""Inventaire des pieces TIE de l'echafaudage (wasstadb), niveau de detail 0 : exemplaires, taille, matieres."""
import json, pickle
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
A = Path(__file__).resolve().parents[1]
J = json.loads((A / 'uv/wasstadb-native.json').read_text()); F = J['faces']
print(len(F), Counter((f['tree_type'], f['geom'], f['tree']) for f in F))
g = defaultdict(list)
for f in F: g[(f['tree_type'], f['geom'], f['tree'], f['proto'])].append(f)
first = {}
for k, fs in sorted(g.items()):
    if k[1] != 0: continue
    inst = Counter(f['instance'] for f in fs); i0 = fs[0]['instance']; one = [f for f in fs if f['instance'] == i0]
    q = np.array([[v['p'] for v in f['vertices']] for f in one]).reshape(-1, 3); P = np.array([[v['p'] for v in f['vertices']] for f in fs]).reshape(-1, 3)
    area = sum(np.linalg.norm(np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0]))) / 2 for t in ([v['p'] for v in f['vertices']] for f in fs))
    print(k, 'ex', len(inst), 'tri', len(one), 'taille', np.round(np.ptp(q, 0), 1), 'y', round(P[:, 1].min(), 1), round(P[:, 1].max(), 1), 'm2', int(area), dict(Counter(f['material'][5:] for f in one)))
    first[f'{k[0]}-t{k[2]}-p{k[3]:02d}'] = one
json.dump(first, open(Path(__file__).with_name('first.json'), 'w'))
