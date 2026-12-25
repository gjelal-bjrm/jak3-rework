"""Plusieurs vues libres dans UN jeu : python qa_vues.py <nom> <lieu du lanceur> [--hour 14] [--ouvert] [--fermer] x,y,z/tx,ty,tz ...
Une vue peut aussi etre @x,y,z[,distance[,hauteur]] : l'objet est vu a cette distance (defaut 7 m, +2 m). Images qa/live-<nom>-<i>-00.png et planche qa/_v.png"""
import argparse, subprocess, sys, time
from launch_sol import ROOT, read_log
from qa_tour import close
ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('lieu'); ap.add_argument('vues', nargs='+'); ap.add_argument('--hour', default='14'); ap.add_argument('--col', default='2')
ap.add_argument('--ouvert', action='store_true'); ap.add_argument('--fermer', action='store_true'); ap.add_argument('--variant', default='remaster'); a = ap.parse_args(); (ROOT / 'qa/_v.png').unlink(missing_ok=True)
if not a.ouvert:
    close(); log = ROOT / 'qa' / f'vues-{a.name}.log'
    p = subprocess.Popen([sys.executable, '-u', 'launch.py', a.variant, '--replace', '--scene', a.lieu, '--hour', a.hour, '--time-ratio', '0', '--weather', 'beau-temps'],
                         stdout=open(log, 'w', encoding='utf-8'), stderr=subprocess.STDOUT, cwd=ROOT)
    t0 = time.time(); text = ''
    while time.time() - t0 < 150 and p.poll() is None and 'vitesse' not in text: time.sleep(1); text = log.read_text(encoding='utf-8', errors='replace')
    if 'vitesse' not in text: sys.exit('ECHEC ' + text[-400:])
    time.sleep(1.5)
out = []
for i, v in enumerate(a.vues):
    if v[0] == '@':
        q = [float(x) for x in v[1:].split(',')]; d = q[3] if len(q) > 3 else 7; h = q[4] if len(q) > 4 else 2; v = f'{q[0]+d*.8},{q[1]+h},{q[2]+d*.6}/{q[0]},{q[1]},{q[2]}'
    f = ROOT / 'qa' / f'live-{a.name}-{i}-00.png'; f.unlink(missing_ok=True); out.append(str(f))
    subprocess.run([sys.executable, 'qa_live.py', a.lieu, f'{a.name}-{i}', '--variant', a.variant, '--wait', '.2', '--keep-freecam', '--freecam=' + v] + (['--hour', a.hour] if a.ouvert and not i else []), cwd=ROOT, stdout=subprocess.DEVNULL)
print('erreurs shaders :', read_log(a.variant).count('error C'))
subprocess.run([sys.executable, 'qa/planche.py', 'qa/_v.png', a.col, *out], cwd=ROOT)
if a.fermer: close()
