"""Verifie que chaque lieu du lanceur fait apparaitre Jak au bon endroit, DEBOUT, et qu'il y reste.

  python qa_demarrages.py tous|lieu1,lieu2 [--variant remaster]
Un vrai lancement par lieu (memes arguments que les boutons). Releve la position au placement puis 8 s apres,
et prend une image. Resultat : qa/demarrages.txt (une ligne OK / ECHEC par lieu), images qa/live-demarrage-<lieu>-00.png.
"""
import argparse, re, subprocess, sys, time
from launch_sol import ROOT, connect, send, read_log
from qa_tour import places, close
ap = argparse.ArgumentParser(); ap.add_argument('places'); ap.add_argument('--variant', default='remaster'); a = ap.parse_args()
known = places(); keys = list(known) if a.places == 'tous' else a.places.split(',')
bad = 0


def position(tag):
    s = connect()
    send(s, f'(when *target* (format 0 "DEM {tag} ~f ~f ~f~%" (/ (-> *target* control trans x) 4096.0) '
            '(/ (-> *target* control trans y) 4096.0) (/ (-> *target* control trans z) 4096.0)))')
    for _ in range(20):
        time.sleep(.3); m = re.search(rf'DEM {tag} (-?[\d.]+) (-?[\d.]+) (-?[\d.]+)', read_log(a.variant))
        if m: s.close(); return tuple(float(v) for v in m.groups())
    s.close(); return None


for key in keys:
    label, args = known[key]; close(); log = ROOT / 'qa' / f'demarrage-{key}.log'; t0 = time.time()
    with open(log, 'w', encoding='utf-8') as f:
        p = subprocess.Popen([sys.executable, '-u', str(ROOT / 'launch.py'), a.variant, '--replace', *args, '--hour', '13', '--time-ratio', '0'],
                             stdout=f, stderr=subprocess.STDOUT, cwd=ROOT)
    text = ''
    while time.time() - t0 < 150 and p.poll() is None and not re.search('vitesse|ECHEC PLACEMENT|pas repondu', text):
        time.sleep(1); text = log.read_text(encoding='utf-8', errors='replace')
    verdict, detail = 'ECHEC', (text.strip().splitlines() or ['aucune sortie'])[-1][:150]
    if 'vitesse' in text:
        one = position(int(time.time())); time.sleep(8); two = position(int(time.time()))
        subprocess.run([sys.executable, 'qa_live.py', args[1], f'demarrage-{key}', '--variant', a.variant], cwd=ROOT, stdout=subprocess.DEVNULL)
        ok = one and two and two[1] > one[1] - 3 and abs(two[0] - one[0]) + abs(two[2] - one[2]) < 25
        verdict, detail = ('OK' if ok else 'ECHEC'), f'{one} puis {two}'
    bad += verdict != 'OK'
    line = f'{verdict:5} {key:9} {time.time() - t0:4.0f}s  {detail}'
    print(line, flush=True)
    with open(ROOT / 'qa' / 'demarrages.txt', 'a', encoding='utf-8') as f: f.write(time.strftime('%d/%m %H:%M ') + line + '\n')
close(); print(f'TERMINE : {len(keys) - bad} OK, {bad} ECHEC')
