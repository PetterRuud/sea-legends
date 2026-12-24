# Shared parts of the Blender scenes for the menus: menu_page.py, menu_pale.py, ship_pictures.py. All are run as
#   blender -b --factory-startup -P art/<script>.py -- <work folder> ...
# The work folder holds what menu_wood.py makes and what it is given: tex/ and models/ of polyhaven.com (CC0, see game/data/menu/license.txt); the renders go to render/ there.
import bpy,sys,math,os,re,numpy as np
from mathutils import Vector,Matrix,Euler
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',''); SH=ROOT+'game/data/ships/'
sc=bpy.context.scene; ARGS=sys.argv[sys.argv.index('--')+1:]; D=os.path.join(os.path.abspath(ARGS.pop(0)),''); os.makedirs(D+'render',exist_ok=True)
def start(w,h,samples,percent=100):
	for o in list(bpy.data.objects): bpy.data.objects.remove(o)
	sc.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
	for d in p.devices: d.use=True
	sc.cycles.device='GPU'; sc.cycles.samples=samples; sc.cycles.use_denoising=True; sc.cycles.denoiser='OPENIMAGEDENOISE'; sc.cycles.max_bounces=6
	sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=w,h,percent; sc.view_settings.view_transform='Standard'; sc.render.image_settings.file_format='PNG'
def out(name): sc.render.filepath=D+'render/'+name+'.png'; bpy.ops.render.render(write_still=True)
def mat(name,colour,rough=.6,metal=0,**k):
	m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*colour,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
	for a,q in k.items(): b.inputs[a.replace('_',' ')].default_value=q
	return m
def image(m,f,data=False,uv=None):
	n=m.node_tree.nodes; t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f,check_existing=True); t.image.alpha_mode='CHANNEL_PACKED'; t.image.colorspace_settings.name='Non-Color' if data else 'sRGB'
	if uv: m.node_tree.links.new(uv,t.inputs[0])
	return t
def look(loc,to,lens=50,ortho=None):
	c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); c.lens=lens
	if ortho: c.type='ORTHO'; c.ortho_scale=ortho
	c.clip_end=20000; sc.camera=o; return o
def area(loc,to,size,power,colour=(1,1,1)):
	l=bpy.data.lights.new('a','AREA'); l.shape='DISK'; l.size=size; l.energy=power; l.color=colour; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def sun(way,power,colour=(1,1,1),soft=.02): # way: towards the sun
	l=bpy.data.lights.new('s','SUN'); l.energy=power; l.color=colour; l.angle=soft; o=bpy.data.objects.new('s',l); sc.collection.objects.link(o); o.rotation_euler=Vector(way).to_track_quat('Z','Y').to_euler(); return o
def sky(strength=1,colour=(1,1,1),file=None):
	w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs['Strength'].default_value=strength; b.inputs['Color'].default_value=(*colour,1)
	if file: t=w.node_tree.nodes.new('ShaderNodeTexEnvironment'); t.image=bpy.data.images.load(file); w.node_tree.links.new(t.outputs[0],b.inputs['Color'])
	return w
def model(name): # a model of Poly Haven, as one group whose foot is at 0
	old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=D+f'models/{name}/{name}.gltf'); new=[o for o in bpy.data.objects if o not in old]; g=bpy.data.objects.new(name,None); sc.collection.objects.link(g)
	for o in new:
		if o.parent is None: o.parent=g
	return g,{o.name.split('.')[0]:o for o in new}
TINT={} # the colours of each class, read from the game's own list
def _tints():
	for k,b in re.findall(r"^\t(\w+) = \{(stain.*?)\},",open(ROOT+'game/src/new_ships.gd').read(),re.M):
		d=dict(stained=.6,strength=1.,upper=(.2,.3,.6),upper_at=(9.,9.),edge=(.7,.35,.1),edged=0.,pennant=(.8,.2,.15))
		for n,v in re.findall(r"(\w+) = (Color\([^)]*\)|Vector2\([^)]*\)|[\d.]+)",b): q=[float(x) for x in re.findall(r"[\d.]+",v[7:] if v.startswith('Vector2') else v)]; d[n]=tuple(q) if len(q)>1 else q[0]
		TINT[k]=d
