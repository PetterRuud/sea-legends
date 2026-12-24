# The board of the menus with its scored lines, sunk panels and the gold chain with stones; "plain" is the page of a town, which has no lines.
#   blender -b --factory-startup -P art/menu_page.py -- <work folder> <samples> <percent> [plain]
# Needs maps/ of menu_wood.py. One unit is 100 of the original's pixels. The board is as wide as a 16:9 screen; the page is its middle.
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from menu_blender import *
samples,percent=ARGS[:2]; plain='plain' in ARGS
start(3840,2160,int(samples),int(percent)); sc.render.film_transparent=False
W2,H2=640/2,480/2
def P(x,y,z=0): return ((x-W2)*.01,(H2-y)*.01,z*.01)
# ---- the wood, a grid that is finer where the lines are
def st(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
def dense(lo,hi,step,lines,near=3.5,fine=.12):
	a=[np.arange(lo,hi+step,step)]+[np.arange(l-near,l+near,fine) for l in lines]; a=np.unique(np.round(np.concatenate(a),3)); return a[(a>=lo)&(a<=hi)]
vl=[319.5,7.5,313.5,327.5,633.5]; hl=[43.5,89.5,96.5,126.5,474.5]
if plain: vl,hl=[],[]
xs=dense(-110,750,2,vl); ys=dense(-4,484,2,hl); X,Y=np.meshgrid(xs.astype(float),ys.astype(float))
inside=(X>0)&(X<640)
def groove(d,width,depth): return -depth*np.exp(-np.abs(d/width)**2.0)
Z=np.zeros_like(X)
G=(.85,1.0)
if not plain:
	lines=[]
	for y0 in (43.5,89.5): lines.append(np.where(inside,groove(Y-y0,*G),0))
	lines.append(np.where(Y>13,groove(X-319.5,*G),0))
	pan=np.full_like(X,-99.)
	for l,r in ((7.5,313.5),(327.5,633.5)): pan=np.maximum(pan,np.minimum(np.minimum(X-l,r-X),np.minimum(Y-96.5,474.5-Y)))  # how far inside a panel
	head=np.where(pan>1.6,groove(Y-126.5,G[0]*.95,G[1]*.85),0)
	Z+=-1.15*st(-.55,.55,pan)
	Z+=np.minimum.reduce(lines)+head
nx,ny=len(xs),len(ys); co=np.stack([(X-W2)*.01,(H2-Y)*.01,Z*.01],-1).reshape(-1,3); i=np.arange(nx*ny).reshape(ny,nx)
F=np.stack([i[1:,:-1],i[1:,1:],i[:-1,1:],i[:-1,:-1]],-1).reshape(-1,4)
me=bpy.data.meshes.new('wood'); me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel().astype(np.float32)); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,4)); me.update(calc_edges=True); me.shade_smooth()
ob=bpy.data.objects.new('wood',me); sc.collection.objects.link(ob)
m=mat('wood',(1,1,1),.4); n=m.node_tree.nodes; L=m.node_tree.links; b=n['Principled BSDF']; b.inputs['Specular IOR Level'].default_value=.35
tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); L.new(tc.outputs['Object'],mp.inputs[0]); mp.inputs['Location'].default_value=(.5,.5,0); mp.inputs['Scale'].default_value=(1/(3840/450),1/4.8,1)
def picture(f,data=False):
	t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f); t.extension='EXTEND'; t.image.colorspace_settings.name='Non-Color' if data else 'sRGB'; L.new(mp.outputs[0],t.inputs[0]); return t
