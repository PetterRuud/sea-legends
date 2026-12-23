# blender -b -P fire.py -- name=.. kind=fire|boom ...: a fire on a deck (6 m long) or an explosion, as gun.py.
import bpy,sys,os,time,math,random
o=dict(name='f',kind='fire',res=96,frames=60,fuel=1.0,burn=.75,smoke=1.0,noise=2,wild=8,grain=1.2,vort=.3,fade=70,seed=1,heat=2.0,lx=14,ly=9,lz=20,wind=1.2,speed=1.5,shift=0)
for a in sys.argv[sys.argv.index('--')+1:]: k,v=a.split('='); o[k]=v if k in('name','kind') else float(v)
class O: pass
p=O(); p.__dict__.update(o); frames=int(p.frames); random.seed(p.seed); boom=p.kind=='boom'
here=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../work/smoke'); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=frames; sc.render.fps=24
bpy.ops.mesh.primitive_cube_add(size=1,location=(p.shift,0,p.lz/2-(p.lz*.35 if boom else .5))); dom=bpy.context.object; dom.scale=(p.lx,p.ly,p.lz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
t=bpy.data.textures.new('n','CLOUDS'); t.noise_scale=.5
def src(at,scale,vel,out,first,last,fuel):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1,location=at); s=bpy.context.object; s.scale=scale; q=s.modifiers.new('d','DISPLACE'); q.texture=t; q.strength=.5; q.texture_coords='GLOBAL'
    m=s.modifiers.new('f','FLUID'); m.fluid_type='FLOW'; f=m.flow_settings; f.flow_type='BOTH' if fuel else 'SMOKE'; f.flow_behavior='INFLOW'; f.fuel_amount=fuel; f.density=p.smoke; f.temperature=2; f.use_initial_velocity=True; f.velocity_coord=vel; f.velocity_normal=out; f.volume_density=1; f.surface_distance=.2; f.subframes=2; f.smoke_color=(.1,.1,.1)
    if last:
        f.use_inflow=False; f.keyframe_insert('use_inflow',frame=0); f.use_inflow=True; f.keyframe_insert('use_inflow',frame=first); f.use_inflow=False; f.keyframe_insert('use_inflow',frame=last)
if boom:
    for i in range(7): d=[random.gauss(0,1) for _ in range(3)]; r=random.uniform(.5,1.6); src([x*r*.6 for x in d],[random.uniform(.6,1.3)]*3,[x*7 for x in d[:2]]+[abs(d[2])*8+4],p.speed*4,1+i//3,5+i//2,p.fuel*random.uniform(.7,1.3))
else:
    for i in range(6): src((-2.6+i*1.05,random.uniform(-.5,.5),0),(random.uniform(.35,.7),random.uniform(.3,.6),.22),(random.uniform(-.4,.4),0,p.speed*random.uniform(.6,1.6)),.3,1,0,p.fuel*random.uniform(.5,1.3))
bpy.ops.object.effector_add(type='TURBULENCE',location=(0,0,0)); e=bpy.context.object.field; e.size=p.grain; e.noise=1; e.seed=int(p.seed); e.flow=0; e.strength=p.wild
if p.wind: bpy.ops.object.effector_add(type='WIND',location=(-10,0,0),rotation=(0,math.pi/2,0)); bpy.context.object.field.strength=p.wind; bpy.context.object.field.flow=0
m=dom.modifiers.new('f','FLUID'); m.fluid_type='DOMAIN'; d=m.domain_settings; d.domain_type='GAS'; d.resolution_max=int(p.res); d.cache_directory=f'{here}/cache_{p.name}'; d.cache_frame_start=1; d.cache_frame_end=frames; d.cache_data_format='OPENVDB'
d.cache_type='ALL'; d.vorticity=p.vort; d.alpha=0; d.beta=p.heat; d.use_dissolve_smoke=True; d.dissolve_speed=int(p.fade); d.use_dissolve_smoke_log=True; d.use_adaptive_timesteps=True; d.timesteps_max=5; d.timesteps_min=1; d.cfl_condition=4
d.burning_rate=p.burn; d.flame_smoke=p.smoke; d.flame_vorticity=.6; d.flame_max_temp=3; d.flame_ignition=1.4
if p.noise: d.use_noise=True; d.noise_scale=int(p.noise); d.noise_strength=1.2; d.noise_pos_scale=2
for k in ('front','back','right','left','top','bottom'): setattr(d,'use_collision_border_'+k,False)
t0=time.time()
with bpy.context.temp_override(object=dom,active_object=dom,selected_objects=[dom]): print(bpy.ops.fluid.bake_all())
print('baked in',time.time()-t0)
