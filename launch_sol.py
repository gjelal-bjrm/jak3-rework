"""Recherche du sol solide dans le jeu ouvert. Partage par launch.py (placement de Jak) et qa_sol.py (controle)."""
import socket, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parent
PORT = 8189


def ground_form(tag, x, y, z, depth):
    """Forme GOAL : ecrit « SOL <tag> oui|non <hauteur m> » dans le journal du jeu (1 m = 4096 unites)."""
    return ("(let ((sol-from (new 'stack-no-clear 'vector)) (sol-hit (new 'stack-no-clear 'vector))) "
            f"(set! (-> sol-from x) {x * 4096.0!r}) (set! (-> sol-from y) {y * 4096.0!r}) (set! (-> sol-from z) {z * 4096.0!r}) "
            "(set! (-> sol-from w) 1.0) (set! (-> sol-hit y) 0.0) "
            f"(if (find-collision-below sol-hit sol-from {depth * 4096.0!r}) "
            f'(format 0 "SOL {tag} oui ~f~%" (/ (-> sol-hit y) 4096.0)) (format 0 "SOL {tag} non 0.0~%")))')


def connect():
    s = socket.create_connection(('127.0.0.1', PORT), timeout=5); s.settimeout(1)
    try: s.recv(1024)
    except socket.timeout: pass
    return s


def send(sock, form):
    d = form.encode('utf-8'); sock.sendall(struct.pack('<II', len(d), 10) + d)


def read_log(variant=None):
    logs = [ROOT / f'{v}-runtime.log' for v in ([variant] if variant else ['remaster', 'original'])]
    logs = [p for p in logs if p.exists()]
    return max(logs, key=lambda p: p.stat().st_mtime).read_text(encoding='utf-8', errors='replace') if logs else ''
