# blender -b -P light.py -- <cache> <out> <angle,angle> <frame,frame,..|a:b:c> <size px> <samples> <density> <cx> <cz> <width m>
# Pictures of a simulation with the light from six sides, work/smoke/<out>_<angle>_<frame>_a.exr: right, left, above; _b.exr: below, behind, before (each a
# channel of colour); alpha: how much it covers. The angle is where the gun points: 0 to the right, 90 at the viewer. OFF="x y z": where the grid begins.
import bpy,sys,os,math,glob
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; here=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../work/smoke'); cache,out=a[0],a[1]; angles=[float(x) for x in a[2].split(',')]
frames=list(range(*[int(x) for x in a[3].split(':')])) if ':' in a[3] else [int(x) for x in a[3].split(',')]; px,samples,dens=int(a[4]),int(a[5]),float(a[6]); cx,cz,width=(float(x) for x in a[7:10])
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; c=sc.cycles
p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
for d in p.devices: d.use=d.type=='METAL'
c.device='GPU'; c.samples=samples; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.volume_bounces=6; c.max_bounces=8; c.use_adaptive_sampling=False
try: c.volume_step_rate=1; c.volume_biased=True
except Exception as e: print(e)
sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=px; sc.render.resolution_percentage=100; sc.view_settings.view_transform='Raw'; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='16'; sc.render.use_persistent_data=True
w=bpy.data.worlds.new('w'); sc.world=w; w.color=(0,0,0)
m=bpy.data.materials.new('s'); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); o=n.new('ShaderNodeOutputMaterial'); v=n.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value=(.97,.97,.97,1); v.inputs['Anisotropy'].default_value=.15; v.inputs['Density'].default_value=dens; v.inputs['Density Attribute'].default_value='density_noise' if glob.glob(f'{here}/cache_{cache}/noise/*.vdb') else 'density'; m.node_tree.links.new(v.outputs[0],o.inputs['Volume'])
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=width; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; co.location=(cx,-60,cz); co.rotation_euler=(math.pi/2,0,0); cam.clip_end=200
def sun(d,col):
    l=bpy.data.lights.new('l','SUN'); l.energy=math.pi; l.angle=.6; l.color=col; o=bpy.data.objects.new('l',l); sc.collection.objects.link(o); o.rotation_euler=(-Vector(d)).to_track_quat('-Z','Y').to_euler(); return o
R,G,B=(1,0,0),(0,1,0),(0,0,1)
sets={'a':[sun((1,0,0),R),sun((-1,0,0),G),sun((0,0,1),B)],'b':[sun((0,0,-1),R),sun((0,1,0),G),sun((0,-1,0),B)]}
kind='noise' if glob.glob(f'{here}/cache_{cache}/noise/*.vdb') else 'data'
from mathutils import Matrix
OFF=[float(x) for x in os.environ.get('OFF','0 0 0').split()]
obj=None
for f in frames:
    path=f'{here}/cache_{cache}/{kind}/fluid_{kind}_{f:04d}.vdb'
    if obj: bpy.data.objects.remove(obj)
    vol=bpy.data.volumes.new('v'); vol.filepath=path; obj=bpy.data.objects.new('v',vol); sc.collection.objects.link(obj); vol.materials.append(m)
    if f==frames[0]: vol.grids.load(); print([g.name for g in vol.grids])
    for g in angles:
        obj.matrix_world=Matrix.Rotation(-math.radians(g),4,'Z')@Matrix.Translation(OFF)
        for k,s in sets.items():
            for q,l in sets.items():
                for x in l: x.hide_render=q!=k
            sc.render.filepath=f'{here}/{out}_{int(g)}_{f:03d}_{k}.exr'; bpy.ops.render.render(write_still=True)
print('done')