_tints()
def linear(c): return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c)
def tint(m,kind,L): # as in game/shaders/ship_hull.gdshader
	q=TINT[kind]; n=m.node_tree.nodes; b=n['Principled BSDF']; own=b.inputs['Base Color'].links[0].from_socket
	def M_(op,a,c=None,e=None):
		x=n.new('ShaderNodeMath'); x.operation=op
		for i,v in enumerate((a,c,e)):
			if v is None: continue
			if isinstance(v,(int,float)): x.inputs[i].default_value=v
			else: L.new(v,x.inputs[i])
		return x.outputs[0]
	def grey_times(c,a,bb): # colour * (a + grey*bb)
		x=n.new('ShaderNodeVectorMath'); x.operation='SCALE'; x.inputs[0].default_value=linear(c); L.new(M_('MULTIPLY_ADD',grey,bb,a),x.inputs['Scale']); return x.outputs[0]
	def mixc(f,a,c):
		x=n.new('ShaderNodeMix'); x.data_type='RGBA'; 
		if isinstance(f,(int,float)): x.inputs[0].default_value=f
		else: L.new(f,x.inputs[0])
		L.new(a,x.inputs[6]); L.new(c,x.inputs[7]); return x.outputs[2]
	def step(a,c,v): x=n.new('ShaderNodeMapRange'); x.interpolation_type='SMOOTHSTEP'; L.new(v,x.inputs[0]); x.inputs[1].default_value=a; x.inputs[2].default_value=c; return x.outputs[0]
	dot=n.new('ShaderNodeVectorMath'); dot.operation='DOT_PRODUCT'; L.new(own,dot.inputs[0]); dot.inputs[1].default_value=(.3,.55,.15); grey=M_('MINIMUM',dot.outputs['Value'],.35)
	vc=n.new('ShaderNodeVertexColor'); vc.layer_name='Color'; se=n.new('ShaderNodeSeparateColor'); L.new(vc.outputs[0],se.inputs[0]); high=M_('MULTIPLY',se.outputs[1],2.)
	c=mixc(q['stained'],own,grey_times(q['stain'],0,4.5)); x=n.new('ShaderNodeVectorMath'); x.operation='SCALE'; L.new(c,x.inputs[0]); x.inputs['Scale'].default_value=q['strength']; c=x.outputs[0]
	u=q['upper_at']; paint=M_('MULTIPLY',M_('MULTIPLY',step(u[0]-.02,u[0]+.02,high),M_('SUBTRACT',1.,step(u[1]-.02,u[1]+.02,high))),.93); c=mixc(paint,c,grey_times(q['upper'],.25,3.))
	rail=M_('MULTIPLY',M_('MULTIPLY',step(.90,.93,high),M_('SUBTRACT',1.,step(1.,1.05,high))),q['edged']); c=mixc(rail,c,grey_times(q['edge'],.35,3.))
	x=n.new('ShaderNodeVectorMath'); x.operation='SCALE'; L.new(c,x.inputs[0]); L.new(M_('MULTIPLY_ADD',step(.02,.2,high),.55,.45),x.inputs['Scale']); L.new(x.outputs[0],b.inputs['Base Color'])
