"""Planche d'apercu d'objets : blender -b --python palais/voir.py -- sortie.png fichier.pkl ; fichier : [(nom, P (n,3,3), couleurs (n,3))]"""
import bpy, sys, pickle, math, numpy as np
from mathutils import Vector
out, src = sys.argv[sys.argv.index('--') + 1:][:2]; L = pickle.load(open(src, 'rb'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'VERTEX'; sh.show_cavity = True; sh.show_shadows = False
n = len(L); W = min(4, n); H = (n + W - 1) // W; sc.render.resolution_x = 480 * W; sc.render.resolution_y = 480 * H; sc.view_settings.view_transform = 'Standard'
for i, (nom, P, C) in enumerate(L):
    P = np.asarray(P, float); q = P.reshape(-1, 3); c = (q.min(0) + q.max(0)) / 2; s = 1.7 / np.linalg.norm(np.ptp(q, 0)); q = (q - c) * s; q = np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)
    a = .7; e = .35; R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); X = np.array([[1, 0, 0], [0, math.cos(e), -math.sin(e)], [0, math.sin(e), math.cos(e)]]); q = q @ R.T @ X.T + [i % W * 2, 0, -(i // W) * 2]
    m = bpy.data.meshes.new(nom); m.from_pydata(q.tolist(), [], np.arange(len(q)).reshape(-1, 3).tolist()); v = m.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER'); v.data.foreach_set('color', np.concatenate([np.repeat(np.asarray(C, float), 3, 0), np.ones((len(q), 1))], 1).ravel().astype(np.float32)); m.color_attributes.active_color = v; o = bpy.data.objects.new(nom, m); sc.collection.objects.link(o)
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 2 * max(W, H); o = bpy.data.objects.new('c', cam); o.location = (W - 1, -20, -(H - 1)); o.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(o); sc.camera = o; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
