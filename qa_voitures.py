"""Passe en revue les voitures du desert dans UN SEUL jeu ouvert (pas de relance) : python qa_voitures.py <nom> tortue,serpent,... [--hour 14] [--tour]
Images qa/live-voit-<nom>-<voiture>-<vue>-00.png. --tour : camera libre sur les 4 cotes, sinon vue du joueur seule."""
import argparse, math, re, subprocess, sys, time
from launch_sol import ROOT, connect, send, read_log
from qa_tour import places, close
IDS = dict(tortue=12, serpent=13, scorpion=14, crapaud=15, renard=16, rhino=17, mirage=18, xride=19)
ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('cars'); ap.add_argument('--hour', default='14'); ap.add_argument('--tour', action='store_true')
ap.add_argument('--variant', default='remaster'); ap.add_argument('--garder', action='store_true'); ap.add_argument('--ouvert', action='store_true'); a = ap.parse_args(); cars = a.cars.split(',')
if not a.ouvert:
    close(); log = ROOT / 'qa' / f'voit-{a.name}.log'
    p = subprocess.Popen([sys.executable, '-u', 'launch.py', a.variant, '--replace', '--scene', cars[0], '--hour', a.hour, '--time-ratio', '0', '--weather', 'beau-temps'],
                         stdout=open(log, 'w', encoding='utf-8'), stderr=subprocess.STDOUT, cwd=ROOT)
    t0 = time.time(); text = ''
    while time.time() - t0 < 150 and p.poll() is None and 'vitesse' not in text:
        time.sleep(1); text = log.read_text(encoding='utf-8', errors='replace')
    if 'vitesse' not in text: sys.exit('ECHEC ' + text[-300:])
s = connect()
def where(tag):
    send(s, f'(when *target* (format 0 "VOI {tag} ~f ~f ~f ~A~%" (/ (-> *target* control trans x) 4096.0) (/ (-> *target* control trans y) 4096.0) (/ (-> *target* control trans z) 4096.0) (-> *target* next-state name)))')
    for _ in range(20):
        time.sleep(.2); m = re.search(rf'VOI {tag} (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (\S+)', read_log(a.variant))
        if m: return tuple(float(v) for v in m.groups()[:3]), m[4]
    return None, None
for i, c in enumerate(cars):
    if i or a.ouvert:
        send(s, f'(set! (-> *game-info* current-vehicle) (the-as vehicle-type-u8 {IDS[c]}))'); time.sleep(.2)
        send(s, '(start \'play (get-continue-by-name *game-info* "desert-start-any"))'); time.sleep(5)
    for k in range(12):
        pos, ride = where(int(time.time() * 10) % 10**8)
        if ride and 'pilot' in ride: break
        time.sleep(1)
    print(c, pos, 'au volant' if ride and 'pilot' in ride else f'PAS AU VOLANT ({ride})', flush=True); time.sleep(1.5)
    def shot(v, *more): subprocess.run([sys.executable, 'qa_live.py', cars[0], f'voit-{a.name}-{c}-{v}', '--variant', a.variant, '--wait', '.6', *more], cwd=ROOT, stdout=subprocess.DEVNULL)
    shot('jeu')
    if a.tour and pos:
        for v, (dx, dy, dz) in dict(avant=(4, 2.2, 6.5), arriere=(-5, 2.6, -4.5)).items():
            shot(v, '--freecam', f'{pos[0]+dx},{pos[1]+dy},{pos[2]+dz}/{pos[0]},{pos[1]+.3},{pos[2]}')
s.close()
run = (ROOT / f'{a.variant}-runtime.log').read_text(encoding='utf-8', errors='replace')
print('erreurs shaders :', len(re.findall('error C', run)))
if not a.garder: close()
