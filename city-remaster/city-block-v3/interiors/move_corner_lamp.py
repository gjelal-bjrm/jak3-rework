"""Eloigne la lampe suspendue des tetes dans la piece d'angle de l'entree de Spargus (habitants agrandis de 20 %).

Deplace les sommets de la lampe et la source de lumiere ; relancer ne change plus rien.
"""
import hashlib, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
REL = 'custom_assets/jak3/city-interiors/'
OLD, NEW = np.array([.55, -1.70], np.float32), np.array([-.72, -2.25], np.float32)      # x, z
HASHES = ROOT / 'variant-hashes.json'
hashes = json.loads(HASHES.read_text(encoding='utf-8'))

for base in ('variants/remaster', 'data'):
    folder = ROOT / base / REL
    meta = json.loads((folder / 'corner-conversation.json').read_text(encoding='utf-8'))
    path = folder / meta['binary']; v = np.fromfile(path, np.float32).reshape(-1, 12); moved = 0
    for d in meta['draws']:
        if meta['materials'][d['material']]['name'] not in ('dark bronze', 'lamplight glass', 'copper bindings'): continue
        p = v[d['first']:d['first'] + d['count']]
        near = (np.abs(p[:, 0] - OLD[0]) < .3) & (np.abs(p[:, 2] - OLD[1]) < .3) & (p[:, 1] > 2.35)
        p[near, 0] += NEW[0] - OLD[0]; p[near, 2] += NEW[1] - OLD[1]; moved += int(near.sum())
    if moved:
        path.write_bytes(v.tobytes()); meta['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        (folder / 'corner-conversation.json').write_text(json.dumps(meta), encoding='utf-8')
    run = json.loads((folder / 'runtime.json').read_text(encoding='utf-8'))
    for room in run['rooms']:
        if room['mesh'] == 'corner-conversation': room['lamp'] = [float(NEW[0]), 2.62, float(NEW[1])]
    (folder / 'runtime.json').write_text(json.dumps(run, indent=1), encoding='utf-8')
    print(base, moved, 'sommets deplaces')

for name in ('corner-conversation.bin', 'corner-conversation.json', 'runtime.json'):
    hashes['remaster'][REL + name] = hashlib.sha256((ROOT / 'variants/remaster' / REL / name).read_bytes()).hexdigest()
HASHES.write_text(json.dumps(hashes, indent=2) + '\n', encoding='utf-8')
