"""Range chaque texture de decor (hors Spargus et desert) dans une des 16 familles de matiere de rock_world.glsl.
python materials-v3/classer.py  ->  background/WorldMaterials.inc + qa/classes.txt (controle). La premiere regle qui correspond gagne."""
import json, re, collections
M = json.load(open('materials-v3/inventaire.json'))
R = [  # (famille ou None = laisser tel quel, motif)
 # lumieres, ecrans, lave, eau, verre, vegetation, noir, vues lointaines, monde numerique, interieur du ver
 (None, r'light(?!wall|post)|lamp-(red|gold|small)|lava(?!-rock)|drip-rock|cracked-rock-top|glow|litwindow|spotlight|redmarker|billc|bigtext|coal|eggskin|pupeyes|eggtop|dplight|blue-glue'
        r'|black$|sewer-black|city-ind-black|common-(black|white)|window|glass|iris|(?<!vola-)grass|leaf|clover|fern|flower|root|slime|stream-rocks|env-|terraformer|^pow-|^desw-|background|awning-(red|green)'
        r'|stadium-lightbank|palcab-low.*(mark|slum|stadium|farm-(road|wall))|lowres|lores|lorez|comb-|^des-|^wasc|^wstd|placeholder|holo|screen|monitor|sky|water|starmap|billboard|DEBUG|-LOW$'),
 # pierre : roches et falaises
 (0, r'^nsta-(wall|cave-(stalags|sides|mites|trim|plain-edging))|^sewer-natural-rock|^cav-stone'),
 (1, r'^nsta-cave-(plain|floor|top)|minc-rocky-ground|minb-(brok-floor|rock-floor)|rub-(dirt|rubble-ground)|fora-dirt|city-farm-dirt-|mhcity-(farm-dirt|base-ground)|tow-base-ground|slum-ditch-bottom|vola-grass-floor|temple_sandstone_dirt|crater-blend|ditch-wall-top'),
 (7, r'^nsta-cave-(carved|teeth)|sewer-(brick-block-(0[1236]|1[01])|pool-rim)|fora-rock|city-farm-rock'),
 (3, r'temple_sandstone_out|minc-rocky-cliff|fora-cliff|stdm-wallrock|rub-wallrock'),
 (4, r'^vola-(lava-rock|rock)|mhcity-basebone'),
 (5, r'minc-cliff|minb-rock01|rail-rock|rub-rock|mined_rostone|minc-brok|minb-brok-edge|minc-stone$'),
 # vivant : nids, ville metal head, tour
 (14, r'^mhcity-|^tow-(?!plat)|^nst|nestb-base|^vola-(dp|vine|stalk|cable)|^vol-dpipe|precur-tentacle'),
 # bois, ecorce, toile, corde, auvents
 (13, r'(?<!dirty)wood|bark|rope|crate|plank|tent$|onintent|awning(?!-rusted)|canopy|carpet|cloth|rug(?!at)|curtain|roof-tile|mark-roof|wall-small-grill'),
 # metal et pierre precurseurs
 (11, r'^precur-|mina-idol|minb-idol|temple_(pre|metal)|(dark|green)-marble|fora-statue|statue-stone'),
 # dallages, briques, blocs dessines
 (6, r'(?<!sewer-)brick(?!-pieces)|sewer-brick-(wall|block-09)|cobble|cobl|pavm|pavement|city-outpostwall$|minc-slab-03|minb-stone(00|-tile|1[05])|slum-ground|city-slum-ground|city-port-ground|city-farm-(road|stone)|temple_sandstone_(ground|wall)|marble-floor|temple-floor|intr-grey|minc-stone01|stonewall|cty-ind-ground|rub-ground|scalestone|citywide-tile|city-tile|floor-tile|sewer-block|sewer-brick-roof'),
 # pierre sculptee
 (2, r'^temple|^minb-stone|^stdm-(trim|wall|lg|stone)|^stdmb-(wall|track|marble)|sewer-(stone|pillar)|mhcity-floor-brace|tow-plat|rub-(floor|stad)'),
 # beton, enduit
 (12, r'cement|concrete|slumwall|slumbase|slum-stone|city-slum-lightwall|palace-break|rub-(rubble|city-wall-inside|marble|endblocks|stone)|fora-(endblocks|stone)|minc-slab|ctyslumc-(wall|floor|overhang|green)|cityslumc-(wall|purple|pinkish)|gun-(building-wall|roof|lightwall)|city-wall-plain-(1|bottom)|city-step|hip-tyellwall|hip-.*(brick|floor|tile|stone)|lfacrm-wall|city-port-wallbase|stdm-rubble|citywide-wall-brown'),
 # rouille
 (9, r'rust|corroded|corrosive|sewer-(brick-block-04|metal-block-0[4-7]|flat-pipe|pipe|scaffold|metal-0|plate-0[34]|corrod|rim|rebar)|minc-(door|safe|base|strut|train|metal|plate|grill|ox)|rub-(beam|wall-(gen|side|trim)|metal|butress|copper|supportmetal|citywall|city-wall|roof-support|ox|pal-red|met-)|fora-(metal|butress|supportmetal|citywall|roof-support|small)|facc-(techwall|pipe-01|wall-trim|panel-0[12])|facd-|wall-orange|vin-panel|metplat|rub-panels|ctywide-ox|city-dirtywood|city-farm-(metal|dirtymetal|sprinkle)|vol-metal'),
 # metal propre
 (10, r'^precur|^freehq|^facc?_?|^fac-|^facb|^factory|^lfacrm|chrome|steel|^intr|^tpal|^t-|^t1|^tcab|^strip|metal-trim|gold|consite|ctypal|palcab|citywide-palace|vin-'),
 # le reste de Haven : metal peint
 (8, r'^(city|cty|citywide|ctywide|cityslumc|ctyslumc|gun|sewer|sew|minc|rub|slum|stdm|fort|forx|common|hip|cav|fora|fort|mined|min|stdmb|halfpipe|war|turret|farm|palace|palroof|troof|thrm|onin|vol)'),
]
C, no = {}, []
for m, e in sorted(M.items(), key=lambda x: -x[1]['a']):
    if e.get('alpha', 1) >= .03 or e['arbres'] == ['shrub']: no.append((m, 'alpha')); continue
    for f, r in R:
        if re.search(r, m):
            if f is None: no.append((m, 'regle'))
            else: C[m] = f
            break
    else: no.append((m, 'aucune'))
open('engine-src/game/graphics/opengl_renderer/background/WorldMaterials.inc', 'w').write('// fait par materials-v3/classer.py\n' + ''.join(f'{{"{m}", {f}}},\n' for m, f in sorted(C.items())))
G = collections.defaultdict(list)
for m, f in C.items(): G[f].append(m)
with open('qa/classes.txt', 'w') as o:
    for f in sorted(G): o.write(f'{f}: {len(G[f])} : ' + ' '.join(G[f]) + '\n\n')
    for k in ('regle', 'aucune'): o.write(f'{k}: ' + ' '.join(m for m, w in no if w == k) + '\n\n')
print({f: len(G[f]) for f in sorted(G)}, 'laisses', collections.Counter(w for _, w in no))
