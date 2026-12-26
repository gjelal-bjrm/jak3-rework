"""Ce qui entoure une fontaine : <python> fontaines/inventaire.py niveau x z rayon matiere..."""
import json, subprocess, collections, sys, tempfile
from pathlib import Path
R = Path(__file__).resolve().parents[1]; l, cx, cz, ray = sys.argv[1], *map(float, sys.argv[2:5]); T = Path(tempfile.mkdtemp())
s = json.load(open(R / f'fontaines/geo/sel-{l}.json')); s['materials'] = sys.argv[5:]; s['tree_types'] = ['tie', 'tfrag', 'shrub']; json.dump(s, open(T / 's.json', 'w'))
r = subprocess.run([str(R / 'engine-build/bin/Release/palace_mesh_bridge.exe'), '--export-selected', str(R / f'remaster-build/bases/{l}.fr3'), str(T / 's.json'), str(T / 'e.json')], capture_output=True, text=True); print(l, r.returncode, r.stderr[-200:])
G = collections.defaultdict(list); C = collections.Counter()
for f in json.load(open(T / 'e.json'))['faces']:
    c = [sum(v['p'][i] for v in f['vertices']) / 3 for i in range(3)]; k = (f['tree_type'], f['geom'], f['tree'], f['proto'], f['material']); C[k] += 1
    if ((c[0] - cx)**2 + (c[2] - cz)**2)**.5 < ray: G[k].append(f)
for k, n in C.items(): print('total', k, n)
for k, v in G.items():
    d = [((q['p'][0] - cx)**2 + (q['p'][2] - cz)**2)**.5 for f in v for q in f['vertices']]; y = [q['p'][1] for f in v for q in f['vertices']]; print('  pres', k, len(v), 'r', round(min(d), 2), round(max(d), 2), 'y', round(min(y), 2), round(max(y), 2))
