"""Appartements habites de Spargus, version 3 : a la taille des passants de la rue (3 m dans le jeu).

  blender --background --python author_rooms.py -- [filtre] [--apercu]

Tout est ecrit en metres « humains » (une personne = 1,75 m) puis multiplie par S = 1,7 : c'est le rapport des passants
natifs. Appui de fenetre a 80 cm du sol, vraie menuiserie (chassis, traverse, claustra, volets), habitants pres de
l'ouverture. Chaque piece est faite pour SA fenetre. Lumiere precalculee par sommet (rayons) : r = creux, g = jour recu
par l'ouverture, b = lampe, a = variation de l'objet ; city_interior.frag les dose selon l'heure.
Repere moteur : x a droite vu de la rue, y haut, z negatif vers le fond, origine 10 cm sous l'appui, 54 cm derriere la facade.
"""
from pathlib import Path
import bpy, bmesh, math, json, random, hashlib, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = Path(__file__).resolve().parent
S = 1.7; SILL = .80; FU = .1 - SILL * S          # sol de la piece dans le repere moteur
# nom : couleur, rugosite, matiere du shader
M = {'enduit': ((.60, .50, .375), .95, 1), 'enduit bas': ((.50, .345, .245), .9, 1), 'pierre': ((.40, .34, .26), .9, 2), 'sol': ((.47, .37, .26), .9, 3),
     'bois': ((.158, .104, .066), .62, 4), 'bois clair': ((.27, .185, .115), .7, 4), 'bois peint': ((.150, .205, .205), .72, 11),
     'cuivre': ((.52, .27, .13), .34, 5), 'bronze': ((.13, .105, .075), .45, 5), 'toile rouge': ((.36, .105, .070), .95, 6), 'toile ocre': ((.40, .27, .125), .95, 6),
     'toile bleue': ((.085, .125, .205), .95, 6), 'lin': ((.62, .55, .43), .95, 7), 'terre cuite': ((.42, .205, .115), .8, 8), 'terre claire': ((.55, .41, .275), .8, 8),
     'tapis': ((.34, .095, .065), 1., 9), 'plante': ((.145, .20, .060), .6, 10), 'osier': ((.45, .32, .165), .85, 12), 'verre': ((1., .56, .20), .3, 0), 'braise': ((1., .36, .07), .3, 0),
     'nuit': ((.10, .08, .06), 1., 1)}
NAMES = list(M); EMISSIVE = {'verre', 'braise'}
rnd = random.Random(1)


# ---- outils de modelisation (metres humains, y vers le haut) ----
def B(p): return (p[0], -p[2], p[1])
def done(o, mat, uv='grain', smooth=False):
    o['mat'] = NAMES.index(mat); o['uvm'] = uv
    o.data.materials.append(bpy.data.materials[mat])
    if smooth:
        for f in o.data.polygons: f.use_smooth = True
    return o


def box(p, size, mat, bevel=.012, rot=(0, 0, 0), jitter=0., uv='grain'):
    bpy.ops.mesh.primitive_cube_add(size=1, location=B(p)); o = bpy.context.object
    o.dimensions = (max(size[0], .002), max(size[2], .002), max(size[1], .002)); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if jitter:
        for v in o.data.vertices: v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * jitter
    o.rotation_euler = (rot[0], -rot[2], rot[1])
    if bevel and min(size) > .012:
        m = o.modifiers.new('b', 'BEVEL'); m.width = min(bevel, min(size) * .35); m.segments = 2
        for f in o.data.polygons: f.use_smooth = True
        m = o.modifiers.new('n', 'WEIGHTED_NORMAL'); m.keep_sharp = True
    return done(o, mat, uv)


def mesh(verts, faces, mat, uv='grain', smooth=True):
    d = bpy.data.meshes.new('m'); d.from_pydata([B(v) for v in verts], [], faces); d.update()
    o = bpy.data.objects.new('m', d); bpy.context.collection.objects.link(o); return done(o, mat, uv, smooth)


def lathe(p, profile, mat, n=26, squash=0., uv='lathe'):
    """Tournage : profile = [(rayon, hauteur)] ; legere irregularite de main."""
    a0 = rnd.random() * 6; V = []; F = []
    for r, y in profile:
        for i in range(n):
            a = i * math.tau / n; k = r * (1 + squash * math.sin(2 * a + a0) + squash * .5 * math.sin(3 * a + y * 7))
            V.append((p[0] + math.cos(a) * k, p[1] + y, p[2] + math.sin(a) * k))
    for j in range(len(profile) - 1):
        for i in range(n): F.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)[::-1])
    return mesh(V, F, mat, uv)


JARS = [[(.55, 0), (.72, .04), (.95, .22), (1, .42), (.9, .62), (.62, .80), (.44, .88), (.42, .94), (.52, 1.0), (.47, 1.0), (.36, .93), (.36, .7)],
        [(.45, 0), (.5, .03), (.8, .30), (.98, .55), (.94, .72), (.68, .86), (.60, .90), (.72, .97), (.66, .97), (.5, .88), (.5, .6)],
        [(.62, 0), (.66, .03), (.70, .5), (.62, .66), (.34, .78), (.28, .92), (.38, 1.0), (.33, 1.0), (.2, .9), (.2, .7)]]
def jar(p, h, r, mat=None, kind=None):
    mat = mat or rnd.choice(('terre cuite', 'terre cuite', 'terre claire')); prof = JARS[rnd.randrange(3) if kind is None else kind]
    return lathe(p, [(a * r, b * h) for a, b in prof], mat, 26, .012)
def bowl(p, r, mat='terre claire'): return lathe(p, [(.35 * r, 0), (.42 * r, .03 * r), (.8 * r, .28 * r), (r, .55 * r), (.95 * r, .56 * r), (.7 * r, .26 * r), (0, .12 * r)], mat, 22, .01)
def rod(a, b, r, mat, n=8, uv='grain'):
    A, C = Vector(B(a)), Vector(B(b)); d = C - A
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=d.length, location=(A + C) / 2); o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return done(o, mat, uv, True)


