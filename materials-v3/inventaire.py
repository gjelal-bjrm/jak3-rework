"""Inventaire de toutes les textures de decor hors Spargus et desert : surface, metres par repetition, transparence.
<python Blender> materials-v3/inventaire.py  ->  materials-v3/inventaire.json (cache par niveau dans qa/inv/w/). Rien n'est publie."""
import json, os, subprocess, glob, collections, numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); os.makedirs('qa/inv/w', exist_ok=True)
FR3 = '../../active/jak3/data/out/jak3/fr3/'; SKIP = ('desert', 'wascity', 'wasstad', 'waswide', 'wasdoors', 'waspala', 'wasintro', 'comb')
def one(l):
    out = f'qa/inv/w/{l}.json'
    if os.path.exists(out): return l, json.load(open(out))
    sel, tmp = f'qa/inv/w/sel-{l}.json', f'qa/inv/w/tmp-{l}.json'
    json.dump({'level': l, 'tree_types': ['tie', 'tfrag', 'shrub'], 'geoms': [0]}, open(sel, 'w'))
    subprocess.run([os.path.abspath('engine-build/bin/Release/palace_mesh_bridge.exe'), '--export-selected', FR3 + l + '.fr3', sel, tmp], capture_output=True)
    if not os.path.exists(tmp): return l, None
    T = {}
    for f in json.load(open(tmp))['faces']:
        P = np.array([v['p'] for v in f['vertices']]); U = np.array([v['uv'][:2] for v in f['vertices']]); a = float(np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) / 2)
        t = T.setdefault(f['material'], [0, 0, [], [0, None], {}]); t[0] += a; t[1] += 1; t[4][f.get('tree_type', '?')] = 1
        du = abs(float(np.linalg.det(U[1:] - U[0]))) / 2
        if len(t[2]) < 400 and du > 1e-7: t[2].append((a / du) ** .5)
        if a > t[3][0]: t[3] = [a, P.mean(0).round(0).tolist()]
    R = {m: {'a': round(t[0]), 'n': t[1], 'rep': round(float(np.median(t[2])), 2) if t[2] else 0, 'at': t[3][1], 'arbres': list(t[4])} for m, t in T.items()}
    os.remove(tmp); os.remove(sel); json.dump(R, open(out, 'w')); return l, R
if __name__ == '__main__':
    L = sorted(p for p in (os.path.basename(f)[:-4] for f in glob.glob(FR3 + '*.fr3')) if p != 'GAME' and not p.startswith(SKIP))
    M = {}
    with ProcessPoolExecutor(4) as ex:
        for l, R in ex.map(one, L):
            for m, r in (R or {}).items():
                e = M.setdefault(m, {'a': 0, 'niveaux': {}, 'rep': r['rep'], 'arbres': []}); e['a'] += r['a']; e['niveaux'][l] = [r['a'], r['at']]; e['arbres'] = sorted(set(e['arbres']) | set(r['arbres']))
    tex = {os.path.basename(p)[:-4]: p for p in glob.glob('../../active/jak3/data/decompiler_out/jak3/textures/*/*.png')}
    for m, e in M.items():
        if m in tex:
            im = Image.open(tex[m]).convert('RGBA'); a = np.asarray(im); e['taille'] = im.size; e['alpha'] = round(float((a[..., 3] < 100).mean()), 3); e['png'] = tex[m]
            c = a[..., :3].reshape(-1, 3).mean(0); e['moy'] = [int(x) for x in c]
    json.dump(M, open('materials-v3/inventaire.json', 'w'), indent=0); print(len(L), 'niveaux', len(M), 'textures', sum(e['a'] for e in M.values()))
