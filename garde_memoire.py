"""Garde-memoire : trouve les zones abimees de la memoire vive et les garde occupees, pour qu'aucun autre programme ne les recoive.
  <python de Blender> garde_memoire.py [Go a laisser libres = 14]
Rien n'est change dans Windows : la protection dure tant que ce programme tourne. Etat : qa/garde-memoire.txt"""
import ctypes as C, sys, time, os
from ctypes import wintypes as W
import numpy as np
from concurrent.futures import ThreadPoolExecutor
K = C.WinDLL('kernel32', use_last_error=True)
K.VirtualAlloc.restype = C.c_void_p; K.VirtualAlloc.argtypes = [C.c_void_p, C.c_size_t, W.DWORD, W.DWORD]
K.VirtualFree.argtypes = [C.c_void_p, C.c_size_t, W.DWORD]; K.VirtualLock.argtypes = [C.c_void_p, C.c_size_t]
K.GetCurrentProcess.restype = W.HANDLE; K.SetProcessWorkingSetSize.argtypes = [W.HANDLE, C.c_size_t, C.c_size_t]
class MS(C.Structure): _fields_ = [('n', W.DWORD), ('load', W.DWORD)] + [(k, C.c_ulonglong) for k in ('tot', 'free', 'pt', 'pf', 'vt', 'vf', 'x')]
m = MS(); m.n = C.sizeof(m); K.GlobalMemoryStatusEx(C.byref(m))
leave = float(sys.argv[1]) if len(sys.argv) > 1 else 14
S = 4 << 20; N = max(0, int((m.free / 2**30 - leave) * 1024 / 4)); Q = S // 8
base = np.arange(Q, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15)
root = os.path.dirname(os.path.abspath(__file__)); state = os.path.join(root, 'qa', 'garde-memoire.txt')
def say(t):
    print(t, flush=True); open(state, 'a', encoding='utf-8').write(time.strftime('%d/%m %H:%M:%S ') + t + '\n')
open(state, 'w').close(); t0 = time.time()
ptr = [p for p in (K.VirtualAlloc(None, S, 0x3000, 4) for _ in range(N)) if p]
arr = [np.frombuffer((C.c_ubyte * S).from_address(p), np.uint64) for p in ptr]; bad = {}
def key(k, inv): return np.uint64(((k * 0xD1B54A32D192ED03) ^ (0xFFFFFFFFFFFFFFFF if inv else 0)) & (2**64 - 1))
def fill(a): np.bitwise_xor(base, key(a[0], a[1]), out=arr[a[0]])
def check(a):
    d = np.flatnonzero(arr[a[0]] != (base ^ key(*a))); return [(a[0], int(i) * 8 // 4096, hex(int(arr[a[0]][i] ^ base[i] ^ key(*a)))) for i in d]
with ThreadPoolExecutor(8) as ex:
    for inv in (0, 1):                                                  # motif puis son contraire : bit colle a 1 ou a 0
        list(ex.map(fill, ((k, inv) for k in range(len(ptr))), chunksize=32))
        for _ in range(2):
            for r in ex.map(check, ((k, inv) for k in range(len(ptr))), chunksize=32):
                for k, page, bits in r: bad.setdefault((k, page), set()).add(bits)
K.SetProcessWorkingSetSize(K.GetCurrentProcess(), 200 << 20, 400 << 20)
keep = {k for k, _ in bad}; locked = sum(bool(K.VirtualLock(ptr[k] + page * 4096, 4096)) for k, page in bad)
arr = None
for k, p in enumerate(ptr):
    if k not in keep: K.VirtualFree(p, 0, 0x8000)
say(f'{len(ptr) * 4 / 1024:.0f} Go testes en {time.time() - t0:.0f} s : {len(bad)} page(s) abimee(s), {locked} gardee(s) ; bits {sorted(b for v in bad.values() for b in v)}')
say('PROTEGE' if bad and locked == len(bad) else 'RIEN TROUVE (la zone abimee est peut-etre deja prise par un programme ouvert)' if not bad else 'VERROU INCOMPLET')
while bad: time.sleep(3600)
