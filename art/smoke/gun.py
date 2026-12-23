# blender -b -P gun.py -- name=.. res=.. ...: the smoke of one gun, shot along +x from the origin, as a simulation in work/smoke/cache_<name>. Metres; 24 pictures a second. See make.sh.
import bpy,sys,os,time,math,random
o=dict(name='g',res=96,frames=48,speed=22,out=7,burn=4,amount=1.5,noise=0,length=4.5,big=1.5,wild=30,grain=.9,vort=.25,fade=90,seed=1,heat=.4,lx=16,ly=11,lz=10,nstr=1.5,sides=3,apart=1.4)
for a in sys.argv[sys.argv.index('--')+1:]: k,v=a.split('='); o[k]=v if k=='name' else float(v)
class O: pass
p=O(); p.__dict__.update(o); frames=int(p.frames); random.seed(p.seed)
here=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../work/smoke'); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=frames; sc.render.fps=24
bpy.ops.mesh.primitive_cube_add(size=1,location=(p.lx/2-4,0,p.lz/2-5)); dom=bpy.context.object; dom.scale=(p.lx,p.ly,p.lz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
t=bpy.data.textures.new('n','CLOUDS'); t.noise_scale=.35
def jet(r0,r1,x0,x1,speed,out,amount,side,first,last):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1,location=(0,0,0)); s=bpy.context.object
    q=s.modifiers.new('d','DISPLACE'); q.texture=t; q.strength=.55; q.texture_coords='GLOBAL'
    for f,k in ((first,0),(last,1)): s.location=(x0+(x1-x0)*k,side[0]*k,side[1]*k); s.scale=[r0+(r1-r0)*k]*3; s.keyframe_insert('location',frame=f); s.keyframe_insert('scale',frame=f)
    m=s.modifiers.new('f','FLUID'); m.fluid_type='FLOW'; f=m.flow_settings; f.flow_type='SMOKE'; f.flow_behavior='INFLOW'; f.density=amount; f.temperature=1.5; f.use_initial_velocity=True; f.velocity_coord=(speed,side[0]*3,side[1]*3); f.velocity_normal=out; f.volume_density=1; f.surface_distance=.3; f.subframes=4
    f.use_inflow=False; f.keyframe_insert('use_inflow',frame=0); f.use_inflow=True; f.keyframe_insert('use_inflow',frame=first); f.use_inflow=False; f.keyframe_insert('use_inflow',frame=last+1)
B=int(p.burn)
jet(.3,p.big,0,p.length,p.speed,p.out,p.amount,(0,0),1,1+B)
jet(.25,p.big*.6,.2,p.length*.45,p.speed*.35,p.out*.6,p.amount*.8,(random.uniform(-.5,.5),random.uniform(-.2,.5)),2,3+B)
for i in range(int(p.sides)): r=random.uniform(.5,1); jet(.2,p.big*.5*r,.5,p.length*random.uniform(.6,1.15),p.speed*random.uniform(.5,1.1),p.out*.7,p.amount,(random.uniform(-p.apart,p.apart),random.uniform(-.57*p.apart,.86*p.apart)),2,2+B)
bpy.ops.object.effector_add(type='TURBULENCE',location=(3,0,0)); e=bpy.context.object.field; e.size=p.grain; e.noise=1; e.seed=int(p.seed); e.flow=0
for f,k in ((1,1),(6,1),(16,.18),(30,.06),(frames,.03)): e.strength=p.wild*k; e.keyframe_insert('strength',frame=f)
m=dom.modifiers.new('f','FLUID'); m.fluid_type='DOMAIN'; d=m.domain_settings; d.domain_type='GAS'; d.resolution_max=int(p.res); d.cache_directory=f'{here}/cache_{p.name}'; d.cache_frame_start=1; d.cache_frame_end=frames; d.cache_data_format='OPENVDB'
d.cache_type='ALL'; d.vorticity=p.vort; d.alpha=.1; d.beta=p.heat; d.use_dissolve_smoke=True; d.dissolve_speed=int(p.fade); d.use_dissolve_smoke_log=True; d.use_adaptive_timesteps=True; d.timesteps_max=5; d.timesteps_min=2; d.cfl_condition=4
if p.noise: d.use_noise=True; d.noise_scale=int(p.noise); d.noise_strength=p.nstr; d.noise_pos_scale=1.8
for k in ('front','back','right','left','top','bottom'): setattr(d,'use_collision_border_'+k,False)
t0=time.time()
with bpy.context.temp_override(object=dom,active_object=dom,selected_objects=[dom]): print(bpy.ops.fluid.bake_all())
print('baked in',time.time()-t0)
