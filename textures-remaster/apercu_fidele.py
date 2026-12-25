import sys, json, glob; sys.argv
from prepare import *
from PIL import ImageDraw
M={e['name']:e for e in json.loads((KIT/'manifest.json').read_text(encoding='utf-8'))}; N=sys.argv[1:]
im=Image.new('RGB',(4*390,len(N)*404//1))
for i,n in enumerate(N):
    e=M[n]; g=Image.open(KIT/'resultats'/f'{n}.png').convert('RGB'); nx,ny=e['tiles']; tw,th=g.width/nx,g.height/ny
    g=g.crop((int(nx//2*tw),int(ny//2*th),int((nx//2+1)*tw),int((ny//2+1)*th))).resize((1024,1024)); o=np.asarray(Image.open(ROOT/e['source']).convert('RGB'))
    f=Image.fromarray(faithful(np.asarray(g,float),o).astype(np.uint8))
    for k,a in enumerate((Image.fromarray(o),g,f,f.crop((0,0,390,390)))): im.paste(a.resize((386,386)),(k*390,i*404+14))
    ImageDraw.Draw(im).text((2,i*404),f'{n} {o.shape}')
im.save(ROOT/'qa/_z.png')
