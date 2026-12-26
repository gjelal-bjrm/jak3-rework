from commun import *
F=[f for f in exporte(['waspala-glass-03','waspala-corgmetal','waspala-ceiling-frame'],pal=False) if f['geom']==0]
for m in ('waspala-glass-03','waspala-corgmetal'):
    P=pos([f for f in F if f['material']==m]); n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); a=np.linalg.norm(n,axis=1)/2; c=P.mean(1); w=np.degrees(np.arctan2(c[:,2]+461,c[:,0]-2009))%360
    print(m); [print(k*30,round(a[(w>=k*30)&(w<k*30+30)].sum()), end=' | ') for k in range(12)]; print(np.hypot(c[:,0]-2009,c[:,2]+461).min(),np.hypot(c[:,0]-2009,c[:,2]+461).max())
