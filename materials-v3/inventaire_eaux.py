"""Eaux a texture animee, par niveau : surface, pente, hauteur, un point d'exemple. python materials-v3/inventaire_eaux.py <dossier temporaire> -> qa/eaux.txt"""
import json, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; T = Path(sys.argv[1]); FR3 = (R / '../../active/jak3/data/out/jak3/fr3').resolve(); out = []
for src in sorted(FR3.glob('*.fr3')):
    l = src.stem
    if l == 'GAME': continue
    r = subprocess.run([str(R / 'engine-build/bin/Release/palace_mesh_bridge.exe'), '--anim-bounds', str(src), str(T / 'o.json')], capture_output=True, text=True)
    if r.returncode: print(l, 'ECHEC'); continue
    for d in json.loads((T / 'o.json').read_text()):
        if d['geom']: continue
        A = up = 0.; s = d['strip']; best = None
        for i in range(len(s) - 2):
            if None in s[i:i + 3]: continue
            p = s[i:i + 3]; a = [p[1][k] - p[0][k] for k in range(3)]; c = [p[2][k] - p[0][k] for k in range(3)]
            x = (a[1] * c[2] - a[2] * c[1], a[2] * c[0] - a[0] * c[2], a[0] * c[1] - a[1] * c[0]); q = sum(v * v for v in x) ** .5 / 2; A += q; up += abs(x[1]) / 2
            if not best or q > best[0]: best = (q, [sum(v[k] for v in p) / 3 for k in range(3)])
        if best: out.append(f"{l:9s} {d['material']:32s} {d['type']:5s} aire={A:7.0f} plat={up / max(A, 1e-6):.2f} y={d['min'][1]:.0f}..{d['max'][1]:.0f} ex=({best[1][0]:.0f},{best[1][1]:.0f},{best[1][2]:.0f})")
(R / 'qa/eaux.txt').write_text('\n'.join(out)); print('\n'.join(out))