def pillow(p, size, mat, rot=(0, 0, 0), puff=2.6):
    """Coussin : superellipsoide aplati aux coins, un peu affaisse."""
    n, k = 20, 12; V = []; F = []; e = lambda c, q: math.copysign(abs(c) ** q, c)
    ca, sa = math.cos(rot[1]), math.sin(rot[1]); cx, sx = math.cos(rot[0]), math.sin(rot[0]); cz, sz = math.cos(rot[2]), math.sin(rot[2])
    for j in range(k + 1):
        t = -math.pi / 2 + math.pi * j / k
        for i in range(n):
            a = i * math.tau / n; q = 2 / puff; c = e(math.cos(t), .55)
            x, y, z = e(math.cos(a), q) * c * size[0] / 2, e(math.sin(t), 1.) * size[1] / 2, e(math.sin(a), q) * c * size[2] / 2
            y *= 1 - .22 * (abs(2 * x / size[0]) ** 3 + abs(2 * z / size[2]) ** 3); y += .012 * math.sin(x * 21 + p[0] * 9) * math.sin(z * 17)
            y, z = y * cx - z * sx, y * sx + z * cx; x, y = x * cz - y * sz, x * sz + y * cz; x, z = x * ca + z * sa, -x * sa + z * ca
            V.append((p[0] + x, p[1] + y, p[2] + z))
    for j in range(k):
        for i in range(n): F.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)[::-1])
    return mesh(V, F, mat, 'planar')


def curtain(a, b, top, bottom, mat, folds=7, amp=.035, gather=0., n=None):
    """Rideau plisse de a a b (x, z) ; gather : resserre vers le bas (embrasse)."""
    n = n or folds * 8; k = 14; V = []; F = []; dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz); nx, nz = -dz / L, dx / L; ph = rnd.random() * 6
    for j in range(k + 1):
        t = j / k; y = top + (bottom - top) * t; g = 1 - gather * math.sin(min(t * 1.6, 1) * math.pi / 2) if t < .62 else 1 - gather * (1 - .5 * (t - .62) / .38)
        for i in range(n + 1):
            u = i / n; w = amp * (.5 + .7 * t) * (math.sin(u * folds * math.tau + ph) + .35 * math.sin(u * folds * 2.3 * math.tau + ph * 2))
            V.append((a[0] + dx * u * g + nx * w, y + .01 * math.sin(u * 40), a[1] + dz * u * g + nz * w))
    for j in range(k):
        for i in range(n): F.append((j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i))
    return mesh(V, F, mat, 'cloth')


def leaves(p, n, length, mat='plante', droop=.5, width=.05, up=1.):
    for i in range(n):
        a = i * 2.4 + rnd.random() * .5; L = length * rnd.uniform(.65, 1.1); V = []; F = []; c, s = math.cos(a), math.sin(a); el = rnd.uniform(.35, 1.) * up
        for j in range(6):
            t = j / 5; r = L * t * (.45 + .4 * (1 - el)); y = L * (t * el - droop * t * t); w = width * math.sin(math.pi * min(.12 + t * .88, 1)) + .002
            V += [(p[0] + c * r - s * w, p[1] + y, p[2] + s * r + c * w), (p[0] + c * r, p[1] + y - w * .35, p[2] + s * r), (p[0] + c * r + s * w, p[1] + y, p[2] + s * r - c * w)]
        for j in range(5):
            for q in (0, 1): F.append((j * 3 + q, j * 3 + q + 1, j * 3 + q + 4, j * 3 + q + 3))
        mesh(V, F, mat, 'cloth')


