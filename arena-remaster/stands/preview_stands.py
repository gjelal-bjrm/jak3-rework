"""Apercu des prototypes TIE des tribunes, echafaudages et plaques de l'arene (premier exemplaire, niveau 0)."""
import sys, json
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'models-v1'))
from blender_common import *
OUT = Path(__file__).resolve().parent
faces = json.loads((OUT / 'stands-native.json').read_text())
groups = defaultdict(list)
for f in faces: groups[(f['tree'], f['proto'], f['instance'])].append(f)
first = {}
for (t, p, i), fs in sorted(groups.items()): first.setdefault((t, p), fs)
for (t, p), fs in sorted(first.items()):
    reset()
    m = NativeMesh(f't{t}p{p}', fs)
    bpy.context.scene.cycles.samples = 12
    render_asset(m.obj, OUT / 'preview' / f'native-t{t}-p{p:02d}.png', view=(4, -7, 3), resolution=360)
