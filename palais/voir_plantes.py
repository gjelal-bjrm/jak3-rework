from commun import *
N=sorted({x[0] for x in json.load(open(R/'remaster-build/textures-by-level.json',encoding='utf-8'))['waspala']})
F=[f for f in exporte(N,pal=False) if f['geom']==0]
g=collections.defaultdict(list)
for f in F:
    if f['tree_type']=='tie' and f['proto'] in (23,24,25,26,28,27): g[f['proto'],f['instance']].append(f)
for p in (23,24,25,26,28,27):
    I=[pos(v) for k,v in sorted(g.items()) if k[0]==p]; print(p,len(I),{f['material'] for k,v in g.items() if k[0]==p for f in v},'faces',len(I[0]),'tailles',[np.ptp(q.reshape(-1,3),0).round(1).tolist() for q in I[:5]],[q.reshape(-1,3).min(0).round(1).tolist() for q in I[:3]])
S=[f for f in F if f['tree_type']=='shrub']; print(collections.Counter((f['material'],f['tree']) for f in S)); print({k:v for k,v in S[0].items() if k!='vertices'},S[0]['vertices'][0])
import colorsys
for m in sorted({f['material'] for f in S}):
    q=collections.defaultdict(list)
    for f in S:
        if f['material']==m: q[f.get('instance'),f.get('proto')].append(f)
    ks=list(q)[:4]; print(m,len(q),[(k,len(q[k]),np.ptp(pos(q[k]).reshape(-1,3),0).round(1).tolist(),pos(q[k]).reshape(-1,3).min(0).round(1).tolist()) for k in ks])
# un palmier complet : tout ce qui est a moins de 4 m du premier tronc
c=pos([f for k,v in g.items() if k==(23,min(i for p,i in g if p==23)) for f in v]).reshape(-1,3).mean(0)
A=[(p,pos(v)) for (p,i),v in g.items() if np.hypot(*(pos(v).reshape(-1,3).mean(0)-c)[[0,2]])<4]
co={23:(.6,.35,.2),24:(.6,.5,.2),25:(.4,.6,.2),26:(.2,.7,.2),28:(.7,.3,.3),27:(.8,.3,.2)}
L=[('p',np.concatenate([x for _,x in A]),np.concatenate([np.tile(co[p],(len(x),1)) for p,x in A]))]
for p in (23,24,25,26,28):
    k=min(k for k in g if k[0]==p); x=pos(g[k]); L.append((str(p),x,np.tile(co[p],(len(x),1))))
for m in sorted({f['material'] for f in S}):
    q=collections.defaultdict(list)
    for f in S:
        if f['material']==m: q[f.get('instance'),f.get('proto')].append(f)
    x=pos(q[list(q)[0]]); L.append((m,x,np.tile((.3,.6,.3),(len(x),1))))
pickle.dump(L,open(G/'ap2.pkl','wb'))
