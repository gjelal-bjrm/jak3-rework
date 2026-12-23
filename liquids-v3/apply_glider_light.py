"""Vol en planeur depuis le temple : la lumiere du desert reste.
Le jeu d'origine garde au-dessus de la mer la brume sombre bleu-vert prevue pour l'interieur du temple : la lumiere
s'eteint deux secondes apres le decollage. Elle n'est plus posee quand le niveau du vol (hanga) est actif.
Patch idempotent ; ensuite liquids-v3/compile_iso.py out/jak3/iso/TEMX.DGO."""
from pathlib import Path
P = Path(__file__).resolve().parents[1] / 'data/goal_src/jak3/levels/temple/templex-mood.gc'
raw = P.read_bytes().decode('utf-8'); crlf = '\r\n' in raw; s = raw.replace('\r\n', '\n')
old = '''  (let ((v1-0 (-> arg0 current-fog)))
    (set-vector! (-> v1-0 fog-color) 0.0 44.7999 57.5999 1.0)
    (set-vector! (-> v1-0 fog-dists) 131072.0 1843200.0 255.0 128.0)
    (set-vector! (-> v1-0 erase-color) 0.0 0.0 0.0 128.0)
    )
'''
new = '''  ;; remaster : en vol (niveau hanga actif), la lumiere et la brume du desert restent
  (let ((glide (level-get *level* 'hanga)))
    (when (not (and glide (= (-> glide status) 'active)))
''' + '\n'.join('    ' + l if l else l for l in old.rstrip('\n').split('\n')) + '\n      )\n    )\n'
if new in s: print('templex-mood.gc : deja patche')
else:
    assert s.count(old) == 1
    s = s.replace(old, new); P.write_bytes((s.replace('\n', '\r\n') if crlf else s).encode('utf-8')); print('templex-mood.gc : patche')
