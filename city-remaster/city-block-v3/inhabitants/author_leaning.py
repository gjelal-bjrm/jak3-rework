"""Pose « accoude a la fenetre » (modeles et textures natifs intacts). blender --background --python author_leaning.py
Les avant-bras reposent sur l'appui (hauteur APPUI en metres du jeu au-dessus du sol) ; le regard parcourt la rue lentement."""
from pathlib import Path
import importlib.util, bpy, math, json, struct
from mathutils import Vector
HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('more', HERE / 'author_more.py'); more = importlib.util.module_from_spec(sp); sp.loader.exec_module(more); v1 = more.v1
aim, turn, update = v1.aim, v1.turn, v1.update
APPUI = .86 * 1.7                # dessus de l'appui, metres du jeu
FRAMES = 12


def pose(arm, sex, phase, lean, drop):
    arm.animation_data_clear()
    for b in arm.pose.bones: b.matrix_basis.identity()
    update(); w, c = math.sin(phase), math.cos(phase)
    turn(arm, 'chest', 'X', math.radians(lean + .7 * c))
    for side, s in (('L', 1), ('R', -1)):
        aim(arm, side + 'shoulder', (s * .42, -.12, -1.0)); aim(arm, side + 'elbow', (-s * (.30 if side == 'L' else .12), -.42, -1.)); turn(arm, side + 'hand', 'X', math.radians(-74))
    turn(arm, 'neck', 'X', math.radians(-lean * .85 + 3 + 2.5 * c)); turn(arm, 'neck', 'Z', math.radians(17 * w + 6 * math.sin(2 * phase)))
    aim(arm, 'Lthigh', (.10, .10, -1)); aim(arm, 'Lknee', (0, .10, -1)); aim(arm, 'Rthigh', (-.12, -.10, -1)); aim(arm, 'Rknee', (0, .30, -1)); update()


res = []
for sex in ('male', 'female'):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(HERE / (sex + '-selected.glb')))
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obj = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('wlander-'))
    for o in list(bpy.data.objects):
        if o not in (arm, obj): bpy.data.objects.remove(o, do_unlink=True)
    arm.animation_data_clear()
    for b in arm.pose.bones: b.matrix_basis.identity()
    update(); ev, m = v1.evaluated(obj); height = max(v.co.z for v in m.vertices) - min(v.co.z for v in m.vertices); ev.to_mesh_clear()
    scale = (2.0 if sex == 'male' else 1.9) / height * 1.2; grow = 1 / scale          # le moteur rend la taille native : 1 unite source = 1 m
    for p in obj.data.polygons: p.use_smooth = True
    mats = v1.textures(obj); best = None
    for lean in ((20,) if sex == 'male' else (24,)):          # inclinaison du buste : le coude se pose juste sur l'appui
        pose(arm, sex, 0, lean, -.03); off = -more.world_min_z(obj); z = (arm.pose.bones['Lhand'].head.z + arm.pose.bones['Rhand'].head.z) / 2 + off
        if best is None or abs(z - APPUI - .10) < best[0]: best = (abs(z - APPUI - .10), lean, z)
    lean = best[1]; frames = []; draws = None; pose(arm, sex, 0, lean, -.03); off = -more.world_min_z(obj)
    for i in range(FRAMES):
        pose(arm, sex, i * math.tau / FRAMES, lean, -.03); rec, rg = more.frame_vertices(obj, scale, off); draws = draws or rg; frames.append(rec)
    pose(arm, sex, 0, lean, -.03); H = lambda n: arm.pose.bones[n].head; J = {n: [round(H(n).x, 2), round(H(n).z + off, 2), round(-H(n).y, 2)] for n in ('hips', 'neck', 'Lelbow', 'Relbow', 'Lhand', 'Rhand', 'Lankle')}
    name = 'leaning-' + sex; data = b''.join(struct.pack('<12f', *r) for f in frames for r in f); (HERE / (name + '.bin')).write_bytes(data)
    for d in draws: d.update(mats[d.pop('material_index')])
    (HERE / (name + '.json')).write_text(json.dumps({'name': name, 'binary': name + '.bin', 'binary_sha256': v1.digest(data), 'stride_bytes': 48, 'vertex_count': len(frames[0]), 'frame_count': FRAMES, 'duration_seconds': 14.0, 'loop': True, 'draws': draws,
        'joints_game_metres': J, 'lower_metres': round(max(0, best[2] - APPUI - .10), 3), 'bounds_by_frame': [[[min(v[a] for v in f) for a in range(3)], [max(v[a] for v in f) for a in range(3)]] for f in frames]}, indent=1) + '\n')
    print(name, 'buste', lean, 'mains', round(best[2], 2), 'appui', round(APPUI, 2), 'echelle moteur', round(grow, 4), J, flush=True)
    sc = v1.scene_setup(); sc.camera.data.ortho_scale = 4.6; sc.camera.location = (5, -6, 2.6); sc.camera.rotation_euler = (Vector((0, -.2, 1.5)) - Vector((5, -6, 2.6))).to_track_quat('-Z', 'Y').to_euler(); sc.cycles.samples = 16; sc.render.resolution_x = 600; sc.render.resolution_y = 700
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.95, APPUI - .05)); bpy.context.object.scale = (2.4, .55, .1); sc.render.filepath = str(HERE / (name + '-preview.png')); bpy.ops.render.render(write_still=True)
