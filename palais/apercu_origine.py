from commun import *
F=[f for f in exporte(json.load(open(G/'noms.json')),pal=False) if f['geom']==0]
import colorsys
cz={m:colorsys.hsv_to_rgb((i*.37)%1,.45,.8) for i,m in enumerate(sorted({f['material'] for f in F}))}
g=collections.defaultdict(list)
for f in F:
    if f['tree_type']=='tie': g[f['proto'],f['instance']].append(f)
pr={}
for (p,i),fs in g.items(): pr.setdefault(p,fs)
L=[(str(p),pos(pr[p]),[cz[f['material']] for f in pr[p]]) for p in (5,11,14,19,32,21,4,1)]
T=[f for f in F if f['tree_type']=='tfrag']; P=pos(T); c=P.mean(1)
def boite(nom,a,b): k=np.flatnonzero(((c>a)&(c<b)).all(1)); L.append((nom,P[k],[cz[T[i]['material']] for i in k])); print(nom,len(k),collections.Counter(T[i]['material'] for i in k))
boite('statue',[2013,242,-411],[2034,268,-392]); boite('trone',[1996.5,245.5,-417],[2005.5,252,-411]); boite('globe',[1987,258,-457],[2009,275,-436]); boite('estrade',[1978,239,-430],[2026,250,-404])
pickle.dump(L,open(G/'apercu.pkl','wb'))
