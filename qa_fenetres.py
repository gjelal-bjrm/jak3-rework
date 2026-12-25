"""Photographie les fenetres habitees de Spargus dans UN SEUL jeu ouvert : python qa_fenetres.py <nom> [filtre] [--hour 14] [--lieu city|market] [--ouvert] [--garder]
Deux vues par fenetre : « rue » (oeil de Jak, au sol, 9 m) et « pres » (3 m devant l'ouverture). Images qa/live-fen-<nom>-<fenetre>-<vue>-00.png"""
import argparse, json, subprocess, sys, time
from launch_sol import ROOT, read_log
from qa_tour import close
ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('filtre', nargs='?', default=''); ap.add_argument('--hour', default='14')
ap.add_argument('--lieu', default='city'); ap.add_argument('--ouvert', action='store_true'); ap.add_argument('--garder', action='store_true'); a = ap.parse_args()
W = json.loads((ROOT / 'data/custom_assets/jak3/city-interiors/runtime.json').read_text(encoding='utf-8'))['windows']
level = {'city': 'wascitya', 'market': 'wascityb'}[a.lieu]
W = [w for w in W if w['level'] == level and any(f in w['id'] for f in a.filtre.split(','))]
if not a.ouvert:
    close(); log = ROOT / 'qa' / f'fen-{a.name}.log'
    p = subprocess.Popen([sys.executable, '-u', 'launch.py', 'remaster', '--replace', '--scene', a.lieu, '--hour', a.hour, '--time-ratio', '0', '--weather', 'beau-temps'],
                         stdout=open(log, 'w', encoding='utf-8'), stderr=subprocess.STDOUT, cwd=ROOT)
    t0 = time.time(); text = ''
    while time.time() - t0 < 150 and p.poll() is None and 'vitesse' not in text:
        time.sleep(1); text = log.read_text(encoding='utf-8', errors='replace')
    if 'vitesse' not in text: sys.exit('ECHEC ' + text[-300:])
    time.sleep(2)
for w in W:
    c, n, r = w['center'], w['normal'], w['right']; g = w['street_ground_y'] + 1.9
    for v, (d, side, y) in dict(rue=(9 if c[1] - g < 9 else 15, 1.5, g), pres=(3.2, .5, c[1] + .2)).items():
        eye = [c[0] + n[0] * d + r[0] * side, y, c[2] + n[2] * d + r[2] * side]
        subprocess.run([sys.executable, 'qa_live.py', a.lieu, f'fen-{a.name}-{w["id"]}-{v}', '--wait', '.2', '--keep-freecam', '--freecam',
                        ','.join(f'{x:.2f}' for x in eye) + '/' + ','.join(f'{x:.2f}' for x in c)] + (['--hour', a.hour] if a.ouvert else []), cwd=ROOT, stdout=subprocess.DEVNULL)
    print(w['id'], flush=True)
print('erreurs shaders :', read_log('remaster').count('error C'))
if not a.garder: close()
