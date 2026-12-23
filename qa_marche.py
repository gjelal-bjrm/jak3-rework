"""Fait marcher Jak dans la partie de test ouverte (stick virtuel dans le jeu : ni clavier, ni focus) et capture.
  python qa_marche.py <lieu> <nom> [--dir 0] [--force 1] [--duree 3] [--hour 16] [--ouvert]
  --dir : degres, 0 = vers le fond de l'ecran, 90 = droite, 180 = vers la camera. --ouvert : partie deja lancee.
Images : qa/live-marche-<nom>-pendant-00.png et -apres-00.png"""
import argparse, re, subprocess, sys, time
from launch_sol import ROOT, connect, send
from qa_tour import places, close
ap = argparse.ArgumentParser(); ap.add_argument('place'); ap.add_argument('name'); ap.add_argument('--dir', type=float, default=0)
ap.add_argument('--force', type=float, default=1.); ap.add_argument('--duree', type=float, default=3.); ap.add_argument('--hour', default='16')
ap.add_argument('--regard', help='x,y de -1 a 1 : stick droit (camera du joueur) tenu pendant la duree'); ap.add_argument('--face', help='x,z : point que Jak regarde au depart (option du lanceur, scenes de ville)'); ap.add_argument('--ouvert', action='store_true'); ap.add_argument('--garder', action='store_true'); a = ap.parse_args()
args = places()[a.place][1] + (['--face=' + a.face] if a.face else [])
if not a.ouvert:
    close(); log = ROOT / 'qa' / f'marche-{a.name}.log'
    with open(log, 'w', encoding='utf-8') as f:
        p = subprocess.Popen([sys.executable, '-u', 'launch.py', 'remaster', '--replace', *args, '--hour', a.hour, '--time-ratio', '0', '--weather', 'beau-temps'],
                             stdout=f, stderr=subprocess.STDOUT, cwd=ROOT)
    t0 = time.time(); text = ''
    while time.time() - t0 < 150 and p.poll() is None and not re.search('vitesse|ECHEC PLACEMENT', text):
        time.sleep(1); text = log.read_text(encoding='utf-8', errors='replace')
    if 'vitesse' not in text: sys.exit('ECHEC ' + text[-300:])
    time.sleep(4)
journal = ROOT / 'city-goalc.log'; debut = journal.stat().st_size
s = connect()
import math; frames = int(a.duree * 60)
sx, sy = (round(127 + 127 * a.force * v) for v in (math.sin(math.radians(a.dir)), -math.cos(math.radians(a.dir))))
send(s, '(define-extern pc-remaster-test-stick (function int int int none))'); time.sleep(.1)
rx, ry = (round(127 + 127 * float(v)) + 1 for v in a.regard.split(',')) if a.regard else (0, 0)
send(s, f'(pc-remaster-test-stick {max(0, sx) + (rx << 8)} {max(0, sy) + (ry << 8)} {frames})')
time.sleep(max(.3, a.duree - 1.)); s.close()
def shot(n, wait): subprocess.run([sys.executable, 'qa_live.py', args[1], f'marche-{a.name}-{n}', '--wait', str(wait)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
shot('pendant', .05); shot('apres', 2.)
with open(journal, 'rb') as f: f.seek(debut); suite = f.read().decode('utf-8', 'replace')
if 'Error' in suite: print(suite[-900:])
run = (ROOT / 'remaster-runtime.log').read_text(encoding='utf-8', errors='replace')
print('\n'.join(l[:200] for l in run.splitlines() if re.search('Failed to|OpenGL error|ERROR|0\\(\\d+\\)', l) and 'screenshot' not in l)[:1200] or 'aucune erreur')
