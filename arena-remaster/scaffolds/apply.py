"""Pose les pieces redessinees (pieces.py) a la place des ~1 900 exemplaires d'origine de wasstadb (niveau de detail 0).

Sorties : scaffolds.bin + scaffolds-patch.json (triangles retires, geometrie compacte, matieres neuves) et uv-rest.json
(ancien plaquage des autres niveaux de detail). Puis : python remaster-build/build.py wasstadb
Chaque sommet neuf reprend la couleur (8 heures du jour) du sommet d'origine le plus proche et le mieux oriente.
"""
import json, struct
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from pieces import PIECES
HERE = Path(__file__).resolve().parent; A = HERE.parent
J = json.loads((A / 'uv/wasstadb-native.json').read_text())
inv = {r['instance']: np.array(r['matrix_columns']) for r in J['instance_inventory'] if r['tree_type'] == 'tie' and r['geom'] == 0 and r['tree'] == 0}
by = defaultdict(lambda: defaultdict(list))
for f in J['faces']:
    if f['tree_type'] == 'tie' and f['geom'] == 0 and f['proto'] in PIECES: by[f['proto']][f['instance']].append(f)
names, blocks, remove, total = [], defaultdict(lambda: [[], [], 0]), [], 0
for proto, insts in sorted(by.items()):
    piece = PIECES[proto]().arrays(); ref = None
    for i, fs in insts.items():
        M = inv[i]; R, t = M[:3, :3], M[3, :3]; W = np.array([[v['p'] for v in f['vertices']] for f in fs]).reshape(-1, 3); col = np.array([[v['color'] for v in f['vertices']] for f in fs]).ravel()
        if ref is None:                      # correspondance sommet neuf -> coin d'origine, une fois par prototype
            L = np.linalg.solve(R.T, (W - t).T).T; T = L.reshape(-1, 3, 3); nf = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nf /= np.linalg.norm(nf, axis=1, keepdims=True) + 1e-12; NF = np.repeat(nf, 3, 0); ref = {}
            for m, (p, u, n, tri) in piece.items():
                k = np.empty(len(p), int)
                for a in range(0, len(p), 2000): d = np.linalg.norm(p[a:a + 2000, None] - L[None], axis=2) + 1.6 * (1 - n[a:a + 2000] @ NF.T); k[a:a + 2000] = d.argmin(1)
                ref[m] = k
        draw, group = Counter((f['draw'], f['group']) for f in fs).most_common(1)[0][0]; NI = np.linalg.inv(R).T; flip = np.linalg.det(R) < 0
        for m, (p, u, n, tri) in piece.items():
            nn = n @ NI; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12; name = 'arn-' + m
            if name not in names: names.append(name)
            v = np.empty(len(p), dtype=[('f', '<f4', 8), ('c', '<u4')]); v['f'][:, :3] = p @ R + t; v['f'][:, 3:5] = u; v['f'][:, 5:] = nn; v['c'] = col[ref[m]]
            b = blocks[(draw, group, names.index(name))]; b[0].append(v); b[1].append((tri[:, ::-1] if flip else tri) + b[2]); b[2] += len(p); total += len(tri)
        remove += [{**{k: f[k] for k in ('tree_type', 'geom', 'tree', 'draw', 'group', 'stream_index')}, 'original_positions': [v['p'] for v in f['vertices']]} for f in fs]
    print(proto, len(insts), 'exemplaires', sum(len(q[3]) for q in piece.values()), 'triangles', flush=True)
with open(HERE / 'scaffolds.bin', 'wb') as out:
    for (d, g, x), (vs, ts, nv) in sorted(blocks.items()):
        v, t = np.concatenate(vs), np.concatenate(ts).astype('<u4'); out.write(struct.pack('<5I', d, g, x, len(v), t.size)); out.write(v.tobytes()); out.write(t.tobytes())
tex = json.loads((A.parent / 'materials-v2/arena/new-textures.json').read_text())
(HERE / 'scaffolds-patch.json').write_text(json.dumps({'description': 'Arene : echafaudages redessines', 'remove': remove, 'add': [], 'new_textures': tex,
    'add_bin': [{'geom': 0, 'tree': 0, 'file': str(HERE / 'scaffolds.bin'), 'textures': names}]}, separators=(',', ':')))
uv = json.loads((A / 'uv/uv-patch-wasstadb.json').read_text())
for k in ('remove', 'add'): uv[k] = [f for f in uv[k] if not (f['tree_type'] == 'tie' and f['geom'] == 0)]
(HERE / 'uv-rest.json').write_text(json.dumps(uv, separators=(',', ':')))
print('retires', len(remove), 'poses', total, 'blocs', len(blocks), 'Mo', (HERE / 'scaffolds.bin').stat().st_size >> 20)
