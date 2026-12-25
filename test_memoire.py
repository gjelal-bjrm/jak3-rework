"""Test de memoire vive : remplit N blocs de 1 Go de nombres connus puis relit plusieurs fois. python(Blender) test_memoire.py [Go] [passes]"""
import sys, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
n = int(sys.argv[1]) if len(sys.argv) > 1 else 60; passes = int(sys.argv[2]) if len(sys.argv) > 2 else 4
W = 1 << 27; base = np.arange(W, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15); t = time.time(); bad = 0
def fill(k): a = np.empty(W, np.uint64); np.bitwise_xor(base, np.uint64((k * 0xD1B54A32D192ED03) & (2**64 - 1)), out=a); return a
def check(k):
    out = []
    for s in range(0, W, 1 << 22):
        e = base[s:s + (1 << 22)] ^ np.uint64((k * 0xD1B54A32D192ED03) & (2**64 - 1)); d = np.flatnonzero(blocks[k][s:s + (1 << 22)] != e)
        for i in d[:3]: out.append((k, s + int(i), hex(int(blocks[k][s + i])), hex(int(e[i]))))
    return out
with ThreadPoolExecutor(8) as ex:
    blocks = list(ex.map(fill, range(n))); print('rempli', n, 'Go en', round(time.time() - t), 's', flush=True)
    for p in range(passes):
        for r in ex.map(check, range(n)):
            for e in r: print('ERREUR', e, flush=True); bad += 1
        print('passe', p + 1, 'erreurs', bad, round(time.time() - t), 's', flush=True)