c=picture(D+'maps/colour.png'); L.new(c.outputs[0],b.inputs['Base Color']); r=picture(D+'maps/rough.png',True); L.new(r.outputs[0],b.inputs['Roughness'])
h=np.load(D+'maps/height.npy')[::-1]; hi=bpy.data.images.new('h',3840,2160,float_buffer=True,is_data=True); hi.pixels.foreach_set(np.stack([h,h,h,np.ones_like(h)],-1).ravel().astype(np.float32)); hi.pack()
t=n.new('ShaderNodeTexImage'); t.image=hi; L.new(mp.outputs[0],t.inputs[0]); bu=n.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.01; bu.inputs['Strength'].default_value=1; L.new(t.outputs[0],bu.inputs['Height']); L.new(bu.outputs[0],b.inputs['Normal'])
ob.data.materials.append(m)
# ---- the border: gold links with red, green and blue stones, each where the original has it
gold=mat('gold',(1.0,.62,.20),.24,1)
dark=mat('dark',(.34,.16,.045),.5,.75)
stone={'r':mat('red',(.55,.004,.004),.06,0,Coat_Weight=1.),'g':mat('green',(.01,.17,.02),.08,0,Coat_Weight=1.),'b':mat('blue',(.003,.025,.55),.06,0,Coat_Weight=1.)}
for k,s in stone.items(): # light gathers in a polished stone on the side away from the lamp
	n=s.node_tree.nodes; L=s.node_tree.links; q=n['Principled BSDF']; ge=n.new('ShaderNodeNewGeometry'); do=n.new('ShaderNodeVectorMath'); do.operation='DOT_PRODUCT'; do.inputs[1].default_value=(.62,-.62,.48); L.new(ge.outputs['Normal'],do.inputs[0]); r=n.new('ShaderNodeValToRGB'); L.new(do.outputs['Value'],r.inputs[0]); e=r.color_ramp.elements; e[0].position=.25; e[0].color=(0,0,0,1); e[1].position=1; e[1].color=(*{'r':(.75,.03,.02),'g':(.06,.50,.10),'b':(.03,.14,.95)}[k],1); L.new(r.outputs[0],q.inputs['Emission Color']); q.inputs['Emission Strength'].default_value=.8; c=q.inputs['Base Color'].default_value; q.inputs['Base Color'].default_value=(c[0]*.6,c[1]*.6,c[2]*.6,1)
def mesh(maker,name,mt,**k):
	maker(**k); o=bpy.context.object; me=o.data; me.shade_smooth(); me.materials.append(mt); bpy.data.objects.remove(o); return me
T=bpy.ops.mesh.primitive_torus_add; Sp=bpy.ops.mesh.primitive_uv_sphere_add
ball=mesh(Sp,'ball',gold,segments=20,ring_count=12,radius=1); ring=mesh(T,'ring',gold,major_radius=1,minor_radius=.26,major_segments=28,minor_segments=10); thin=mesh(T,'thin',gold,major_radius=1,minor_radius=.17,major_segments=40,minor_segments=10)
gem={k:mesh(Sp,'gem'+k,s,segments=28,ring_count=16,radius=1) for k,s in stone.items()}; barmesh=mesh(Sp,'back',dark,segments=16,ring_count=8,radius=1)
def curl(): # one link: a gold wire in the shape of an S
	cu=bpy.data.curves.new('s','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.40; cu.bevel_resolution=4; s=cu.splines.new('NURBS'); pts=[(-2.7,.9,.0),(-3.2,-.5,.1),(-2.2,-1.35,.35),(-1.0,-.7,.7),(0,.0,.9),(1.0,.7,.7),(2.2,1.35,.35),(3.2,.5,.1),(2.7,-.9,.0)]
	s.points.add(len(pts)-1)
	for a,q in zip(s.points,pts): a.co=(*q,1); a.radius=1
	s.points[0].radius=s.points[-1].radius=.75; s.use_endpoint_u=True; s.order_u=4; o=bpy.data.objects.new('s',cu); sc.collection.objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); me.shade_smooth(); me.materials.clear(); me.materials.append(gold); return me
S1=curl()
def put(me,x,y,z,sx,sy,sz,turn=0,tilt=0):
	o=bpy.data.objects.new('o',me); sc.collection.objects.link(o); o.location=P(x,y,z); o.scale=(sx*.01,sy*.01,sz*.01); o.rotation_euler=(0,tilt,turn); return o
