"""Apercu de chaque piece d'origine de l'echafaudage."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'models-v1'))
from blender_common import *
OUT = Path(__file__).resolve().parent / 'preview'; OUT.mkdir(exist_ok=True)
bpy.context.scene.cycles.samples = 8
for name, fs in json.loads((OUT.parent / 'first.json').read_text()).items():
    reset(); m = NativeMesh(name, fs); render_asset(m.obj, OUT / f'{name}.png', view=(4, -7, 3), resolution=360)