def ship(kind,cross=None,flag=None,wood=(.36,.23,.13)):
	# one of the ten ships of the game with its own textures: bow to +y, starboard +x
	old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=SH+kind+'.glb'); new=[o for o in bpy.data.objects if o not in old]; hull='pinnace' if kind in ('batship','frigate') else 'dutch'
	def lin(c): return tuple(((v+.055)/1.055)**2.4 for v in c)
	M={}
	m=mat('hull',(1,1,1),.55); L=m.node_tree.links; b=m.node_tree.nodes['Principled BSDF']; L.new(image(m,SH+hull+'_colour.webp').outputs[0],b.inputs['Base Color']); nm=m.node_tree.nodes.new('ShaderNodeNormalMap'); L.new(image(m,SH+hull+'_normal.webp',True).outputs[0],nm.inputs['Color']); L.new(nm.outputs[0],b.inputs['Normal']); tint(m,kind,L); M['hull']=m
	M['wood']=mat('wood',lin(wood),.6); M['rope']=mat('rope',(.05,.035,.02),.9); M['lamp']=mat('lamp',(.45,.30,.10),.4,.6)
	m=mat('sail',(1,1,1),.9); n=m.node_tree.nodes; L=m.node_tree.links; b=n['Principled BSDF']; t=image(m,SH+'canvas.webp'); mixr=n.new('ShaderNodeMixShader'); mixr.inputs[0].default_value=.38; tr=n.new('ShaderNodeBsdfTranslucent')
	if cross: # the red crosses of some sails, as in ship_sail.gdshader, from the corners' blue
		vc=n.new('ShaderNodeVertexColor'); vc.layer_name='Color'; sep=n.new('ShaderNodeSeparateColor'); L.new(vc.outputs[0],sep.inputs[0]); uv=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'],sx.inputs[0])
		def ma(op,a,b_=None,c_=None):
			q=n.new('ShaderNodeMath'); q.operation=op
			for i,v in enumerate((a,b_,c_)):
				if v is None: continue
				if isinstance(v,(int,float)): q.inputs[i].default_value=v
				else: L.new(v,q.inputs[i])
			return q.outputs[0]
		px=ma('DIVIDE',ma('ABSOLUTE',ma('SUBTRACT',sx.outputs[0],.5)),.24); py=ma('DIVIDE',ma('ABSOLUTE',ma('SUBTRACT',sx.outputs[1],.48)),.36); far=ma('MAXIMUM',px,py); off=ma('MINIMUM',px,py); wide=ma('MULTIPLY_ADD',ma('MULTIPLY',far,far),.30,.09)
		red=ma('MULTIPLY',ma('MULTIPLY',ma('LESS_THAN',off,wide),ma('LESS_THAN',far,1.0)),ma('GREATER_THAN',sep.outputs[2],.5)); mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; L.new(red,mx.inputs[0]); L.new(t.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(.36,.01,.01,1); col=mx.outputs[2]
	else: col=t.outputs[0]
	L.new(col,b.inputs['Base Color']); L.new(col,tr.inputs[0]); L.new(b.outputs[0],mixr.inputs[1]); L.new(tr.outputs[0],mixr.inputs[2]); L.new(mixr.outputs[0],n['Material Output'].inputs[0]); M['sail']=m
	m=mat('flag',(1,1,1),.9); n=m.node_tree.nodes; L=m.node_tree.links; tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); L.new(tc.outputs['UV'],mp.inputs[0]); k=max(0,flag or 0); mp.inputs['Scale'].default_value=(1/3,.5,1); mp.inputs['Location'].default_value=(k%3/3,.5-(k//3)*.5,0); L.new(image(m,SH+'flags.webp',uv=mp.outputs[0]).outputs[0],n['Principled BSDF'].inputs['Base Color']); M['flag']=m
	M['pennant']=mat('pennant',linear(TINT[kind]['pennant']),.9); hide=mat('none',(0,0,0)); n=hide.node_tree.nodes; tp=n.new('ShaderNodeBsdfTransparent'); hide.node_tree.links.new(tp.outputs[0],n['Material Output'].inputs[0]); M['glow']=M['foam']=hide
	if flag==-1: M['flag']=hide # no country: the pictures of the original have only coloured flags without one
	meshes=[o for o in new if o.type=='MESH']
	for o in meshes: # the file's own normals point away from Blender's side of the sails and make them black; let Blender find them
		if 'custom_normal' in o.data.attributes: o.data.attributes.remove(o.data.attributes['custom_normal'])
		o.data.shade_smooth()
	for o in meshes:
		for i,s in enumerate(o.material_slots): s.material=M.get(s.material.name.split('.')[0],M['wood'])
	g=bpy.data.objects.new(kind,None); sc.collection.objects.link(g)
	for o in new:
		if o.parent is None: o.parent=g
	return g,meshes
def passes(name,keep=None): # besides the picture: which thing each pixel shows, which way it faces, and how far it is. Without light
	sc.cycles.use_denoising=False; sc.cycles.samples=16; sc.render.image_settings.color_mode='RGBA'; sc.render.film_transparent=True; sc.view_settings.view_transform='Raw'; sc.render.image_settings.color_depth='16'
	for kind in ('id','normal','depth'):
		m=bpy.data.materials.new(kind); m.use_nodes=True; n=m.node_tree.nodes; L=m.node_tree.links; e=n.new('ShaderNodeEmission'); L.new(e.outputs[0],n['Material Output'].inputs[0])
		if kind=='id': i=n.new('ShaderNodeObjectInfo'); w=n.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions='1D'; L.new(i.outputs['Random'],w.inputs['W']); L.new(w.outputs['Color'],e.inputs[0])
		if kind=='normal': g=n.new('ShaderNodeNewGeometry'); v=n.new('ShaderNodeVectorTransform'); v.vector_type='NORMAL'; v.convert_from='WORLD'; v.convert_to='CAMERA'; L.new(g.outputs['Normal'],v.inputs[0]); q=n.new('ShaderNodeVectorMath'); q.operation='MULTIPLY_ADD'; q.inputs[1].default_value=(.5,.5,.5); q.inputs[2].default_value=(.5,.5,.5); L.new(v.outputs[0],q.inputs[0]); L.new(q.outputs[0],e.inputs[0])
		if kind=='depth': c=n.new('ShaderNodeCameraData'); r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value,r.inputs[2].default_value=NEAR_FAR; L.new(c.outputs['View Z Depth'],r.inputs[0]); L.new(r.outputs[0],e.inputs[0])
		bpy.context.view_layer.material_override=m; out(name+'_'+kind)
	bpy.context.view_layer.material_override=None
NEAR_FAR=[0,20]
