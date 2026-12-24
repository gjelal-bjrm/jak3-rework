"""Apercu des blocs de roche natifs de l'arene (un exemplaire par prototype, niveau de detail 0)."""
import sys, json
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'models-v1'))
from blender_common import *
OUT = Path(__file__).resolve().parent
faces = json.loads((OUT / 'rocks-native.json').read_text())
groups = defaultdict(list)
for f in faces:
    if f['tree_type'] == 'tie' and f['geom'] == 0: groups[(f['proto'], f['instance'])].append(f)
first = {}
for (p, i), fs in sorted(groups.items()):
    first.setdefault(p, fs)
only = [int(a) for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else None
for p, fs in sorted(first.items()):
    if only and p not in only: continue
    reset()
    m = NativeMesh(f'proto{p}', fs)
    bpy.context.scene.cycles.samples = 12
    render_asset(m.obj, OUT / 'preview' / f'native-proto{p:02d}.png', view=(4, -7, 3), resolution=420)
