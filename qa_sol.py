"""Sonde le sol solide du jeu ouvert (collision du decor) avec la fonction du jeu find-collision-below.

  python qa_sol.py X,Z [--grille PAS,NOMBRE] [--haut 300] [--profondeur 700]
Affiche « x z -> hauteur du sol (m) » pour chaque point ou un sol existe, puis le bilan.
"""
import argparse, re, time
from launch_sol import ground_form, connect, send, read_log
ap = argparse.ArgumentParser()
ap.add_argument('centre'); ap.add_argument('--grille', default='0,0'); ap.add_argument('--haut', type=float, default=300.)
ap.add_argument('--profondeur', type=float, default=700.)
a = ap.parse_args()
cx, cz = (float(v) for v in a.centre.split(',')); step, n = a.grille.split(','); step, n = float(step), int(n)
start = len(read_log()); sock = connect(); tag = int(time.time()) % 100000
pts = [(cx + i * step, cz + j * step) for i in range(-n, n + 1) for j in range(-n, n + 1)]
for k, (x, z) in enumerate(pts):
    send(sock, ground_form(f'{tag}-{k}', x, a.haut, z, a.profondeur)); time.sleep(.02)
deadline = time.time() + 40; found = {}; last = time.time()
while time.time() < deadline and len(found) < len(pts) and time.time() - last < 8:   # arret si plus rien n'arrive
    n0 = len(found)
    time.sleep(.5)
    for m in re.finditer(rf'SOL {tag}-(\d+) (oui|non) (-?[\d.]+)', read_log()[start:]): found[int(m[1])] = (m[2], float(m[3]))
    if len(found) > n0: last = time.time()
hits = [(pts[k], y) for k, (ok, y) in sorted(found.items()) if ok == 'oui']
for (x, z), y in hits: print(f'{x:9.1f} {z:9.1f} -> {y:8.2f}')
print(f'{len(hits)} points avec sol / {len(found)} reponses / {len(pts)} sondes')
