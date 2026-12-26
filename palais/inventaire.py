import json, collections, sys
from commun import *
N = sorted({x[0] for x in json.load(open(R / 'remaster-build/textures-by-level.json', encoding='utf-8'))['waspala']})
F = [f for f in exporte(N, pal=False) if f['geom'] == 0]; print(len(F))
g = collections.defaultdict(list)
for f in F: g[f['tree_type'], f['tree'], f['material']].append(f)
for k, v in sorted(g.items(), key=lambda x: -len(x[1])):
    P = pos(v); a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum() / 2; q = P.reshape(-1, 3); print(k, len(v), 'aire %.0f' % a, q.min(0).round().astype(int), q.max(0).round().astype(int), 'proto', sorted({f['proto'] for f in v})[:6], 'inst', len({(f['proto'], f['instance']) for f in v}))
