# blender -b -P glow.py -- <cache> <out> <angle> <frames> <px> <samples> <density> <cx cz width> <strength> : the light of the flames alone (_c.exr)
import bpy,sys,os,math,glob
a=sys.argv[sys.argv.index('--')+1:]; here=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../work/smoke'); cache,out=a[0],a[1]; angles=[float(x) for x in a[2].split(',')]; frames=[int(x) for x in a[3].split(',')]; px,samples,dens=int(a[4]),int(a[5]),float(a[6]); cx,cz,width,strong=(float(x) for x in a[7:11])
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; c=sc.cycles
p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
for d in p.devices: d.use=d.type=='METAL'
c.device='GPU'; c.samples=samples; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.volume_bounces=2; c.max_bounces=4; c.use_adaptive_sampling=False; c.volume_biased=True
sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=px; sc.view_settings.view_transform='Raw'; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='16'
w=bpy.data.worlds.new('w'); sc.world=w; w.color=(0,0,0); K=glob.glob(f'{here}/cache_{cache}/noise/*.vdb'); s='_noise' if K else ''
m=bpy.data.materials.new('s'); m.use_nodes=True; T=m.node_tree; n=T.nodes; n.clear(); o=n.new('ShaderNodeOutputMaterial'); v=n.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value=(.5,.5,.5,1); v.inputs['Density'].default_value=dens; v.inputs['Density Attribute'].default_value='density'+s; T.links.new(v.outputs[0],o.inputs['Volume'])
f=n.new('ShaderNodeAttribute'); f.attribute_name='flame'+s; r=n.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.02; e[0].color=(0,0,0,1); e[1].position=1; e[1].color=(1,.80,.42,1)
for q,k in ((.18,(.35,.035,.002,1)),(.45,(1,.22,.02,1)),(.75,(1,.52,.12,1))): x=e.new(q); x.color=k
T.links.new(f.outputs['Fac'],r.inputs['Fac']); T.links.new(r.outputs['Color'],v.inputs['Emission Color']); mu=n.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=strong; T.links.new(f.outputs['Fac'],mu.inputs[0]); T.links.new(mu.outputs[0],v.inputs['Emission Strength'])
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=width; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; co.location=(cx,-60,cz); co.rotation_euler=(math.pi/2,0,0); cam.clip_end=200
from mathutils import Matrix
OFF=[float(x) for x in os.environ.get('OFF','0 0 0').split()]
obj=None; kind='noise' if K else 'data'
for f in frames:
    if obj: bpy.data.objects.remove(obj)
    vol=bpy.data.volumes.new('v'); vol.filepath=f'{here}/cache_{cache}/{kind}/fluid_{kind}_{f:04d}.vdb'; obj=bpy.data.objects.new('v',vol); sc.collection.objects.link(obj); vol.materials.append(m)
    for g in angles: obj.matrix_world=Matrix.Rotation(-math.radians(g),4,'Z')@Matrix.Translation(OFF); sc.render.filepath=f'{here}/{out}_{int(g)}_{f:03d}_c.exr'; bpy.ops.render.render(write_still=True)
