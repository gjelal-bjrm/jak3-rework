import numpy as np, sys
from PIL import Image
d=np.load(sys.argv[1]); F,T,S=[d[k].astype(np.float32) for k in 'HTS']; print(F.shape, F.max(), np.percentile(F[F>.001],[50,90,99]), T.max(), S.max())
def rgb(f,t):
    e=1-np.exp(-f*float(sys.argv[3]) ); h=np.clip(e*.9,0,1)[...,None]
    a,b,c,w=[np.array(x) for x in((.55,.05,.01),(1.2,.32,.03),(1.8,.85,.18),(2.,1.5,.7))]
    s=lambda lo,hi:np.clip((h-lo)/(hi-lo),0,1)
    col=a+(b-a)*s(.0,.4)+(c-b)*s(.35,.75)+(w-c)*s(.75,1)
    x=col*e[...,None]; return np.clip(1-np.exp(-1.4*x),0,1)**(1/2.2)
idx=np.linspace(len(F)*.35,len(F)-1,8).astype(int)
I=np.concatenate([rgb(F[i,::-1],T[i]) for i in idx],1); I=Image.fromarray((I*255).astype(np.uint8)); k=1900/I.width; I.resize((1900,int(I.height*k)),3).save(sys.argv[2])
