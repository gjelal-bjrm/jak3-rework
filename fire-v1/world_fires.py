"""Table des feux fixes du jeu dessines par l'image « explosion-nebula » (desert, temple, Haven) -> WorldFireSources.inc.
Position : entites du jeu. Rayon et hauteur : mesures sur les vasques (desert), sinon d'apres la taille des flammes d'origine."""
import json, glob, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ent = os.path.join(ROOT, '../../active/jak3/data/decompiler_out/jak3/entities/')
#        rayon, hauteur, decalage de la base
SIZE = {'desert-small-bowl-fire': (1.05, 3.6, -.25), 'desert-bowl-fire': (2.2, 6., -.45), 'desert-hanging-fire': (1.1, 2.8, -.3), 'firepit-fire': (3.2, 7.5, -.6),
        'stronghold-torchfire': (.65, 2.6, -.2), 'desert-totem-head-fire': (5., 13., -.3), 'desert-palace-fire-beacon': (9., 27., -2.),
        # Haven : barils (la flamme sort du bord, 0,8 m sous le point du jeu) et decombres en feu
        **{g + '-barrel-fire': (.46, 1.9, -.55) for g in ('ctygenb', 'ctysluma', 'ctyslumb')},
        'stadium-barrel-fire': (.55, 2., -.2), 'rubble-barrel-fire': (.55, 2., -.2),
        'ctyport-rubble-fire': (1.15, 3.8, .1), 'ctyslum-rubble-fire': (1.15, 3.8, .1)}
scale = {}
for f in glob.glob(os.path.join(ROOT, 'engine-src/goal_src/jak3/levels/**/*-part.gc'), recursive=True):
    s = open(f, encoding='utf-8').read()
    if 'explosion-nebula' not in s: continue
    for part in re.split(r'(?=\(defpartgroup )', s)[1:]:
        g = re.match(r'\(defpartgroup group-([\w-]+)', part).group(1)
        if 'explosion-nebula' not in part: continue
        m = {a: (float(x) + float(y)) / 2 for a, x, y in re.findall(r"\*range-scale-[\w-]+-([xy])\*.*?:ys \(new 'static 'vector :x ([\d.]+) :y ([\d.]+)", part, re.S)}
        if len(m) == 2: scale[g] = m
rows, used = [], {}
for f in sorted(glob.glob(ent + '*-actors.json')):
    lv = os.path.basename(f)[:-12]
    if lv in ('waspala', 'wasstada', 'wascitya', 'wascityb', 'waswide'): continue      # deja traites (palais, arene, ville)
    for a in json.load(open(f, encoding='utf-8')) or []:
        for g in set(re.findall(r'"group-([\w-]*(?:fire|torch|vase)[\w-]*)"', json.dumps(a.get('lump') or {}))):
            if g in SIZE: r, h, dy = SIZE[g]
            elif g in scale and 'blue' not in g and 'red' not in g: r, h, dy = max(.2 * scale[g]['x'], .15), max(.6 * scale[g]['y'], .4), -.05 * scale[g]['y']
            else: used.setdefault('ignore ' + g, 0); used['ignore ' + g] += 1; continue
            x, y, z = a['trans'][:3]
            if 'rubble-fire' in g:         # tas de decombres : la nappe d'origine fait 10 x 4 m
                rows += [(x + ox, y + dy + oy, z + oz, r * k, h * k, -1) for ox, oy, oz, k in ((-1.6, -.4, .5, .8), (.2, -.7, -.3, 1.15), (1.7, -.3, .4, .7))]
                used[g] = (used.get(g, (0,))[0] + 3, r, h); continue
            rows.append((x, y + dy, z, r, h, 1 if lv.startswith('temple') or (lv == 'desert' and 'bowl' in g) else 0)); used[g] = (used.get(g, (0,))[0] + 1, round(r, 2), round(h, 2))
rows = sorted(set(rows))
with open(os.path.join(ROOT, 'engine-src/game/graphics/opengl_renderer/WorldFireSources.inc'), 'w', newline='\n') as o:
    o.write('// genere par fire-v1/world_fires.py : x, y (base), z, rayon, hauteur (m), 1 = lieu sombre (grotte, temple), -1 = decombres\ninline constexpr float kWorldFires[][6] = {\n')
    o.writelines('  {%.2ff, %.2ff, %.2ff, %.2ff, %.2ff, %d.f},\n' % r for r in rows); o.write('};\n')
print(len(rows), used)
