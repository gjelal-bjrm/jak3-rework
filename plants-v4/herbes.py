"""Herbes en grands polygones plats (roseaux du bidonville, des fermes, du nouveau quartier, de la mine C) -> vrais brins.

  <python de Blender> plants-v4/herbes.py [niveau…]

Pour chaque niveau : export de l'herbe d'origine, desert-remaster/plants/author_grass.py (meme place, meme hauteur, meme lumiere),
patch dans plants-v4/geo/, inscription dans remaster-build/geometry.json. Ensuite : python remaster-build/build.py <niveaux>."""
from pathlib import Path
import hashlib, json, os, subprocess, sys
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]; HERE = ROOT / 'plants-v4'; GEO = HERE / 'geo'; GEO.mkdir(exist_ok=True)
BRIDGE = ROOT / 'engine-build/bin/Release/palace_mesh_bridge.exe'; BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
# niveau : [(texture d'origine, nom du brin, densite, largeur)]
JOBS = {'ctysluma': [('city-slum-cattail-grass', 'roseau-bidonville', 2.2, 1.0)], 'ctyfarma': [('city-farm-cattail-grass', 'roseau-ferme', 1.2, 1.1)],
        'ctyfarmb': [('city-farm-cattail-grass', 'roseau-ferme', 1.2, 1.1)], 'mhcitya': [('city-farm-cattail-grass', 'roseau-ferme', 1.2, 1.1)],
        'ctyslumb': [('cityslumc-grass', 'herbe-quartier', 2., .9)], 'ctyslumc': [('cityslumc-grass', 'herbe-quartier', 2., .9)],
        'slumbset': [('cityslumc-grass', 'herbe-quartier', 2., .9)], 'minec': [('minc-grass-ill-01', 'herbe-mine', 1.8, .9)]}
# teintes pointe / milieu / pied, reprises des images d'origine
COL = {'roseau-bidonville': ((196, 190, 132), (160, 158, 104), (112, 100, 72)), 'roseau-ferme': ((176, 176, 74), (128, 152, 58), (74, 104, 44)),
       'herbe-quartier': ((150, 186, 86), (98, 142, 58), (50, 82, 30)), 'herbe-mine': ((122, 124, 94), (78, 82, 58), (40, 40, 30))}


def blade(name):
    W, H = 64, 256; v = np.linspace(0, 1, H)[:, None, None]; u = np.linspace(-1, 1, W)[None, :, None]; tip, mid, base = (np.array(c, float) for c in COL[name]); rng = np.random.default_rng(5)
    c = np.where(v < .5, tip + (mid - tip) * v * 2, mid + (base - mid) * (v - .5) * 2) * np.ones((H, W, 1))
    c *= 1 + .13 * u + .14 * np.exp(-(u / .10) ** 2) - .12 * np.abs(u) ** 3                       # pli central, un cote a l'ombre
    c *= 1 + .05 * np.convolve(rng.normal(0, 1, W), np.ones(3) / 3, 'same')[None, :, None] + .02 * rng.normal(0, 1, (H, W, 1))
    q = np.dstack([np.clip(c, 0, 255).astype(np.uint8), np.full((H, W), 255, np.uint8)]); (HERE / f'{name}.rgba').write_bytes(q.tobytes()); Image.fromarray(q).save(HERE / f'{name}.png')


for name in COL: blade(name)
reg = ROOT / 'remaster-build/geometry.json'; g = json.loads(reg.read_text())
for level in sys.argv[1:] or JOBS:
    base = ROOT / 'remaster-build/bases' / f'{level}.fr3'; patches = []
    for tex, blade_name, dens, width in JOBS[level]:
        sel = GEO / f'sel-{level}.json'; exp = GEO / f'{level}-orig.json'; out = GEO / f'{level}-{blade_name}-patch.json'
        sel.write_text(json.dumps({'level': level, 'source_fr3': {'path': str(base), 'sha256': hashlib.sha256(base.read_bytes()).hexdigest(), 'bytes': base.stat().st_size}, 'materials': [tex], 'tree_types': ['shrub']}))
        r = subprocess.run([str(BRIDGE), '--export-selected', str(base), str(sel), str(exp)], capture_output=True, text=True, errors='replace')
        if r.returncode: sys.exit(f'{level} : export {r.stdout[-600:]} {r.stderr[-600:]}')
        env = dict(os.environ, HERBE=tex, BRIN=f'{blade_name}-v1', BRIN_FICHIER=str(HERE / blade_name), DENSITE=str(dens), LARGEUR=str(width), ETAGES='0,.55,1' if 'farm' in level else '0,.35,.7,1')
        r = subprocess.run([BLENDER, '--background', '--python', str(ROOT / 'desert-remaster/plants/author_grass.py'), '--', str(exp), str(out)], capture_output=True, text=True, errors='replace', env=env)
        print(level, '\n'.join(l for l in r.stdout.splitlines() if 'Enregistre' in l) or (r.stdout[-1500:] + r.stderr[-800:]), flush=True)
        if 'Enregistre' not in r.stdout: sys.exit(1)
        patches.append(str(out.relative_to(ROOT)).replace('\\', '/')); exp.unlink()
    if level in g: g[level]['patches'] = [p for p in g[level]['patches'] if 'plants-v4/geo' not in p] + patches
    else: g[level] = {'base': f'remaster-build/bases/{level}.fr3', 'patches': patches}
reg.write_text(json.dumps(g, indent=1))
