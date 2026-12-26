"""Compile le moteur, copie les shaders modifies et installe (jeu ferme). python installer_moteur.py [--shaders]"""
import filecmp, shutil, subprocess, sys
from pathlib import Path
from qa_tour import close
ROOT = Path(__file__).resolve().parent; S = 'game/graphics/opengl_renderer/shaders'
if '--shaders' not in sys.argv:
    r = subprocess.run([sys.executable, 'liquids-v3/build_engine.py'], cwd=ROOT, capture_output=True, text=True, errors='replace')
    if r.returncode or 'FAILED' in r.stdout: sys.exit('\n'.join(l for l in (r.stdout + r.stderr).splitlines() if 'error' in l.lower())[:3000] or r.stderr[-2000:])
close()
src, dst = ROOT / 'engine-src' / S, ROOT / 'data' / S
ref = ROOT / 'variants/remaster' / S     # data/ contient la derniere variante lancee (parfois l'original) : ne pas s'y fier
names = [f.name for f in src.iterdir() if f.is_file() and not ((ref / f.name).exists() and filecmp.cmp(f, ref / f.name, shallow=False))]
listed = (ROOT / 'variant-files.json').read_text(encoding='utf-8')
oublies = [n for n in names if f'{S}/{n}' not in listed and (not (dst / n).exists() or (src / n).read_text(encoding='utf-8').split() != (dst / n).read_text(encoding='utf-8').split())]
if oublies: print('ATTENTION, shaders modifies mais pas inscrits (copier dans data/ puis sync_variant.py) :', ', '.join(oublies))
names = [n for n in names if f'{S}/{n}' in listed]
for n in names: shutil.copy2(src / n, dst / n)          # tout copier d'abord : la synchronisation verifie l'ensemble
if names: subprocess.run([sys.executable, 'sync_variant.py', *(f'{S}/{n}' for n in names)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
print('shaders :', ', '.join(names) or 'aucun')
if '--shaders' not in sys.argv: subprocess.run([sys.executable, 'update_runtime.py'], cwd=ROOT, check=True)
