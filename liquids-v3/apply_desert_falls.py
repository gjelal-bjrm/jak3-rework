"""Arc-en-ciel de la grande cascade du desert : trois fois plus discret (il s'additionnait jusqu'au blanc).
Patch idempotent de data/goal_src/jak3/levels/desert/desert-part.gc ; ensuite liquids-v3/compile_iso.py out/jak3/iso/DST.DGO."""
from pathlib import Path
P = Path(__file__).resolve().parents[1] / 'data/goal_src/jak3/levels/desert/desert-part.gc'
raw = P.read_bytes().decode('utf-8'); crlf = '\r\n' in raw; s = raw.replace('\r\n', '\n')
i = s.index('(defpart 1481'); j = s.index('(defpart 1484'); part = s[i:j]
old, new = '(:r 180.0 70.0)', '(:r 52.0 16.0)'
if new in part: print('desert-part.gc : deja patche')
else:
    assert part.count(old) == 1
    s = s[:i] + part.replace(old, new) + s[j:]
    P.write_bytes((s.replace('\n', '\r\n') if crlf else s).encode('utf-8')); print('desert-part.gc : arc-en-ciel adouci')
