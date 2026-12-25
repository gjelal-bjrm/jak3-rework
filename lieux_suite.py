"""Lieux de la suite de l'histoire, partages par launch.py et lanceur.pyw. Une ligne : scene, point de reprise du jeu, nom affiche.
Les positions viennent de level-info.gc (jamais inventees). Controle : python qa_demarrages.py <scene>."""
import re
from pathlib import Path
SUITE = [
    ('mineb', 'mineb-start', 'Mines (deuxième partie)'), ('minec', 'minec-start', 'Mines (falaises et train)'), ('mined', 'prebot-intro', 'Mines (salle du robot)'),
    ('egouts', 'sewer-start', 'Égouts (arrivée)'), ('egoutsc', 'sewc-start', 'Égouts (bassins)'), ('egoutsf', 'sewf-start', 'Égouts (tuyaux)'), ('egoutsh', 'sewh-start', 'Égouts (salle de garde)'),
    ('egoutsj', 'sewj-start', 'Égouts (briques)'), ('egoutsl', 'sewl', 'Égouts (ouest)'), ('egoutsm', 'sewm', 'Égouts (roche)'), ('egoutsn', 'sewn', 'Égouts (vieilles voûtes)'), ('egoutso', 'sewo', 'Égouts (sortie forêt)'),
    ('genb', 'ctygenb-bbush-3', 'Haven : quartier du palais'), ('bidonville', 'ctysluma-start', 'Haven : bidonville'), ('nouveaub', 'ctyslumb-start', 'Haven : nouveau quartier (sud)'),
    ('nouveauc', 'ctyslumc-start', 'Haven : nouveau quartier (nord)'), ('industriea', 'ctyinda-start', 'Haven : zone industrielle A'), ('industrieb', 'ctyindb-start', 'Haven : zone industrielle B'),
    ('ferme', 'ctyport-bbush-8', 'Haven : port, côté fermes'), ('fermea', 'ctyport-bbush-8', 'Haven : champs de la ferme'), ('fermeb', 'ctyport-bbush-8', 'Haven : ferme des yakows'), ('hiphog', 'hiphog-start', 'Bar Naughty Ottsel'), ('tirs', 'gungame-start', 'Stand de tir'), ('qgliberte', 'freehq-start', 'Quartier général des Libérateurs'), ('vin', 'vinroom-start', 'Salle d’énergie de Vin'), ('onin', 'onintent-start', 'Tente d’Onin'),
    ('stade', 'stadium-start', 'Ruines du stade'), ('stadeb', 'stadiumb-start', 'Ruines du stade (piste)'), ('gravatsa', 'rubblea-start', 'Ruines du palais A'), ('gravatsa2', 'rubblea2-start', 'Ruines du palais (jardin)'),
    ('gravatsb', 'rubbleb-start', 'Ruines du palais B'), ('gravatsc', 'rubblec-fma', 'Ruines du palais C'), ('metala', 'mhcitya-near-ctyport', 'Ville des Metal Heads A'), ('metalb', 'mhcityb-near-mhcitya', 'Ville des Metal Heads B'),
    ('tour', 'towerb-start', 'Tour des Metal Heads (bas)'), ('tourhaut', 'towerb-top', 'Tour des Metal Heads (haut)'), ('foret', 'foresta-start', 'Forêt de Haven'), ('foretb', 'foresta-statue-4', 'Forêt (seconde partie)'),
    ('usinec', 'factory-pre-indax-1', 'Usine de guerre (intérieur)'), ('usined', 'factoryd-pre', 'Usine de guerre (salle finale)'),
    ('precura', 'precura-start', 'Cœur précurseur A'), ('precurc', 'precurc-checkpoint', 'Cœur précurseur C'), ('precurd', 'precurd-start', 'Cœur précurseur D'),
]

# lieux sans point de reprise proche : on part du point voisin (qui charge le bon niveau), puis Jak est pose sur le sol
def _ferme(level, x, y, z):
    """Le jeu n'a pas de point de reprise a la ferme : on detourne celui du port le temps de la session (niveau et position)."""
    return (f"(let ((c (get-continue-by-name *game-info* \"ctyport-bbush-8\"))) (set! (-> c level) '{level}) (set! (-> c vis-nick) '{level}) "
            f"(set! (-> c want 1 name) '{level})"
            + ''.join(f" (set! (-> c {field} {axis}) {v * 4096:.1f})" for field, up, back in (('trans', 0, 0), ('camera-trans', 4, 8))
                      for axis, v in (('x', x), ('y', y + up), ('z', z + back))) + ')')


SUITE_POSES = {'fermea': {'viewpoint': (-363.5, 31.0, 221.7), 'arrival': (-363.5, 221.7), 'face': (-406.0, 185.0), 'setup': _ferme('ctyfarma', -363.5, 31.0, 221.7)},
               'fermeb': {'viewpoint': (-180.0, 11.0, 1175.0), 'arrival': (-180.0, 1175.0), 'face': (-129.0, 1196.0), 'setup': _ferme('ctyfarmb', -180.0, 11.0, 1175.0)}}


def scenes():
    text = (Path(__file__).resolve().parent / 'engine-src/goal_src/jak3/engine/level/level-info.gc').read_text(encoding='utf-8', errors='replace')
    found = {}
    for block in text.split("(new 'static 'continue-point")[1:]:
        name = re.search(r':name "([^"]+)"', block); trans = re.search(r":trans \(new 'static 'vector([^)]*)\)", block)
        if name and trans:
            v = dict(re.findall(r':([xyz]) (-?[\d.]+)', trans[1])); found[name[1]] = tuple(float(v.get(k, 0)) / 4096 for k in 'xyz')
    return {s: {**{'continue': c, 'arrival': (found[c][0], found[c][2]), 'viewpoint': (found[c][0], found[c][1] + 1.2, found[c][2]), 'label': n}, **SUITE_POSES.get(s, {})} for s, c, n in SUITE if c in found}
