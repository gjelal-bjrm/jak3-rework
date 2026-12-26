"""Vraie simulation de combustion (Mantaflow, dans Blender) -> grilles flamme/chaleur/fumee projetees face camera.
blender --background --python feu/simuler.py -- <graine> <images> <resolution> <dossier>"""
import bpy, sys, numpy as np, os, math, time
A=sys.argv[sys.argv.index('--')+1:]; seed, frames, res, out = A[:4]; P=dict(beta=3.2,vort=.12,fv=.3,burn=.85,turb=1.0,vz=1.3); P.update({k:float(v) for k,v in (x.split('=') for x in A[4:])}); seed=int(seed); frames=int(frames); res=int(res)
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.fps=30; sc.frame_start=1; sc.frame_end=frames
# domaine 2 x 2 x 3 (le foyer : disque de rayon ~0,55)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,1.5)); dom=bpy.context.object; dom.scale=(2,2,3)
m=dom.modifiers.new('f','FLUID'); m.fluid_type='DOMAIN'; d=m.domain_settings
d.domain_type='GAS'; d.resolution_max=res; d.use_adaptive_domain=False
d.alpha=.25; d.beta=P['beta']; d.vorticity=P['vort']; d.use_dissolve_smoke=True; d.dissolve_speed=18
d.burning_rate=P['burn']; d.flame_smoke=.35; d.flame_vorticity=P['fv']; d.flame_ignition=1.4; d.flame_max_temp=2.6
d.time_scale=.85; d.cfl_condition=3; d.timesteps_max=5; d.timesteps_min=2
d.use_noise=False
d.cache_type='ALL'; d.cache_directory=os.path.join(out,'cache'); d.cache_frame_start=1; d.cache_frame_end=frames
for a in ('use_collision_border_front','use_collision_border_back','use_collision_border_left','use_collision_border_right','use_collision_border_top'): setattr(d,a,False)
# plusieurs foyers irreguliers : langues separees qui se rejoignent
rng=np.random.default_rng(seed)
spots=[(0,0,.24)]+[(math.cos(a)*r,math.sin(a)*r,s) for a,r,s in zip(np.arange(6)*math.tau/6+rng.uniform(-.3,.3,6),rng.uniform(.3,.46,6),rng.uniform(.1,.16,6))]
for i,(x,y,r) in enumerate(spots):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x,y,.08), segments=20, ring_count=10); o=bpy.context.object; o.scale=(1,1,.35)
    f=o.modifiers.new('f','FLUID'); f.fluid_type='FLOW'; s=f.flow_settings
    s.flow_type='FIRE'; s.flow_behavior='INFLOW'; s.flow_source='MESH'; s.surface_distance=.6; s.volume_density=0
    # combustible qui varie : le feu respire
    for k in range(1,frames+1,4):
        s.fuel_amount=float(np.clip((1.15 if i==0 else .9)+.55*math.sin(k*.21*(1+.17*i)+i*2.1+seed)*rng.uniform(.4,1.2),.15,1.9)); s.keyframe_insert('fuel_amount',frame=k)
    s.use_initial_velocity=True; s.velocity_coord=(float(rng.uniform(-.12,.12)),float(rng.uniform(-.12,.12)),P['vz'])
    s.texture_map_type='AUTO'
bpy.ops.object.effector_add(type='TURBULENCE', location=(0,0,1)); w=bpy.context.object.field; w.strength=P['turb']; w.size=.55; w.flow=0; w.seed=seed
w.noise=1.; bpy.context.object.keyframe_insert('location',frame=1); bpy.context.object.location=(1.3,.9,1+frames*.05); bpy.context.object.keyframe_insert('location',frame=frames)
t=time.time()
bpy.context.view_layer.objects.active=dom; dom.select_set(True)
with bpy.context.temp_override(object=dom, active_object=dom, selected_objects=[dom]): bpy.ops.fluid.bake_all()
print('BAKE',time.time()-t,flush=True)
F=[]; T=[]; S=[]; Z=[]; H=[]
for f in range(1,frames+1):
    sc.frame_set(f); e=dom.evaluated_get(bpy.context.evaluated_depsgraph_get()); g=e.modifiers['f'].domain_settings
    nx,ny,nz=g.domain_resolution; n=nx*ny*nz
    a=[]
    for name in ('flame_grid','temperature_grid','density_grid'):
        c=getattr(g,name); b=np.zeros(n,np.float32)
        if len(c)==n: c.foreach_get(b)
        a.append(b.reshape(nz,ny,nx))
    fl,te,de=a
    if f%40==0: print(f,(nx,ny,nz),fl.max(),te.max(),de.max(),flush=True)
    sh=np.clip(fl*4,0,1)*np.clip((1.02-fl)*1.8,0,1); H.append(sh.sum(1)/ny); w=fl.sum(1); y=np.arange(ny)[None,:,None]/ny
    F.append(w/ny); T.append((fl*te).sum(1)/np.maximum(w,1e-6)); S.append(de.sum(1)/ny); Z.append((fl*y).sum(1)/np.maximum(w,1e-6))
np.savez_compressed(os.path.join(out,'proj.npz'),F=np.array(F,np.float16),T=np.array(T,np.float16),S=np.array(S,np.float16),Z=np.array(Z,np.float16),H=np.array(H,np.float16))
print('FIN',time.time()-t,flush=True)
