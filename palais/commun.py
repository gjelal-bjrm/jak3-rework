"""Palais de Spargus : lecture de la geometrie d'ORIGINE (jeu non modifie) et outils communs."""
import json, hashlib, subprocess, collections, numpy as np, pickle
from pathlib import Path
R = Path(__file__).resolve().parents[1]; G = R / 'palais/geo'; G.mkdir(exist_ok=True)
BRIDGE = R / 'engine-build/bin/Release/palace_mesh_bridge.exe'
SRC = (R / '../../active/jak3/data/out/jak3/fr3/waspala.fr3').resolve()
def exporte(noms, types=('tfrag', 'tie', 'shrub'), pal=True, src=SRC):
    b = src.read_bytes(); s = {'level': src.name.split('-')[0].split('.')[0], 'with_palettes': pal, 'source_fr3': {'path': str(src), 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}, 'materials': noms, 'tree_types': list(types)}
    k = hashlib.md5(json.dumps(s).encode()).hexdigest()[:8]; c = G / f'cache-{k}.pkl'
    if c.exists(): return pickle.load(open(c, 'rb'))
    p = G / f'sel-{k}.json'; e = G / f'exp-{k}.json'; p.write_text(json.dumps(s))
    r = subprocess.run([str(BRIDGE), '--export-selected', str(src), str(p), str(e)], capture_output=True, text=True); assert r.returncode == 0, r.stderr[-600:] + r.stdout[-600:]
    F = json.load(open(e))['faces']; e.unlink(); p.unlink(); pickle.dump(F, open(c, 'wb')); return F
def pos(F): return np.array([[v['p'] for v in f['vertices']] for f in F])
def composantes(F, pas=2):
    par = {}
    def t(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    K = [[tuple(round(c, pas) for c in v['p']) for v in f['vertices']] for f in F]
    for a, b, c in K: par[t(a)] = t(b); par[t(b)] = t(c)
    o = collections.defaultdict(list)
    for f, k in zip(F, K): o[t(k[0])].append(f)
    return list(o.values())