def chain(along,fixed,lo,hi,stones,lift=0):
	# along: 'x' or 'y'. stones: (place, kind)
	at=(lambda s,o=0:(s,fixed+o)) if along=='x' else (lambda s,o=0:(fixed+o,s)); turn=0 if along=='x' else math.pi/2
	q=lambda me,s,o,z,l,w,h,extra=0,tilt=0: put(me,*at(s,o),z+lift,l,w,h,turn+extra,tilt)
	q(barmesh,(lo+hi)/2,0,-.2,(hi-lo)/2*1.0,2.0,.55)
	marks=sorted(stones); busy=[]
	for s,k in marks:
		if k=='g': q(gem['g'],s,0,1.0,2.4,1.35,1.2); q(thin,s,0,.7,2.75,1.75,1.4); busy.append((s-3.4,s+3.4)); 
		if k=='r':
			q(gem['r'],s,0,1.2,2.5,2.0,1.7); q(thin,s,0,.7,2.8,2.3,1.6)
			for d in (-1,1):
				for j in range(4): q(ring,s+d*(4.1+1.45*j),0,.6,1.5,1.5,1.5,0,math.pi/2) if along=='x' else ringy(fixed,s+d*(4.1+1.45*j),lift)
			busy.append((s-9.6,s+9.6))
		if k=='B':
			q(gem['b'],s,0,1.2,5.2,2.4,2.0); q(thin,s,0,.7,5.7,2.9,1.8)
			for d in (-1,1): q(ball,s+d*8.2,0,.4,2.4,1.1,1.0); q(ball,s+d*11.2,0,.3,1.1,.8,.8)
			busy.append((s-12,s+12))
		if k in ('c','R','m'): busy.append((s-(5 if k!='R' else 17),s+(5 if k!='R' else 17)))
	pos=lo
	for a,b_ in sorted(busy)+[(hi,hi+1)]:
		room=a-pos
		if room>2.5:
			n_=max(1,round(room/7.6)); w=room/n_
			for j in range(n_):
				s=pos+w*(j+.5); o=q(S1,s,0,.45,w/7.2,1.12*(1 if j%2 else -1),1.0)
				if j: q(ball,pos+w*j,0,.7,.85,1.5,1.1)
		pos=max(pos,b_)
def ringy(x,y,lift): o=put(ring,x,y,.6+lift,1.5,1.5,1.5); o.rotation_euler=(math.pi/2,0,0)
def rose(x,y,r,kind,z=0): # a round stone in a gold setting
	put(gem[kind],x,y,1.4*r/4+z,r*.80,r*.80,r*.62); o=put(ring,x,y,.8+z,r*1.02,r*1.02,r*1.0); put(thin,x,y,.4+z,r*1.36,r*1.36,r*.9)
top=[(4,'c'),(34,'g'),(70,'r'),(106,'g'),(136,'r'),(157,'B'),(176,'r'),(206,'g'),(242,'r'),(278,'g'),(320,'R')]; top+=[(640-a,k) for a,k in top[:-1]]
side=[(4,'c'),(34,'g'),(70,'r'),(108,'g'),(144,'r'),(180,'g'),(222,'r'),(242,'B'),(262,'r'),(302,'g'),(338,'r'),(374,'g'),(410,'r'),(446,'g'),(476,'c')]
middle=[(40,'g'),(76,'r'),(112,'g'),(148,'r'),(184,'g'),(226,'r'),(247,'B'),(266,'r'),(308,'g'),(344,'r'),(380,'g'),(416,'r'),(452,'g')]
if plain: middle=[]
e=1.9
chain('x',e,0,640,top); chain('x',480-e,0,640,top); chain('y',e,0,480,side); chain('y',640-e,0,480,side)
if middle: chain('y',320,16,464,middle,.2)
for x in (4,636):
	for y in (4,476): rose(x,y,3.0,'b')
for y in (6.3,473.7):
	rose(320,y,6.0,'r',.4); rose(308.4,y-(2.3 if y<99 else -2.3),2.9,'b'); rose(331.6,y-(2.3 if y<99 else -2.3),2.9,'b')
# ---- light from the upper left
area((-26,23,17),(0,0,0),9,11500,(1,.96,.90)); w=.50
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; nt=wd.node_tree; bg=nt.nodes['Background']; bg.inputs['Strength'].default_value=w
# a room to be mirrored in the gold: light above, dark below
g=nt.nodes.new('ShaderNodeTexGradient'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp2=nt.nodes.new('ShaderNodeMapping'); mp2.inputs['Rotation'].default_value=(0,0,math.radians(50)); nt.links.new(tc.outputs['Generated'],mp2.inputs[0]); nt.links.new(mp2.outputs[0],g.inputs[0]); cr=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(g.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0])
cr.color_ramp.elements[0].color=(.25,.22,.2,1); cr.color_ramp.elements[0].position=.1; cr.color_ramp.elements[1].color=(1.5,1.4,1.3,1); cr.color_ramp.elements[1].position=.9
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=3840/450; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=(0,0,5); sc.camera=co
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_depth='16'; sc.render.filepath=D+f'render/page'+('_plain' if plain else '')+'.png'
bpy.ops.render.render(write_still=True)