def wall(axis, at, u0, u1, y0, y1, thick, mat, holes=(), step=.22):
    """Mur epais (axis 'z' : plan z = at, u = x ; 'x' : plan x = at, u = z) avec ouvertures (u0, u1, y0, y1, arc). Grille fine : la lumiere s'y precalcule."""
    def cut(u, y):
        for h0, h1, a, b, arc in holes:
            if h0 < u < h1 and a < y < b:
                if not arc: return True
                c, r = (h0 + h1) / 2, (h1 - h0) / 2; s = b - r
                if y < s or (u - c) ** 2 + (y - s) ** 2 < r * r: return True
        return False
    us = {u0, u1}; ys = {y0, y1}
    for h0, h1, a, b, arc in holes:
        us |= {max(h0, u0), min(h1, u1)}; ys |= {max(a, y0), min(b, y1)}
        if arc:
            r = (h1 - h0) / 2; us |= {(h0 + h1) / 2 - r * math.cos(k * math.pi / 24) for k in range(25)}; ys |= {b - r + r * math.sin(k * math.pi / 24) for k in range(13)}
    def fill(v):
        v = sorted(v); out = [v[0]]
        for q in v[1:]:
            if q - out[-1] < 1e-4: continue
            n = max(1, math.ceil((q - out[-1]) / step)); a = out[-1]; out += [a + (q - a) * i / n for i in range(1, n + 1)]
        return out
    us, ys = fill(u for u in us if u0 <= u <= u1), fill(y for y in ys if y0 <= y <= y1); V = {}; P = []; F = []
    def vert(i, j, side):
        k = (i, j, side)
        if k not in V:
            V[k] = len(P); d = at + (thick if side else 0); bump = 0 if holes and any(abs(us[i] - h) < .02 for q in holes for h in q[:2]) else .008 * math.sin(us[i] * 5 + ys[j] * 3 + at) * math.sin(ys[j] * 4.1)
            P.append((us[i], ys[j], d + bump) if axis == 'z' else (d + bump, ys[j], us[i]))
        return V[k]
    solid = lambda i, j: 0 <= i < len(us) - 1 and 0 <= j < len(ys) - 1 and not cut((us[i] + us[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2)
    for i in range(len(us) - 1):
        for j in range(len(ys) - 1):
            if not solid(i, j): continue
            F.append([vert(i, j, 0), vert(i + 1, j, 0), vert(i + 1, j + 1, 0), vert(i, j + 1, 0)]); F.append([vert(i, j, 1), vert(i, j + 1, 1), vert(i + 1, j + 1, 1), vert(i + 1, j, 1)])
            for (di, dj), (p, q) in {(-1, 0): ((i, j), (i, j + 1)), (1, 0): ((i + 1, j), (i + 1, j + 1)), (0, -1): ((i, j), (i + 1, j)), (0, 1): ((i, j + 1), (i + 1, j + 1))}.items():
                if not solid(i + di, j + dj): F.append([vert(*p, 0), vert(*q, 0), vert(*q, 1), vert(*p, 1)])
    return mesh(P, F, mat, 'planar', False)


def slab(x0, x1, z0, z1, y, mat, step=.25, thick=.06, wob=0.):
    nx, nz = max(1, round((x1 - x0) / step)), max(1, round((z1 - z0) / step)); V = []; F = []
    for j in range(nz + 1):
        for i in range(nx + 1): V.append((x0 + (x1 - x0) * i / nx, y + wob * math.sin(i * 2.1 + j) * .5, z0 + (z1 - z0) * j / nz))
    for j in range(nz):
        for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
    return mesh(V, F, mat, 'planar', False)


def arch(x, r, top, z, y0=0.):
    """Encadrement de pierre d'une arche : piedroits et claveaux."""
    s = top - r; w = .09
    for sg in (-1, 1): box((x + sg * (r + w / 2 - .012), (y0 + s) / 2, z), (w, s - y0, .07), 'pierre', .012, jitter=.004)
    for i in range(9):
        a0, a1 = math.pi * i / 9 + .012, math.pi * (i + 1) / 9 - .012; V = []
        for d in (-.035, .04):
            for a in (a0, (a0 + a1) / 2, a1):
                for q in (r - .014, r + w): V.append((x + math.cos(a) * q, s + math.sin(a) * q, z + d))
        F = [(6, 7, 9, 8), (8, 9, 11, 10), (0, 2, 3, 1), (2, 4, 5, 3), (0, 6, 8, 2), (2, 8, 10, 4), (1, 3, 9, 7), (3, 5, 11, 9), (0, 1, 7, 6), (4, 10, 11, 5)]; mesh(V, F, 'pierre', 'planar', False)


# ---- piece et menuiserie ----
class Room:
    def __init__(r, w, h, left, right, depth, door=None, niche=None, ceil=2.62, right_open=None):
        """w, h : ouverture (m humains) ; left, right : murs ; right_open : seconde fenetre (z0, z1) du mur droit."""
        r.w, r.h, r.l, r.r, r.d, r.c = w, h, -left, right, depth, ceil; t = .22
        slab(r.l, r.r, -depth, 0, 0, 'sol'); slab(r.l, r.r, -depth, 0, ceil, 'enduit')
        holes = []
        if door is not None: holes.append((door - .46, door + .46, -.01, 2.08, True))
        if niche is not None: holes.append((niche - .42, niche + .42, 1.02, 1.82, True))
        wall('z', -depth, r.l, r.r, 0, ceil, -t, 'enduit', holes)
        wall('x', r.l, -depth, 0, 0, ceil, -t, 'enduit')
        wall('x', r.r, -depth, 0, 0, ceil, t, 'enduit', [(right_open[0], right_open[1], SILL, SILL + h, False)] if right_open else ())
        wall('z', -.26, r.l, r.r, 0, max(ceil, SILL + h + .1), .26, 'enduit', [(-w / 2, w / 2, SILL, SILL + h, False)])
        # soubassement peint a la chaux rouge, limite irreguliere : un repere d'echelle a hauteur de taille
        for (a, b, ax, at, sg) in ((r.l, r.r, 'z', -depth + .012, 1), (-depth, -.27, 'x', r.l + .012, 1), (-depth, -.27, 'x', r.r - .012, -1)):
            hs = [(door - .46, door + .46, -.01, 2.08, True)] if ax == 'z' and door is not None else [(right_open[0], right_open[1], SILL, 3, False)] if ax == 'x' and sg < 0 and right_open else ()
            wall(ax, at, a, b, .0, .66, -.01 * sg, 'enduit bas', hs)
        if niche is not None:
            arch(niche, .42, 1.82, -depth + .01, 1.02)
            wall('z', -depth - .30, niche - .5, niche + .5, .95, 1.9, -.03, 'enduit'); box((niche, 1.03, -depth - .09), (.90, .045, .30), 'bois')
        if door is not None:      # couloir : on devine la suite de la maison
            wall('z', -depth - .85, door - .8, door + .8, 0, 2.4, -.04, 'nuit'); slab(door - .8, door + .8, -depth - .85, -depth, 0, 'sol')
            for x in (-.8, .8): wall('x', door + x, -depth - .85, -depth - .2, 0, 2.4, .04 * (1 if x > 0 else -1), 'nuit')
            slab(door - .8, door + .8, -depth - .85, -depth, 2.4, 'nuit')
            arch(door, .46, 2.08, -depth + .01)
        box(((r.l + r.r) / 2, ceil - .185, -depth + .05), (r.r - r.l, .10, .10), 'bois', .015, jitter=.006)      # sabliere sous les poutres
        # plafond : poutres rondes irregulieres et lattis
        x = r.l + .25
        while x < r.r - .1:
            rod((x, ceil - .075, -depth), (x + rnd.uniform(-.03, .03), ceil - .075, -.02), rnd.uniform(.065, .085), 'bois', 10); x += .62
    def jars_in_niche(r, x):
        for i, dx in enumerate((-.24, .02, .26)): jar((x + dx, 1.053, -r.d - .10), rnd.uniform(.20, .36), rnd.uniform(.07, .10))


def joinery(w, h, left='ouvert', right='ouvert', lattice=.42, mullion=True, outside=True, paint='bois peint', head=None):
    """Menuiserie dans l'epaisseur du mur (z 0,02 a 0,14). left/right : ouvert | ferme | entrouvert | aucun."""
    y0, y1 = SILL, SILL + h; z = .10; top = min(y1, head or y1); f = .075
    if top < y1:
        for i in range(4): box((0, top + (y1 - top) * (i + .5) / 4, z + .004 * (i % 2)), (w, (y1 - top) / 4 - .006, .045), 'bois', .008, jitter=.003)
        box((0, top, z), (w, .10, .12), 'bois', .015)
    for s in (-1, 1): box((s * (w / 2 - f / 2), (y0 + y1) / 2, z), (f, h, .11), 'bois', .012)
    box((0, top - f / 2, z), (w, f, .11), 'bois'); box((0, y0 + .025, z - .10), (w + .02, .05, .42), 'bois clair', .012, jitter=.004)
    yt = top - f - lattice
    if lattice:                                      # claustra en haut : baguettes croisees
        box((0, yt, z), (w - 2 * f, .05, .08), 'bois'); W = w - 2 * f; n = round(W / .105); k = max(2, round(lattice / .105))
        for i in range(1, n): rod((-W / 2 + W * i / n, yt, z), (-W / 2 + W * i / n, top - f, z), .0115, 'bois', 6)
        for j in range(1, k): rod((-W / 2, yt + lattice * j / k, z + .008), (W / 2, yt + lattice * j / k, z + .008), .0115, 'bois', 6)
        for i in range(1, n):
            for j in range(1, k): lathe((-W / 2 + W * i / n, yt + lattice * j / k - .02, z + .004), [(.004, 0), (.022, .02), (.004, .04)], 'bois', 6)
    if mullion: box((0, (y0 + yt) / 2, z), (.06, yt - y0, .08), 'bois', .012)
    H = yt - y0 - .06; L = w / 2 - f - (.03 if mullion else 0)
    for s, state in ((-1, left), (1, right)):
        if state == 'aucun': continue
        hinge = s * (w / 2 - (0 if state == 'ouvert' and outside else f)); hz = .34 if state == 'ouvert' and outside else z + .02
        ang = {'ferme': 0, 'entrouvert': .55, 'ouvert': 2.05 if outside else -1.50}[state]; ca, sa = math.cos(ang), math.sin(ang); yaw = ang * s
        def P(u, y, d=0): return (hinge - s * u * ca + d * sa * s, y, hz + u * sa + d * ca)
        def part(u0, u1, a, b, d, th, mat, tilt=0):
            c = P((u0 + u1) / 2, (a + b) / 2, d); return box(c, (u1 - u0, b - a, th), mat, .006, (tilt, yaw, 0))
        yb = y0 + .055
        part(0, .06, yb, yb + H, 0, .035, paint); part(L - .06, L, yb, yb + H, 0, .035, paint)
        for yy in (yb + .035, yb + H * .42, yb + H - .035): part(.06, L - .06, yy - .035, yy + .035, 0, .032, paint)
        for a, b in ((yb + .07, yb + H * .42 - .035), (yb + H * .42 + .035, yb + H - .07)):
            n = max(3, round((b - a) / .062))
            for i in range(n): c = a + (b - a) * (i + .5) / n; part(.06, L - .06, c - .034, c + .034, 0, .009, paint, .75)


# ---- meubles ----
def lantern(x, y, z, top, r=.10):
    rod((x, y + .24, z), (x, top, z), .005, 'bronze', 6); lathe((x, y - .13, z), [(.02, -.05), (.05, -.02), (r * .9, 0), (r, .02), (r * .9, .03)], 'cuivre', 12); lathe((x, y + .10, z), [(r * .95, 0), (r, .02), (r * .55, .09), (.02, .14), (.012, .16)], 'cuivre', 12)
    lathe((x, y - .10, z), [(r * .55, 0), (r * .72, .06), (r * .72, .14), (r * .5, .20)], 'verre', 12, uv='lathe')
    for i in range(8): a = i * math.tau / 8; rod((x + math.cos(a) * r * .93, y - .11, z + math.sin(a) * r * .93), (x + math.cos(a) * r * .93, y + .11, z + math.sin(a) * r * .93), .006, 'cuivre', 5)
def rug(x, z, w, d, rot=0.):
    o = slab(-w / 2, w / 2, -d / 2, d / 2, 0, 'tapis', .12, wob=.006); o['uvm'] = 'center'; o['half'] = (w / 2, d / 2)
    o.location = B((x, .016, z)); o.rotation_euler.z = rot
def divan(x0, z0, z1, sg):
    """Banquette maconnee le long d'un mur lateral (x0 = mur, sg = +1 vers la droite)."""
    zc, L = (z0 + z1) / 2, abs(z1 - z0); box((x0 + sg * .40, .17, zc), (.80, .34, L), 'enduit', .03, uv='planar'); box((x0 + sg * .795, .345, zc), (.05, .05, L), 'bois')
    n = max(2, round(L / .75)); T = ('toile bleue', 'toile rouge')
    for i in range(n): pillow((x0 + sg * .42, .465, z0 + (z1 - z0) * (i + .5) / n), (.80, .22, L / n * 1.0), T[i % 2], puff=5)
    for i in range(n + 1): pillow((x0 + sg * .14, .72, z0 + (z1 - z0) * (i + .5) / (n + 1)), (.17, .44, L / (n + 1) * .95), ('toile ocre', 'toile rouge', 'lin')[i % 3], (0, 0, -sg * .22 if sg > 0 else .22), 3.2)
def tray_table(x, z, h=.34, r=.36):
    for i in range(3): a = i * math.tau / 3 + .4; rod((x + math.cos(a) * r * .72, 0, z + math.sin(a) * r * .72), (x - math.cos(a) * r * .6, h, z - math.sin(a) * r * .6), .015, 'bois')
    lathe((x, h, z), [(.01, .0), (r * .95, .0), (r, .025), (r * .97, .028), (r * .92, .012), (.01, .012)], 'cuivre', 32)
    lathe((x - .10, h + .012, z + .03), [(.05, 0), (.085, .05), (.08, .11), (.045, .16), (.03, .17), (.034, .185), (.01, .215)], 'cuivre', 18); rod((x - .02, h + .08, z + .03), (x + .065, h + .165, z + .03), .010, 'cuivre', 6)
    for a in (.3, 1.5, 2.6): bowl((x + math.cos(a) * r * .55, h + .013, z + math.sin(a) * r * .55), .038)
def shelf(x, y, z, w, n, d=.22, wallx=0):
    """Etagere garnie ; wallx = +-1 : contre un mur lateral, w compte alors en profondeur."""
    size = (d, .035, w) if wallx else (w, .035, d); box((x, y, z), size, 'bois', .008, jitter=.003)
    for i in range(n):
        u = -w / 2 + w * (i + .5) / n + rnd.uniform(-.02, .02); p = (x, y + .018, z + u) if wallx else (x + u, y + .018, z); k = rnd.random()
        if k < .62: jar(p, rnd.uniform(.15, .27), rnd.uniform(.05, .08))
        elif k < .8: bowl(p, .085); bowl((p[0], p[1] + .025, p[2]), .08)
        else: box((p[0], p[1] + .045, p[2]), (.15, .09, .15), 'osier', .02)
def basket(p, r, h): lathe(p, [(r * .7, 0), (r * .92, h * .3), (r, h * .7), (r * .93, h), (r * 1.02, h * 1.04), (r * .88, h * 1.02), (r * .8, h * .55), (0, h * .5)], 'osier', 22, .01)
def hanging(wx, sg, z, y, w, h, mat='tapis'):
    """Tapisserie sur un mur lateral."""
    k = 10; V = []; F = []
    for j in range(k + 1):
        for i in range(k + 1): V.append((wx + sg * (.03 + .012 * math.sin(i * 1.7) * j / k), y - h * j / k, z - w / 2 + w * i / k))
    for j in range(k):
        for i in range(k): a = j * (k + 1) + i; F.append((a, a + 1, a + k + 2, a + k + 1))
    o = mesh(V, F, mat, 'hang'); o['half'] = (w / 2, h / 2); o['mid'] = (z, y - h / 2); rod((wx + sg * .03, y + .01, z - w / 2 - .07), (wx + sg * .03, y + .01, z + w / 2 + .07), .013, 'bois')
def sill_plant(x, w=.0): jar((x, SILL + .05, .02), .17, .085, 'terre cuite', 1); leaves((x, SILL + .20, .02), 11, .30)
def chest(x, z, rot=0.):
    box((x, .22, z), (.86, .40, .46), 'bois', .02, (0, rot, 0)); box((x, .455, z), (.90, .07, .50), 'bois clair', .025, (0, rot, 0))
    for dx in (-.28, .28): box((x + dx * math.cos(rot), .24, z + dx * -math.sin(rot)), (.05, .46, .505), 'cuivre', .006, (0, rot, 0))
def stool(x, z, h=.44):
    lathe((x, h - .04, z), [(.01, 0), (.16, 0), (.175, .02), (.165, .04), (.01, .045)], 'bois clair', 18)
    for i in range(3): a = i * math.tau / 3; rod((x + math.cos(a) * .17, 0, z + math.sin(a) * .17), (x + math.cos(a) * .10, h - .03, z + math.sin(a) * .10), .018, 'bois')


# ---- scenes : (acteur, x, y, z, orientation) en metres humains ; lampe idem ----
def salon(r, sg):
    """Banquette laterale pres de la fenetre, the servi ; sg : cote de la banquette (-1 gauche)."""
    wx = r.l if sg < 0 else r.r; divan(wx, -.42, -min(r.d - .25, 2.45), -sg); cx = wx - sg * 1.32
    tray_table(cx, -1.25); rug(cx + sg * .1, -1.45, 1.35, 2.0, .05); lantern(cx - sg * .05, 1.72, -1.75, r.c)
    hanging(wx, -sg, -1.35, 2.05, 1.25, .80); chest(-wx * .55 if abs(wx) > 1.2 else -sg * .9, -r.d + .30); jar((-wx * .55 + .15, .49, -r.d + .30), .26, .10); pillow((cx - sg * .62, .10, -1.7), (.52, .20, .52), 'toile ocre')
    return dict(lamp=(cx - sg * .05, 1.72, -1.75))
def cuisine(r, sg):
    """Plan de travail lateral avec foyer ; etageres ; herbes et oignons pendus."""
    wx = r.l if sg < 0 else r.r; x = wx - sg * .33; L = min(r.d - .1, 2.6)
    box((x, .41, -.35 - L / 2), (.66, .82, L - .3), 'enduit', .035, uv='planar'); box((x, .845, -.35 - L / 2), (.72, .055, L - .24), 'pierre', .012)
    hz = -1.18; lathe((x, .87, hz), [(.27, 0), (.28, .03), (.25, .16), (.27, .18), (.22, .18), (.20, .05), (.01, .04)], 'terre cuite', 24, .01); lathe((x, .905, hz), [(.01, .02), (.18, .02), (.18, .03), (.01, .035)], 'braise', 14)
    lathe((x, 1.09, hz), [(.01, 0), (.17, .01), (.225, .09), (.22, .19), (.20, .23), (.215, .25), (.20, .25), (.18, .19), (.01, .17)], 'cuivre', 28)
    for i, z in enumerate((-.62, -1.75, -2.02, -2.35)):
        if -z < L: jar((x - sg * .02, .872, z), rnd.uniform(.18, .34), rnd.uniform(.07, .11))
    bowl((x - sg * .15, .872, -.78), .13); shelf(wx - sg * .12, 1.52, -1.55, 1.7, 7, .22, 1); shelf(wx - sg * .12, 1.92, -1.55, 1.7, 6, .22, 1)
    for i in range(6):
        z = -.55 - i * .27; px = wx - sg * (.95 + .05 * (i % 2)); y = r.c - .16; rod((px, y, z), (px, y - .20, z), .003, 'osier', 4)
        if i % 3 == 2: [lathe((px + rnd.uniform(-.04, .04), y - .24 - .075 * k, z + rnd.uniform(-.04, .04)), [(.005, 0), (.04, .03), (.042, .05), (.01, .085)], 'terre claire', 8) for k in range(5)]
        else: leaves((px, y - .20, z), 12, .24, droop=.2, width=.022, up=-1.4)
    basket((-wx * .45, 0, -r.d + .35), .24, .34); jar((-wx * .45 - sg * .55, 0, -r.d + .32), .72, .25, 'terre cuite', 0); box((-wx * .40, .74, -1.85), (.95, .05, .62), 'bois clair', .012, jitter=.004)
    for dx in (-.4, .4):
        for dz in (-.24, .24): rod((-wx * .40 + dx, 0, -1.85 + dz), (-wx * .40 + dx * .96, .72, -1.85 + dz * .96), .022, 'bois')
    bowl((-wx * .40 + .15, .766, -1.8), .14); box((-wx * .40 - .22, .785, -1.9), (.30, .035, .20), 'bois', .006); [pillow((-wx * .40 - .22 + .09 * k, .835, -1.9), (.13, .075, .10), 'osier') for k in (-1, 1)]
    stool(-wx * .40, -1.30); lantern(-wx * .1, 1.80, -1.75, r.c); rug(sg * .1, -1.1, 1.0, 1.4)
    return dict(lamp=(-wx * .1, 1.80, -1.75), feu=(x, 1.0, hz))
def chambre(r, sg):
    """Lit-alcove macon ne contre le mur du fond, tentures nouees ; sg : cote du chevet."""
    x0, x1 = (r.l + .02, r.l + 2.15) if sg < 0 else (r.r - 2.15, r.r - .02); xc = (x0 + x1) / 2; zb = -r.d + .02; w = 1.12; H = .74
    box((xc, H / 2 - .06, zb + w / 2), (x1 - x0, H - .12, w), 'enduit', .04, uv='planar'); box((xc, H - .10, zb + w), (x1 - x0, .09, .06), 'bois', .012)
    pillow((xc, H - .01, zb + w / 2), (x1 - x0 - .04, .20, w - .04), 'lin', puff=8); hx = x0 + .30 if sg < 0 else x1 - .30
    pillow((hx, H + .13, zb + w / 2), (.40, .16, .74), 'toile ocre', puff=3.4); pillow((hx - sg * 1.30, H + .055, zb + w / 2), (1.10, .16, w + .02), 'toile bleue', puff=9); pillow((hx - sg * .85, H + .10, zb + w / 2), (.26, .11, w + .03), 'toile rouge', puff=6)
    rod((x0, 2.12, zb + w + .05), (x1, 2.12, zb + w + .05), .018, 'bois'); e = x1 if sg < 0 else x0
    curtain((e, zb + w + .05), (e + sg * .55, zb + w + .05), 2.13, .10, 'toile rouge', 6, .03, .45)
    chest(-sg * -.95 if False else sg * .55, -r.d + w + .40); lantern(hx, 1.62, zb + w + .16, r.c, .08); rug(-sg * .2, -.95, 1.7, 1.05); stool(-sg * (abs(r.r) - .45), -1.0); jar((-sg * (abs(r.r) - .45), .445, -1.0), .20, .075)
    wx = r.l if sg > 0 else r.r; hanging(wx, sg, -1.15, 1.95, .95, .95)
    return dict(lamp=(hx, 1.62, zb + w + .16), lit=(xc, H + .03, zb + w / 2))
def fenetre(r, sg):
    """Une personne accoudee : fond simple et vivant (metier, etageres, lampe basse)."""
    shelf(sg * .7, 1.35, -r.d + .13, 1.1, 5); shelf(sg * .7, 1.75, -r.d + .13, 1.1, 4); chest(sg * .7, -r.d + .32); lantern(-sg * .35, 1.75, -1.9, r.c)
    wx = r.l if sg > 0 else r.r; hanging(wx, 1 if wx < 0 else -1, -1.5, 2.0, 1.2, 1.1); rug(0, -1.6, 1.6, 1.3, .1); wx = -wx; divan(r.r if sg > 0 else r.l, -.6, -1.9, -sg); return dict(lamp=(-sg * .35, 1.75, -1.9))
def couple(r, sg):
    tray_table(-sg * .95, -1.7, .40); rug(0, -1.3, 1.9, 1.5, .04); lantern(-sg * .9, 1.75, -1.75, r.c); wx = r.r if sg > 0 else r.l
    if r.r < 1.9: shelf(wx - sg * .12, 1.25, -1.5, 1.2, 5, .22, 1); shelf(wx - sg * .12, 1.65, -1.5, 1.2, 5, .22, 1)
    else: shelf(1.25, 1.30, -r.d + .13, 1.1, 5); shelf(1.25, 1.70, -r.d + .13, 1.1, 5); chest(1.25, -r.d + .32)
    dx = r.l if wx > 0 or r.r > 1.9 else r.r; divan(dx, -.9, -min(r.d - .2, 2.5), 1 if dx < 0 else -1); jar((wx - sg * .35, 0, -.6), .62, .22, 'terre cuite', 0); return dict(lamp=(-sg * .9, 1.75, -1.75))
def atelier(r, sg):
    """Tisserande absente : metier, laines, tissus qui sechent."""
    x = sg * .75; z = -1.6
    for dx in (-.55, .55): box((x + dx, .95, z), (.09, 1.9, .09), 'bois', .012); box((x + dx, .05, z), (.10, .10, .7), 'bois')
    for y in (1.82, .42): rod((x - .6, y, z), (x + .6, y, z), .045, 'bois clair')
    for i in range(26): u = -.46 + .92 * i / 25; rod((x + u, 1.0, z), (x + u, 1.8, z), .0025, 'lin', 4)
    V = [(x - .47 + .94 * i / 8, .44 + .58 * j / 6, z + .01) for j in range(7) for i in range(9)]; mesh(V, [(j * 9 + i, j * 9 + i + 1, j * 9 + i + 10, j * 9 + i + 9) for j in range(6) for i in range(8)], 'toile rouge', 'cloth')
    for i in range(4): pillow((-sg * .9 + .2 * (i % 2), .12 + .13 * (i // 2), -r.d + .4), (.24, .22, .24), ('toile rouge', 'toile bleue', 'toile ocre', 'lin')[i])
    basket((-sg * .35, 0, -r.d + .42), .22, .32); shelf(-sg * .8, 1.4, -r.d + .13, 1.0, 5); stool(x, z + .75, .40); lantern(-sg * .3, 1.75, -1.6, r.c); rug(0, -1.0, 1.7, 1.0); return dict(lamp=(-sg * .3, 1.75, -1.6))


# ---- une piece par fenetre ----
SEAT = .64
def seated(who, r, sg, z=-.80): wx = r.l if sg < 0 else r.r; return (who, wx - sg * .46, None, z, -sg * 1.05)
ROOMS = {
  'wca-house1-west-room':   dict(size=(3.6, 3.0), walls=(2.7, 3.46), depth=5.0, right_open=True, scene=couple, sg=-1, door=-.75, niche=.55, joins=dict(left='ouvert', right='ouvert', outside=False, lattice=.36, mullion=False),
                                 who=[('conversing-male', -.30, 0, -1.10, 1.15), ('conversing-female', .62, 0, -1.28, -1.35)]),
  'wca-house-west-room':    dict(size=(3.2, 2.8), walls=(2.1, 3.2), depth=5.1, scene=salon, sg=-1, door=1.05, niche=-.35, joins=dict(), who=['sitting-female']),
  'wca-house-east-room':    dict(size=(3.2, 2.8), walls=(.28, 3.0), depth=5.1, scene=fenetre, sg=1, door=None, plein=True, niche=None, joins=dict(left='ferme', right='ouvert'), who=[('leaning-male', .44, 0, -.36, .10)]),
  'wca-house-low-room':     dict(size=(3.2, 2.8), walls=(3.1, 2.4), depth=5.1, scene=cuisine, sg=1, door=-1.05, niche=.1, joins=dict(), who=[('cooking-female', .47, 0, -1.18, 1.5708)]),
  'wca-house-north-room':   dict(size=(3.2, 2.8), walls=(3.0, 3.0), depth=5.1, scene=chambre, sg=1, door=-1.15, niche=None, joins=dict(), who=['sleeping-male']),
  'wca-house1-upper-room':  dict(size=(3.6, 3.7), walls=(3.0, 3.0), depth=4.9, scene=fenetre, sg=-1, door=1.0, niche=None, joins=dict(left='ouvert', right='entrouvert', outside=False, head=2.45), who=[('leaning-female', -.42, 0, -.36, -.12)]),
  'wca-house2-street-room': dict(size=(3.4, 3.0), walls=(3.0, 3.0), depth=4.9, scene=fenetre, sg=1, door=-.95, niche=None, joins=dict(outside=False), who=[('leaning-female', .46, 0, -.36, .12)]),
  'wca-house2-upper-room':  dict(size=(3.4, 3.8), walls=(3.0, 3.0), depth=4.9, scene=atelier, sg=1, door=-1.0, niche=None, joins=dict(left='entrouvert', right='ouvert', outside=False, head=2.45), who=[]),
  'wcb-market-northeast-room': dict(size=(3.2, 2.8), walls=(2.4, 3.1), depth=5.1, scene=cuisine, sg=-1, door=1.0, niche=-.1, joins=dict(), who=[('cooking-male', -.50, 0, -1.18, -1.5708)]),
  'wcb-market-southeast-room': dict(size=(3.2, 2.8), walls=(3.6, 1.78), depth=5.1, scene=couple, sg=1, door=-.95, niche=.45, joins=dict(mullion=False), who=[('conversing-male', -.48, 0, -.95, 1.2), ('conversing-female', .38, 0, -1.12, -1.3)]),
  'wcb-market-west-room':   dict(size=(3.2, 2.8), walls=(1.80, 2.15), depth=5.1, scene=salon, sg=1, door=-.45, niche=.55, joins=dict(right='ouvert', left='ouvert'), who=['sitting-male']),
}
SCALE = {'conversing-male': 1.2422, 'conversing-female': 1.3745, 'cooking-male': 1.2422, 'cooking-female': 1.3745, 'sleeping-male': 1.2422, 'sleeping-female': 1.3745,
         'sitting-male': 1.2962, 'sitting-female': 1.4343, 'leaning-male': 1.2422, 'leaning-female': 1.3745}      # taille native des passants
SEAT_FILE = {'sitting-male': .6624 * 1.15, 'sitting-female': .63 * 1.15}
unit = lambda p: [round(p[0] * S, 3), round(p[1] * S + FU, 3), round(p[2] * S, 3)]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n, (c, r, k) in M.items():
        m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r
        if n in EMISSIVE: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = 8


def bake_export(name, lamp, openings, meta):
    """Triangles + lumiere par sommet. openings : rectangles (centre, demi-u, demi-v, axe u, normale vers la piece)."""
    dep = bpy.context.evaluated_depsgraph_get(); tris = []; mats = []; P = []; N = []; UV = []; R = []; glow = []
    for o in sorted((o for o in bpy.context.scene.objects if o.type == 'MESH'), key=lambda o: o['mat']):
        e = o.evaluated_get(dep); m = e.to_mesh(); m.calc_loop_triangles(); mw = e.matrix_world; mr = mw.to_3x3().inverted().transposed(); rv = rnd.random(); mode = o['uvm']
        co = [mw @ v.co for v in m.vertices]; lo = [min(c[i] for c in co) for i in range(3)]; hi = [max(c[i] for c in co) for i in range(3)]; mid = [(a + b) / 2 for a, b in zip(lo, hi)]
        loc = [v.co for v in m.vertices]; ext = [max(c[i] for c in loc) - min(c[i] for c in loc) for i in range(3)]; ax = max(range(3), key=lambda i: ext[i]); others = [i for i in range(3) if i != ax]
        for t in m.loop_triangles:
            tn = t.normal; row = []
            for vi, li in zip(t.vertices, t.loops):
                c = co[vi]; l = loc[vi]; n = (mr @ m.corner_normals[li].vector).normalized(); q = (c.x, c.z, -c.y); nn = (n.x, n.z, -n.y)
                if mode == 'grain':
                    k = max(range(3), key=lambda i: abs(tn[i])); u = l[ax] if k != ax else l[others[0]]; v = l[others[1] if k == others[0] else others[0]] if k != ax else l[others[1]]
                    uv = (u + rv * 7, v + rv * 3 + k * .31)
                elif mode == 'lathe': uv = (math.atan2(q[2] + mid[1], q[0] - mid[0]), q[1] - lo[2])
                elif mode in ('center', 'hang'):
                    hw, hd = o['half']; uv = (l.x / hw, -l.y / hd) if mode == 'center' else ((q[2] - o['mid'][0]) / hw, (q[1] - o['mid'][1]) / hd)
                elif mode == 'cloth': uv = (q[0] + q[2], q[1])
                else: uv = (q[0], q[2]) if abs(nn[1]) > .7 else (q[2], q[1]) if abs(nn[0]) > abs(nn[2]) else (q[0], q[1])
                row.append(len(P)); P.append(q); N.append(nn); UV.append(uv); R.append(rv)
            tris.append(row); mats.append(o['mat'])
        e.to_mesh_clear()
    solid = [t for t, k in zip(tris, mats) if NAMES[k] not in EMISSIVE]
    bvh = BVHTree.FromPolygons([Vector(p) for p in P], solid, all_triangles=True); cache = {}
    g = (1 + 5 ** .5) / 2; dirs = [(math.sqrt((i + .5) / 28), i * math.tau / g) for i in range(28)]
    win = [(Vector(c) + Vector(u) * (a * (i + .5) / 4 * 2 - a) + Vector((0, 1, 0)) * (b * (j + .5) / 4 * 2 - b), Vector(n), 4 * a * b / 16) for c, a, b, u, n in openings for i in range(4) for j in range(4)]
    Lp = [Vector(lamp) + Vector((math.cos(i * 2.1) * .06, .05 * (i - 1), math.sin(i * 2.1) * .06)) for i in range(4)]
    def light(p, n):
        key = (round(p[0], 3), round(p[1], 3), round(p[2], 3), round(n[0], 1), round(n[1], 1), round(n[2], 1))
        if key in cache: return cache[key]
        n = Vector(n); q = Vector(p) + n * .012; t = n.orthogonal().normalized(); b = n.cross(t); ao = 0
        for r, a in dirs:
            d = t * (r * math.cos(a)) + b * (r * math.sin(a)) + n * math.sqrt(max(0, 1 - r * r)); h = bvh.ray_cast(q, d, .9); ao += 1 if h[0] is None else (h[3] / .9) ** .8 * .8
        day = 0
        if p[2] > -.02: day = .36 + .30 * max(n.z, 0) + .12 * max(n.y, 0) if n.z > -.3 else .10      # menuiserie : elle recoit le ciel de la rue
        else:
            for w, wn, area in win:
                d = w - q; l2 = d.length_squared; d.normalize(); c = n.dot(d); e = -wn.dot(d)
                if c > 0 and e > 0 and bvh.ray_cast(q, d, max(0, math.sqrt(l2) - .30))[0] is None: day += c * e * area / (math.pi * max(l2, .05))
        lit = 0
        for w in Lp:
            d = w - q; l = d.length; d.normalize(); c = (n.dot(d) + .12) / 1.12
            if c > 0 and (l < .22 or bvh.ray_cast(q, d, l - .20)[0] is None): lit += c / (.10 + l * l) / len(Lp)
        cache[key] = r = (ao / len(dirs), min(day, 1.), min(lit / 6, 1.)); return r
    order = sorted(range(len(tris)), key=lambda i: mats[i]); out = np.zeros((len(tris) * 3, 12), 'f4'); draws = []; k = 0
    for i in order:
        for v in tris[i]:
            p = P[v]; a, d, l = light(p, N[v]); out[k] = (*unit_f(p), *N[v], *UV[v], a, d, l, R[v]); k += 1
        if draws and draws[-1]['material'] == mats[i]: draws[-1]['count'] += 3
        else: draws.append({'first': k - 3, 'count': 3, 'material': mats[i]})
    raw = out.tobytes(); (HERE / f'{name}.bin').write_bytes(raw)
    j = {'schema': 'city-room-mesh-v3', 'units': 'metres du jeu', 'binary': f'{name}.bin', 'stride_floats': 12, 'vertex_count': k, 'draws': draws,
         'materials': [{'name': n, 'color': list(c), 'roughness': r, 'texture_kind': 0, 'kind': q, 'emissive': n in EMISSIVE} for n, (c, r, q) in M.items()], 'sha256': hashlib.sha256(raw).hexdigest(), **meta}
    (HERE / f'{name}.json').write_text(json.dumps(j) + '\n'); return k
unit_f = lambda p: (p[0] * S, p[1] * S + FU, p[2] * S)


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; flt = [x for x in a if not x.startswith('--')]; index = {}
    for wid, c in ROOMS.items():
        if flt and not any(f in wid for f in flt): continue
        rnd.seed(wid); reset(); w, h = c['size'][0] / S, c['size'][1] / S; ro = (-4.44 / S, -.84 / S) if c.get('right_open') else None
        r = Room(w, h, c['walls'][0] / S, c['walls'][1] / S, c['depth'] / S, c['door'], c['niche'], right_open=ro); info = c['scene'](r, c['sg'])
        if c['niche'] is not None: r.jars_in_niche(c['niche'])
        joinery(w, h, **c['joins'])
        if c.get('plein'): box((-w / 4 - .02, SILL + h / 2, .03), (w / 2 + .02, h, .02), 'nuit', 0)      # volet clos : le mur mitoyen passe juste derriere
        if c['door'] is not None and not c.get('right_open'): curtain((c['door'] - .44, -r.d - .10), (c['door'] - .02, -r.d - .10), 2.0, .04, 'toile ocre', 5, .025, .25)
        zc = -.17; W2 = w / 2 - .06
        if wid not in ('wca-house-east-room',): curtain((-c['sg'] * W2, zc), (-c['sg'] * (W2 - .34), zc), SILL + h - .05, .25, 'lin' if c['sg'] > 0 else 'toile ocre', 5, .028, .35)
        rod((-w / 2 - .08, SILL + min(h, 1.85) - .03, zc), (w / 2 + .08, SILL + min(h, 1.85) - .03, zc), .012, 'bois')
        if c['scene'] in (salon, cuisine, chambre): sill_plant(-c['sg'] * (w / 2 - .26))
        elif c['scene'] is atelier:
            V = [(-.15 - .62 * i / 10, SILL + .058 + .02 * (j < 3) if j < 5 else SILL + .058 - .12 * (j - 4), .02 + .065 * j if j < 5 else .30 + .01 * math.sin(i * 1.4 + j)) for j in range(10) for i in range(11)]
            mesh(V, [(j * 11 + i, j * 11 + i + 1, j * 11 + i + 12, j * 11 + i + 11) for j in range(9) for i in range(10)], 'toile rouge', 'cloth')
        who = []
        for s in c['who']:
            if s in ('sitting-female', 'sitting-male'): s = seated(s, r, c['sg'])
            if s in ('sleeping-male', 'sleeping-female'): x, y, z = info['lit']; s = (s, x, y, z, -c['sg'] * 1.5708)      # tete du cote du chevet
            n, x, y, z, yaw = s; p = unit((x, y or 0, z))
            if n.startswith('sitting'): p[1] = round(SEAT * S + FU - SEAT_FILE[n] * SCALE[n], 3)
            if n.startswith('leaning'): p[1] = round(p[1] - json.loads((HERE.parents[1] / 'inhabitants' / f'{n}.json').read_text())['lower_metres'], 3)
            if n.startswith('sleeping'):    # corps centre sur le lit : le fichier s'etend des pieds (+z) a la tete (-z)
                b = json.loads((HERE.parents[1] / 'inhabitants' / f'{n}.json').read_text())['bounds_by_frame'][0]; k = -(b[0][2] + b[1][2]) / 2 * SCALE[n]; p[0] = round(p[0] + math.sin(yaw) * k, 3); p[2] = round(p[2] + math.cos(yaw) * k, 3)
            who.append({'mesh': n, 'position': p, 'yaw': round(yaw, 4), 'phase': round(rnd.random() * 7, 2), 'scale': SCALE[n]})
        op = [((0, SILL + h / 2, 0), w / 2, h / 2, (1, 0, 0), (0, 0, -1))]
        if ro: op.append(((r.r, SILL + h / 2, sum(ro) / 2), (ro[1] - ro[0]) / 2, h / 2, (0, 0, 1), (-1, 0, 0)))
        name = 'v3-' + wid.replace('-room', ''); n = bake_export(name, info['lamp'], op, {}); index[wid] = {'mesh': name, 'lamp': unit(info['lamp']), 'actors': who, 'window': [c['size'][0] / 2, .1, c['size'][1] + .1], 'box': [round(r.l * S, 2), round(r.r * S, 2), c['depth'] + .3, round(FU + .02, 2), round(r.c * S + FU, 2)]}
        if '--apercu' in a or '--blend' in a: bpy.ops.wm.save_as_mainfile(filepath=str(HERE / f'{name}.blend'))
        print(name, n // 3, 'triangles', flush=True)
    # seconde fenetre de l'appartement d'angle : menuiserie seule
    if not flt or any(f in 'wca-house1-east-room' for f in flt):
        reset(); rnd.seed('angle'); joinery(3.6 / S, 3.0 / S, outside=False, lattice=.36, mullion=False); bake_export('v3-wca-house1-east', (0, 1.6, -1.5), [], {}); index['wca-house1-east-room'] = {'mesh': 'v3-wca-house1-east', 'joinery': True}
    f = HERE / 'rooms.json'; old = json.loads(f.read_text()) if f.exists() else {}; old.update(index); f.write_text(json.dumps(old, indent=1) + '\n')
main()
