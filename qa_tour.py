"""Tour de controle : lance les lieux DU LANCEUR (lanceur.pyw, memes arguments que ses boutons et que les .cmd) et
capture ce que voit le joueur (camera du jeu, derriere Jak) a plusieurs heures, jeu d'origine et remaster.

  python qa_tour.py <nom> lieu1,lieu2 [--hours 6.5,13,18.5,22] [--only remaster|original] [--weather pluie]
      lieu : nom de scene (arena, palace, city...) ou « plage » ; « tous » = tout le lanceur
Planches : qa/tour-<nom>-<lieu>.png (une ligne par heure : origine a gauche, remaster a droite).
"""
import argparse, ast, atexit, os, shutil, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent
QA = ROOT / 'qa'
BLENDER_PY = r'C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe'


def places():
    tree = ast.parse((ROOT / 'lanceur.pyw').read_text(encoding='utf-8'))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and node.targets[0].id == 'PLACES':
            from lieux_suite import SUITE
            fixed = [ast.literal_eval(e) for e in node.value.elts if not isinstance(e, ast.Starred)]
            for label, args in fixed + [(n, ['--scene', s]) for s, _, n in SUITE]:
                key = 'plage' if '--viewpoint' in args else args[args.index('--scene') + 1]
                out[key] = (label, args)
    return out


LOCK = QA / 'jeu-de-test.lock'


def alive(pid):
    out = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True, text=True, errors='replace').stdout
    return 'python' in out.lower()


def reserve(timeout=1500):
    """Un seul test a la fois : deux lancements simultanes se fermaient le jeu l'un a l'autre."""
    start = time.time()
    while True:
        try:
            with open(LOCK, 'x') as f: f.write(str(os.getpid()))
            atexit.register(lambda: LOCK.unlink(missing_ok=True)); return
        except FileExistsError:
            owner = LOCK.read_text().strip()
            if owner == str(os.getpid()): return
            if owner and not alive(owner): LOCK.unlink(missing_ok=True); continue
            if time.time() - start > timeout: sys.exit(f'un autre test occupe le jeu (processus {owner})')
            time.sleep(2)


def close():
    reserve()
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(ROOT / 'fermer-jeu-de-test.ps1')])
    if r.returncode == 2: sys.exit("partie de l'utilisateur en cours : controle arrete")
    time.sleep(1)
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(ROOT / 'nettoyer-goalc.ps1')])
    time.sleep(2)


def visit(variant, key, args, hours, weather, name):
    close()
    log = QA / f'tour-{key}-{variant}.log'
    cmd = [sys.executable, '-u', str(ROOT / 'launch.py'), variant, '--replace'] + args + ['--hour', str(hours[0]), '--time-ratio', '0']
    if variant == 'remaster': cmd += ['--weather', weather]
    with open(log, 'w', encoding='utf-8') as f:
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=ROOT, env=dict(os.environ, REMASTER_PERF='1'))
    for _ in range(100):
        time.sleep(2)
        text = log.read_text(encoding='utf-8', errors='replace').split(chr(0), 1)[0]
        if 'vitesse' in text or p.poll() is not None or 'pas repondu' in text or 'ECHEC PLACEMENT' in text: break
    if 'vitesse' not in text:
        print(f'  {variant} {key} : ECHEC DU LANCEMENT', text.strip().splitlines()[-1:], flush=True); return
    time.sleep(14)
    scene = args[args.index('--scene') + 1]
    for h in hours:
        subprocess.run([sys.executable, str(ROOT / 'qa_live.py'), scene, f'tour-{name}-{key}-{variant}-{h:g}', '--variant', variant,
                        '--hour', str(h), '--wait', '6'], cwd=ROOT, stdout=subprocess.DEVNULL)
    run = ROOT / f'{variant}-runtime.log'
    perf = [l for l in run.read_text(encoding='utf-8', errors='replace').splitlines() if 'Perf:' in l] if run.exists() else []
    print(f'  {variant} {key} : ok', perf[-1].split('Perf: ')[1] if perf else '', flush=True)


SHEET = '''
import sys
from pathlib import Path
from PIL import Image, ImageDraw
qa, name, key, hours = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4].split(',')
out = Image.new('RGB', (1920, 540 * len(hours))); d = ImageDraw.Draw(out)
for r, h in enumerate(hours):
    for c, v in enumerate(('original', 'remaster')):
        f = qa / f'live-tour-{name}-{key}-{v}-{float(h):g}-00.png'
        if f.exists(): out.paste(Image.open(f).convert('RGB').resize((960, 540), Image.LANCZOS), (c * 960, r * 540))
        d.text((c * 960 + 8, r * 540 + 6), f'{v} {h} h', fill=(255, 255, 0))
out.save(qa / f'tour-{name}-{key}.png')
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name'); ap.add_argument('places'); ap.add_argument('--hours', default='6.5,13,18.5,22')
    ap.add_argument('--only'); ap.add_argument('--weather', default='beau-temps')
    a = ap.parse_args()
    known = places(); keys = list(known) if a.places == 'tous' else a.places.split(',')
    hours = [float(h) for h in a.hours.split(',')]
    for key in keys:
        label, args = known[key]
        print(label, flush=True)
        for variant in ([a.only] if a.only else ['original', 'remaster']): visit(variant, key, args, hours, a.weather, a.name)
        subprocess.run([BLENDER_PY, '-c', SHEET, str(QA), a.name, key, ','.join(f'{h:g}' for h in hours)])
    close(); print('TERMINE', flush=True)


if __name__ == '__main__': main()
