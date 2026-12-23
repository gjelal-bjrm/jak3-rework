"""Jak flotte sur la houle affichee : get-height de l'ocean demande la hauteur au moteur (OceanWave.h).
Patch idempotent de data/goal_src/jak3/engine/gfx/ocean/ocean.gc ; ensuite liquids-v3/rebuild_routes.py."""
from pathlib import Path
P = Path(__file__).resolve().parents[1] / 'data/goal_src/jak3/engine/gfx/ocean/ocean.gc'
raw = P.read_bytes().decode('utf-8'); crlf = '\r\n' in raw; s = raw.replace('\r\n', '\n')
if 'pc-remaster-ocean-height' in s:
    print('ocean.gc : deja patche')
else:
  for a, b in (
    ('(defmethod get-height ((this ocean)', '(define-extern pc-remaster-ocean-height (function vector float))\n\n(defmethod get-height ((this ocean)'),
    ('''                       (f26-0 (- 1.0 (fmin 1.0 (/ f1-2 (meters 24)))))
                       )
                  (if (-> this ocean-near-translucent?)
                      (+ (* f26-0 (set-corners! this f30-0 f28-0)) (-> this start-corner y))
                      (-> this start-corner y)
                      )''',
     '''                       (f26-0 (- 1.0 (fmin 1.0 (/ f1-2 (meters 24)))))
                       (wave (pc-remaster-ocean-height arg0))
                       )
                  (cond
                    ((< wave 1000000.0)
                     (+ wave (-> this start-corner y))
                     )
                    ((-> this ocean-near-translucent?)
                      (+ (* f26-0 (set-corners! this f30-0 f28-0)) (-> this start-corner y))
                      )
                    (else
                      (-> this start-corner y)
                      )
                    )''')):
    assert s.count(a) == 1, a[:50]
    s = s.replace(a, b)
  P.write_bytes((s.replace('\n', '\r\n') if crlf else s).encode('utf-8')); print('ocean.gc : patche')

# Eclaboussures, anneaux et tests d'immersion : a la hauteur de la vague, pas du niveau moyen.
W = P.parents[2] / 'common-obs/water.gc'
raw = W.read_bytes().decode('utf-8'); crlf = '\r\n' in raw; s = raw.replace('\r\n', '\n')
a = '(set! (-> this surface-height) (+ (-> this base-height) (-> this base-ocean-offset)))'
b = '(set! (-> this surface-height) (+ (-> this base-height) (if (logtest? (-> this flags) (water-flag use-ocean)) (-> this ocean-offset) (-> this base-ocean-offset))))'
if b in s: print('water.gc : deja patche')
else:
    assert s.count(a) == 1; s = s.replace(a, b)
    W.write_bytes((s.replace('\n', '\r\n') if crlf else s).encode('utf-8')); print('water.gc : patche')
