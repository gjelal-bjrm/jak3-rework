"""Planches numerotees des textures a classer -> qa/pl-<n>.png + qa/pl.txt"""
import json, sys
from PIL import Image, ImageDraw
M=json.load(open('materials-v3/inventaire.json'))
S=[(m,e) for m,e in sorted(M.items(),key=lambda x:-x[1]['a']) if e.get('png') and e['a']>=400 and e['alpha']<.03 and any(t!='shrub' for t in e['arbres'])]
NX,NY,W=12,10,150
open('qa/pl.txt','w').write('\n'.join(f"{i} {m} {e['a']} {e['rep']} {','.join(sorted(e['niveaux'],key=lambda l:-e['niveaux'][l][0])[:3])}" for i,(m,e) in enumerate(S)))
print(len(S), 'textures ; transparentes ou petites :', len(M)-len(S))
for p in range(0,len(S),NX*NY):
    im=Image.new('RGB',(NX*W,NY*(W+14)));d=ImageDraw.Draw(im)
    for k,(m,e) in enumerate(S[p:p+NX*NY]):
        x,y=k%NX*W,k//NX*(W+14); im.paste(Image.open(e['png']).convert('RGB').resize((W-2,W-2)),(x,y+14)); d.text((x+2,y+1),f"{p+k} {m[:22]}",fill=(255,255,255))
    im.save(f'qa/pl-{p//(NX*NY)}.png')
