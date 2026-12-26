"""Formes des objets a refaire : dimensions par type d'instance."""
from commun import *
import collections
F=[f for f in exporte(sorted(json.load(open(G/'noms.json'))),pal=False) if f['geom']==0]
g=collections.defaultdict(list)
for f in F:
    if f['tree_type']=='tie': g[f['proto'],f['instance']].append(f)
pr=collections.defaultdict(list)
for (p,i),fs in g.items(): pr[p].append((i,fs))
for p,L in sorted(pr.items()):
    m=collections.Counter(f['material'].replace('waspala-','') for f in L[0][1]); C=composantes(L[0][1]); e=[np.ptp(pos(c).reshape(-1,3),0) for c in C]
    P=pos(L[0][1]).reshape(-1,3); print(p,'x%d'%len(L),dict(m),'centre',P.mean(0).round(1),'taille',np.ptp(P,0).round(2),'morceaux',len(C),[tuple(x.round(2)) for x in sorted(e,key=lambda x:-x.max())[:4]], 'indices ident', len({len(fs) for _,fs in L}))
