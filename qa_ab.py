"""Compare deux reglages de l'eclairage au meme cadrage, sur un lieu du lanceur (un seul lancement).
  python qa_ab.py <lieu> <nom> [--avant 4103] [--apres 7] [--hours 13,22]      -> qa/ab-<nom>.png (avant | apres, une ligne par heure)"""
import argparse, re, subprocess, sys, time
from PIL_sheet import sheet
from launch_sol import ROOT
from qa_tour import places, close
ap = argparse.ArgumentParser(); ap.add_argument('place'); ap.add_argument('name'); ap.add_argument('--avant', type=int, default=4103)
ap.add_argument('--apres', type=int, default=7); ap.add_argument('--hours', default='13,22'); ap.add_argument('--weather', default='beau-temps'); a = ap.parse_args()
args = places()[a.place][1]; close(); log = ROOT / 'qa' / f'ab-{a.name}.log'
with open(log, 'w', encoding='utf-8') as f:
    p = subprocess.Popen([sys.executable, '-u', 'launch.py', 'remaster', '--replace', *args, '--hour', a.hours.split(',')[0], '--time-ratio', '0', '--weather', a.weather],
                         stdout=f, stderr=subprocess.STDOUT, cwd=ROOT)
t0 = time.time(); text = ''
while time.time() - t0 < 150 and p.poll() is None and not re.search('vitesse|ECHEC PLACEMENT', text):
    time.sleep(1); text = log.read_text(encoding='utf-8', errors='replace')
if 'vitesse' not in text: sys.exit('ECHEC ' + text[-300:])
time.sleep(5); rows = []
for h in a.hours.split(','):
    for k, flags in (('avant', a.avant), ('apres', a.apres)):
        n = f'ab-{a.name}-{k}-{h}'
        subprocess.run([sys.executable, 'qa_live.py', args[1], n, '--hour', h, '--eval', f'(pc-remaster-lighting {flags})', '--wait', '5'], cwd=ROOT, stdout=subprocess.DEVNULL, check=True)
        rows.append(ROOT / 'qa' / f'live-{n}-00.png')
sheet(rows, 2, ROOT / 'qa' / f'ab-{a.name}.png')
run = (ROOT / 'remaster-runtime.log').read_text(encoding='utf-8', errors='replace')
print('\n'.join(sorted({l[:200] for l in run.splitlines() if re.search(r'Failed to|OpenGL error|FRAMEBUFFER_', l) and 'screenshot' not in l})[:8]) or 'aucune erreur graphique')
