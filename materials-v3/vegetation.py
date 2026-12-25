"""Planche des vegetaux hors du desert et de Spargus : numero, nom, surface, niveaux -> qa/pv-*.png, qa/pv.txt"""
import json, re, sys
from PIL import Image, ImageDraw
d = json.load(open('materials-v3/inventaire.json', encoding='utf-8'))
V = re.compile(r'leaf|leav|grass|plant|tree|fern|bush|vine|palm|moss|flower|root|weed|frond|bamboo|shrub|foliage|branch|stalk|petal|crop|corn|wheat|cabbage|hedge|ivy|bark|trunk|pine|lily|reed|canopy|mushroom|jungle|hay|stem', re.I)
S = re.compile(r'^(was|des|arena)')
r = []
for n, e in d.items():
    lv = [l for l in e['niveaux'] if not S.match(l)]
    if V.search(n) and lv: r.append((e['a'], n, e, lv))
r.sort(key=lambda x: -x[0]); out = open('qa/pv.txt', 'w'); C, W = 10, 190
for i in range(0, len(r), 60):
    im = Image.new('RGB', (C * W, 6 * (W + 14)), (90, 40, 90)); dr = ImageDraw.Draw(im)
    for k, (a, n, e, lv) in enumerate(r[i:i + 60]):
        x, y = k % C * W, k // C * (W + 14)
        t = Image.open(e['png']).convert('RGBA'); A = t.getchannel('A').point(lambda v: min(255, v * 2)); t = t.resize((W - 4, W - 4)); im.paste(t.convert('RGB'), (x, y + 14), A.resize((W - 4, W - 4)))
        dr.text((x, y + 1), f'{i + k} {n[:27]}', fill=(255, 255, 255))
    im.save(f'qa/pv-{i // 60}.png')
for i, (a, n, e, lv) in enumerate(r): print(i, n, int(a), '+'.join(e['arbres']), 'alpha' if e['alpha'] else '-', ','.join(lv[:6]), file=out)
print(len(r))
