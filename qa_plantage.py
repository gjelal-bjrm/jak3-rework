"""Traduit le dernier plantage (remaster-crash.log) en noms de fonctions, avec engine-build/.../gk.map."""
import bisect, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent
logs = [p for p in (ROOT / 'remaster-crash.log', ROOT / 'data/remaster-crash.log', ROOT.parents[1] / 'versions/official/v0.3.6/remaster-crash.log') if p.exists()]
if not logs: raise SystemExit('aucun plantage enregistre')
text = max(logs, key=lambda p: p.stat().st_mtime).read_text(errors='replace'); last = text[text.rindex('PLANTAGE'):]
maps = list((ROOT / 'engine-build').rglob('gk.map')); base = None; table = []
for line in maps[0].read_text(errors='replace').splitlines():
    if 'Preferred load address' in line: base = int(line.split()[-1], 16)
    m = re.match(r'\s*[0-9a-f]{4}:[0-9a-f]{8}\s+(\S+)\s+([0-9a-f]{16})\s', line)
    if m and base: table.append((int(m.group(2), 16) - base, m.group(1)))
table.sort(); keys = [t[0] for t in table]
print(last.splitlines()[0])
for a in re.findall(r'gk\+([0-9a-f]+)', last): v = int(a, 16); i = bisect.bisect_right(keys, v) - 1; print(f'  {a:>8}  {table[i][1][:150]}  +{v - keys[i]:x}')
