"""Installe les appartements v3 (pieces, poses accoudees, runtime.json). python install.py"""
from pathlib import Path
import json, subprocess, sys
HERE = Path(__file__).resolve().parent; INT = HERE.parent; ROOT = HERE.parents[3]
sys.path.insert(0, str(INT)); import install_rooms as old
R = json.loads((HERE / 'rooms.json').read_text(encoding='utf-8'))
W = json.loads(old.DEFAULT_ANCHORS.read_text(encoding='utf-8')); rooms = []
for w in W:
    r = R[w['id']]
    if r.get('joinery'): w['joinery'] = r['mesh']; continue
    rooms.append({'id': w['id'].replace('-room', '-apartment'), 'anchor': w['id'], 'windows': [w['id']] + (['wca-house1-east-room'] if w['id'] == 'wca-house1-west-room' else []),
                  'mesh': r['mesh'], 'scale': [1, 1, 1], 'lamp': r['lamp'], 'window': r['window'], 'box': r['box'], 'actors': r['actors']})
subprocess.run([sys.executable, str(INT / 'install_assets.py'), '--rooms', *['homes-v3/' + r['mesh'] for r in R.values()], '--actors', '../inhabitants/leaning-male', '../inhabitants/leaning-female'], check=True)
text = json.dumps({'schema': 'city-physical-rooms-v3', 'windows': W, 'rooms': rooms}, indent=2) + '\n'
for b in ('data', 'variants/remaster'): (ROOT / b / old.INTERIORS).write_text(text, encoding='utf-8')
h = json.loads((ROOT / 'variant-hashes.json').read_text(encoding='utf-8')); h['remaster'][old.INTERIORS] = old.sha(ROOT / 'variants/remaster' / old.INTERIORS)
(ROOT / 'variant-hashes.json').write_text(json.dumps(h, indent=2) + '\n', encoding='utf-8'); print(len(rooms), 'pieces installees')
