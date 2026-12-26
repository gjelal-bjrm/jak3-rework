import sys; sys.path.insert(0, 'palais'); from commun import *
O = (R / '../../active/jak3/data/out/jak3/fr3').resolve()
for src in (O / 'wascityb.fr3', R / 'city-remaster/cliffs/wascityb-before-cliffs.fr3'):
    F = exporte(['wascity-palm-beard', 'wascity-palm-leaf-worn', 'market-palm-leaf-v1', 'market-palm-beard-v1'], types=('tie_wind',), pal=False, src=src)
    print(src.name, len(F), F[0] if F else ''); g = collections.defaultdict(list)
    for f in F: g[f['geom'], f['tree'], f['material'], f['draw'], f['proto'], f['group'], f['instance']].append(f)
    print(len(g))
    for k, v in sorted(g.items())[:40]: q = pos(v).reshape(-1, 3); print(k, len(v), q.min(0).round(1), q.max(0).round(1), v[0].get('stiffness'), v[0].get('wind_index'))
