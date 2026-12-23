"""Lecture verifiee d'un gros fichier. Si l'empreinte est fausse, relit le disque en contournant le cache memoire de
Windows (ce qui vide aussi la copie abimee), note les bits differents dans qa/memoire-log.txt, puis reverifie."""
import ctypes, hashlib, time
from ctypes import wintypes as w
from pathlib import Path
ROOT = Path(__file__).resolve().parent


def direct(path):
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateFileW.restype = w.HANDLE; k.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    k.VirtualAlloc.restype = ctypes.c_void_p; k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, w.DWORD, w.DWORD]
    k.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, w.DWORD]
    k.ReadFile.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD), w.LPVOID]
    k.CloseHandle.argtypes = [w.HANDLE]
    h = k.CreateFileW(str(path), 0x80000000, 7, None, 3, 0x20000000, None)
    if h == w.HANDLE(-1).value: raise OSError(ctypes.get_last_error())
    size = 1 << 22; buf = k.VirtualAlloc(None, size, 0x3000, 4); n = w.DWORD(); out = []
    try:
        while k.ReadFile(h, buf, size, ctypes.byref(n), None) and n.value:
            out.append(ctypes.string_at(buf, n.value))
            if n.value < size: break
    finally:
        k.CloseHandle(h); k.VirtualFree(buf, 0, 0x8000)
    return b''.join(out)


def conforme(path, expected):
    """True si le fichier a l'empreinte attendue, apres relecture du disque si la copie en memoire est abimee."""
    path = Path(path)
    if not path.is_file(): return False
    cached = path.read_bytes()
    if hashlib.sha256(cached).hexdigest() == expected: return True
    for _ in range(3):
        disk = direct(path)
        if hashlib.sha256(disk).hexdigest() == expected: break
    else: return False                                   # le disque aussi est different : vrai fichier modifie
    bad = [i for o in range(0, len(disk), 65536) if disk[o:o + 65536] != cached[o:o + 65536]
           for i in range(o, min(o + 65536, len(disk))) if disk[i] != cached[i]]
    lines = [f'{time.strftime("%Y-%m-%d %H:%M:%S")} {path.name} : {len(bad)} octet(s) abime(s) en memoire, disque intact']
    lines += [f'  {i:#x} disque {disk[i]:08b} memoire {cached[i]:08b}' for i in bad[:16]]
    (ROOT / 'qa').mkdir(exist_ok=True)
    with open(ROOT / 'qa/memoire-log.txt', 'a', encoding='utf-8') as f: f.write('\n'.join(lines) + '\n')
    print('MEMOIRE :', lines[0])
    return hashlib.sha256(path.read_bytes()).hexdigest() == expected
