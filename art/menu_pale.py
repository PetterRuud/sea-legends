# The things in the pale pictures of the panels, each a scene of its own: the ships of the fleet, the shop, the shipyard (yard), the armourer (arms), and the ship of the waiting page (tile).
#   blender -b --factory-startup -P art/menu_pale.py -- <work folder> <percent> <fleet|shop|yard|arms|tile> ...
# Writes render/<name>.png and the passes that menu_wood.py makes the stain in the wood of: which thing, which way it faces, how far it is.
# A panel is 305x377 pixels of the original, 4.5 times as many here. Things lie where the original's picture has something of the kind.
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from menu_blender import *; import menu_blender as bl,random
from mathutils import noise
PERCENT=int(ARGS.pop(0))

def fleet():
	start(1372,1696,32,PERCENT)
	# The camera looks along +y and is nearly without perspective. How deep a ship lies in the picture is set by hand, as in the original:
	# x and foot: part of the picture's width and height; wide: part of the width it fills
	WIDE=100; HIGH=WIDE*1696/1372; TOP=HIGH/2
	def put(kind,x,foot,wide,turn,y):
		g,ms=ship(kind); g.rotation_euler=(0,0,math.radians(turn)); bpy.context.view_layer.update(); c=[o.matrix_world@Vector(q) for o in ms for q in o.bound_box]; lo,hi=min(q.x for q in c),max(q.x for q in c); s=wide*WIDE/(hi-lo); g.scale=(s,)*3; g.location=((x-.5)*WIDE-(lo+hi)/2*s,y,TOP-foot*HIGH)
		bpy.ops.mesh.primitive_plane_add(size=1,location=((x-.5)*WIDE,y-45,TOP-foot*HIGH-10-.1),rotation=(math.pi/2,0,0)); h=bpy.context.object; h.scale=(wide*WIDE*1.1,20,1); h.is_holdout=True # hides what is under water
	put('frigate',.62,.845,.60,72,0); put('warship',.25,.665,.47,60,150); put('brig',.75,.555,.40,-68,300)
	sun((-.6,-.7,.75),3.2,(1,.96,.9),.05); sky(.6)
	look((0,-900,0),(0,0,0),1,WIDE); c=sc.camera.data; c.sensor_fit='HORIZONTAL'
	sc.render.film_transparent=True; sc.render.image_settings.color_mode='RGBA'; out('fleet'); bl.NEAR_FAR[:]=[860,1240]; passes('fleet')

def shop():
	start(1372,1696,48,PERCENT); random.seed(3)
	def box(x,y,z,w,d,h,rot=(0,0,0),m=None,bevel=.012):
		bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z),rotation=rot); o=bpy.context.object; o.scale=(w,d,h); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=2; o.data.materials.append(m or WOOD); return o
	WOOD=mat('w',(.30,.19,.10),.7); n=WOOD.node_tree.nodes; tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,1); WOOD.node_tree.links.new(tc.outputs['Object'],mp.inputs[0]); t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(D+'tex/wood_table_worn_diffuse.jpg'); t.projection='BOX'; t.projection_blend=.2; WOOD.node_tree.links.new(mp.outputs[0],t.inputs[0]); WOOD.node_tree.links.new(t.outputs[0],n['Principled BSDF'].inputs['Base Color'])
	SACK=mat('sack',(.52,.41,.26),.95); ROPE=mat('rope',(.25,.17,.08),.9)
	def sack(x,y,z,s,flat=.75,turn=0,lean=0,tie=True,seed=0):
		bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=1,location=(x,y,z)); o=bpy.context.object
		for v in o.data.vertices:
			p=v.co.copy(); q=p.normalized(); a=math.atan2(q.y,q.x); r=1+.10*noise.noise(q*1.6+Vector((seed,0,0)))+.035*noise.noise(q*5+Vector((seed,3,0)))
			k=max(0,q.z-.55)/.45; pinch=1-.86*k**1.0 if tie else 1; fold=1+.10*k*math.sin(a*9+seed); v.co=Vector((q.x*r*pinch*fold,q.y*r*pinch*fold,(q.z*flat if q.z<0 else q.z*(flat+.45*k))*r)); v.co.z=max(v.co.z,-flat*.72)
		o.scale=(s,s*.85,s); o.rotation_euler=(lean*.4,lean,turn); o.data.shade_smooth(); o.data.materials.append(SACK)
		if tie:
			bpy.ops.mesh.primitive_torus_add(major_radius=.21*s,minor_radius=.035*s,major_segments=32,minor_segments=8); r=bpy.context.object; r.parent=o; r.scale=(1/s,1/s/.85,1/s); r.location=(0,0,flat*.93+.17); r.data.materials.append(ROPE)
		return o
	def place(name,x,y,z,s,turn=0,tilt=(0,0),only=None):
		g,parts=model(name); g.location=(x,y,z); g.scale=(s,)*3; g.rotation_euler=(tilt[0],tilt[1],math.radians(turn))
		if only:
			for k,o in list(parts.items()):
				if not any(q in k for q in only): bpy.data.objects.remove(o)
		return g,parts
	# post and beams
	box(-.20,.25,1.6,.30,.27,4.4,(0,math.radians(-1.2),0)); box(.6,.45,3.42,4,.24,.26,(0,math.radians(-5),0)); box(-.02,.05,2.86,.14,.14,1.0,(0,math.radians(40),0))
	def bag(x,y,z,w,h,turn=0,lean=0,seed=0): # a full sack that lies on its side
		bpy.ops.mesh.primitive_uv_sphere_add(segments=72,ring_count=48,radius=1,location=(x,y,z)); o=bpy.context.object
		for v in o.data.vertices:
			q=v.co.normalized(); e=.62; f=lambda a:math.copysign(abs(a)**e,a); p=Vector((f(q.x)*.92,q.y,f(q.z)*.9)); k=abs(q.x)**3; r=1+.07*noise.noise(q*1.7+Vector((seed,0,0)))+.03*k*math.sin(math.atan2(q.z,q.y)*7+seed); p.z+=-.12*(1-q.x*q.x) if q.z<0 else .05*(1-q.x*q.x); v.co=p*r
		o.scale=(w,h*1.1,h); o.rotation_euler=(0,lean,turn); o.data.shade_smooth(); o.data.materials.append(SACK); return o
	# left: sacks, barrel on a crate, chest
	box(-.98,.55,2.30,.95,.7,.06)
	bag(-1.12,.40,2.50,.30,.18,.1,.05,1); bag(-.66,.38,2.49,.26,.17,-.1,-.05,2); bag(-1.10,.40,2.84,.28,.18,0,-.06,3); bag(-.64,.42,2.82,.27,.18,.15,.08,4); bag(-.88,.42,3.14,.30,.17,0,.03,5)
	g,_=place('wine_barrel_01',-.88,.42,1.17,1.22); box(-.92,.5,.60,.9,.75,1.1)
	g,_=place('treasure_chest',-.72,-.55,.10,1.34,24)
	# right: shelf on the wall with its things, shield and swords below, sacks on a bench, open barrel
	box(.72,.72,1.35,1.66,.05,2.0,m=WOOD); box(.72,.36,2.17,1.66,.62,.075,(0,math.radians(-4),0)); box(.02,.40,1.74,.08,.5,.85)
	g,b=place('wine_bottles_01',0,0,0,1)
	for k,(o,x) in enumerate(zip([o for q,o in b.items() if 'bordeaux' in q or 'champagne' in q],(.08,.30))): o.location=(x,.20,2.17+x*.07); o.scale=(2.1,2.1,1.7); o.rotation_euler=(0,0,k)
	for q,o in b.items():
		if 'alsace' in q or 'burgundy' in q: bpy.data.objects.remove(o)
	IRON=mat('iron',(.35,.33,.30),.35,1); IRON2=mat('iron2',(.25,.23,.20),.4,1)
	bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=.15,location=(.63,.22,2.33)); h=bpy.context.object; h.scale=(1.1,1,1.12); h.data.shade_smooth(); h.data.materials.append(IRON)
	bpy.ops.mesh.primitive_torus_add(major_radius=.15,minor_radius=.02,location=(.63,.20,2.31)); h=bpy.context.object; h.scale=(1.55,1.1,.6); h.data.materials.append(IRON2)
	box(.63,.10,2.42,.03,.30,.10,m=IRON2)
	g,_=place('treasure_chest',1.10,.28,2.23,.52,16)
	def sword(x,z,a): # a blade, a guard, a grip and a knob
		e=Euler((0,math.radians(a),0)).to_matrix(); at=lambda d:Vector((x,.60,z))+e@Vector((0,0,d)); r=(0,math.radians(a),0)
		box(*at(-.02),.045,.014,.92,r,IRON,.004); box(*at(.45),.24,.03,.03,r,IRON2,.008); box(*at(.55),.035,.03,.18,r,WOOD,.01)
		bpy.ops.mesh.primitive_uv_sphere_add(radius=.04,location=at(.66)); bpy.context.object.data.materials.append(IRON2)
	sword(.80,1.76,50); sword(.80,1.76,-50)
	def shield(x,y,z,s):
		n=40; V=[];F=[]
		for j in range(n+1):
			for i in range(n+1):
				u=i/n*2-1; t=j/n; w=.5*(1-max(0,t-.35)**2.1*2.42) if t<1 else 0; w=max(w,0); V.append((u*w*s,-(.10*(1-u*u)+.04)*s*min(1,w*4),(.55-1.18*t+.05*(abs(u))*(t<.05))*s))
		F=[(j*(n+1)+i,(j+1)*(n+1)+i,(j+1)*(n+1)+i+1,j*(n+1)+i+1) for j in range(n) for i in range(n)]; me=bpy.data.meshes.new('sh'); me.from_pydata(V,[],F); me.shade_smooth(); o=bpy.data.objects.new('sh',me); sc.collection.objects.link(o); o.location=(x,y,z); me.materials.append(IRON); return o
	shield(.80,.58,1.76,.42); q=shield(.80,.60,1.765,.49); q.data.materials[0]=IRON2; box(.80,.515,1.745,.022,.02,.42,m=IRON2,bevel=.004); box(.80,.51,1.82,.33,.02,.022,m=IRON2,bevel=.004)
	box(.72,.10,.98,1.6,.7,.07); box(.05,.1,.5,.1,.6,.95)
	bag(.42,.05,1.17,.36,.17,.05,.03,8); bag(1.12,.10,1.17,.34,.17,-.1,-.02,9); bag(.80,.08,1.44,.42,.16,.02,-.05,11)
	g,b=place('wine_barrel_01',.80,-.70,-.10,1.34)
	bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(mat('f',(.3,.2,.12),.9)); floor=bpy.context.object
	area((-4,-5,6),(0,0,1.4),2.2,520,(1,.96,.9)); sky(.35,(1,.97,.92)); look((.0,-8.2,2.1),(0,0,1.60),86); sc.camera.data.sensor_fit='VERTICAL'; sc.camera.data.sensor_height=36
	sc.render.film_transparent=True; sc.render.image_settings.color_mode='RGBA'; floor.is_shadow_catcher=False; floor.visible_camera=False
	out('shop'); bl.NEAR_FAR[:]=[6.5,9.6]; passes('shop')

def tile(): # the small ship of the page that is shown while one waits for a battle, 64x48 of the original
	start(1152,864,32,PERCENT); g,ms=ship('brig'); g.rotation_euler=(0,0,math.radians(68)); bpy.context.view_layer.update(); c=[o.matrix_world@Vector(q) for o in ms for q in o.bound_box]; lo,hi=min(q.x for q in c),max(q.x for q in c); s=46/(hi-lo); g.scale=(s,)*3; g.location=(-2-(lo+hi)/2*s,0,-18)
	bpy.ops.mesh.primitive_plane_add(size=1,location=(0,-45,-28),rotation=(math.pi/2,0,0)); h=bpy.context.object; h.scale=(80,20,1); h.is_holdout=True
	sun((-.6,-.7,.75),3.2,(1,.96,.9),.05); sky(.6); look((0,-900,0),(0,0,0),1,64); c=sc.camera.data; c.sensor_fit='HORIZONTAL'; sc.render.film_transparent=True; sc.render.image_settings.color_mode='RGBA'; out('tile'); bl.NEAR_FAR[:]=[860,1240]; passes('tile')

# In the two below the camera has no perspective, and a unit is a pixel of the original: x to the right, y down, and how near a thing is.
def at(x,y,near=0): return Vector((x,-near,-y))
def flat(name): start(1372,1696,40,PERCENT); area((-160,-420,120),(150,0,-190),160,6.5e6,(1,.96,.9)); sky(.45,(1,.97,.92)); look((152.5,-900,-188.5),(152.5,0,-188.5),1,377); c=sc.camera.data; c.sensor_fit='VERTICAL'; sc.render.film_transparent=True; sc.render.image_settings.color_mode='RGBA'
def done(name): out(name); bl.NEAR_FAR[:]=[700,1100]; passes(name)
def own(o,m,smooth=True):
	o.data.materials.append(m)
	if smooth: o.data.shade_smooth()
	return o
def beam(a,b,w,d,m,bevel=.8): # a board from a to b, w wide and d deep
	a,b=Vector(a),Vector(b); bpy.ops.mesh.primitive_cube_add(size=1,location=(a+b)/2); o=bpy.context.object; o.scale=((b-a).length,d,w); o.rotation_euler=(0,-math.atan2((b-a).z,(b-a).x),0); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); q=o.modifiers.new('b','BEVEL'); q.width=bevel; q.segments=2; return own(o,m,False)
def rod(a,b,r,m,r2=None):
	a,b=Vector(a),Vector(b); bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=r,radius2=r if r2 is None else r2,depth=(b-a).length,location=(a+b)/2); o=bpy.context.object; o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); return own(o,m)
def ball(p,r,m,s=(1,1,1),turn=0): bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=28,radius=r,location=p,rotation=(0,turn,0)); o=bpy.context.object; o.scale=s; return own(o,m)
def ring(p,R,r,m,rot=(math.pi/2,0,0),s=(1,1,1)): bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=72,minor_segments=16,location=p,rotation=rot); o=bpy.context.object; o.scale=s; return own(o,m)
def plate(pts,deep,m,near=0,bevel=.6): # an outline in the plane of the picture, some pixels thick
	cu=bpy.data.curves.new('p','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=deep/2; cu.bevel_depth=bevel; cu.bevel_resolution=2; s=cu.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=True
	for p,q in zip(s.points,pts): p.co=(q[0],-q[1],0,1)
	o=bpy.data.objects.new('p',cu); sc.collection.objects.link(o); o.rotation_euler=(math.pi/2,0,0); o.location=(0,-near,0); cu.materials.append(m); return o
def wire(pts,r,m,near=0): # a line through the points
	cu=bpy.data.curves.new('w','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=3; s=cu.splines.new('NURBS'); s.points.add(len(pts)-1); s.use_endpoint_u=True; s.order_u=min(4,len(pts))
	for p,q in zip(s.points,pts): v=at(q[0],q[1],q[2] if len(q)>2 else near); p.co=(*v,1)
	o=bpy.data.objects.new('w',cu); sc.collection.objects.link(o); cu.materials.append(m); return o
def turned(x,y,deg,pts,s=1,flip=1): c,n=math.cos(math.radians(deg)),math.sin(math.radians(deg)); return [(x+(a*c-b*flip*n)*s,y+(a*n+b*flip*c)*s) for a,b in pts]
def smooth_line(pts,n=6): # a round line through the points of an outline (Catmull and Rom)
	o=[]
	for i in range(len(pts)):
		p=[Vector((*pts[(i+k)%len(pts)],0)) for k in (-1,0,1,2)]
		for j in range(n): t=j/n; v=.5*((2*p[1])+(p[2]-p[0])*t+(2*p[0]-5*p[1]+4*p[2]-p[3])*t*t+(3*p[1]-p[0]-3*p[2]+p[3])*t**3); o.append((v.x,v.y))
	return o
def colours(): return mat('wood',(.30,.19,.10),.7),mat('wood2',(.22,.13,.07),.7),mat('iron',(.30,.29,.27),.4,.6),mat('paper',(.70,.62,.44),.9),mat('rope',(.35,.26,.14),.9)
def barrel(x,y,s,tilt,near=0): g,_=model('wine_barrel_01'); g.location=at(x,y,near); g.scale=(s,)*3; g.rotation_euler=(math.radians(tilt),0,math.radians(20)); return g

def yard():
	flat('yard'); W,W2,I,PA,RO=colours(); r=random.Random(5)
	# a sea chart on the wall, with the lines of its compass and a coast
	plate([(-6,-6),(120,-6),(117,70),(121,150),(118,176),(-6,176)],1,PA,-60).is_holdout=True # bare wood
	for k in range(16): a=k*math.pi/8+.12; l=min(200,*( [abs((119-52)/math.cos(a))] if math.cos(a)>.05 else []),*([abs(163/math.sin(a))] if math.sin(a)<-.05 else []),*([12/math.sin(a)] if math.sin(a)>.05 else [])); wire([(52,163,-58),(52+l*math.cos(a),163+l*math.sin(a),-58)],.55,W2)
	plate([p for k in range(16) for p in [(52+(13 if k%4==0 else 9 if k%2==0 else 4)*math.sin(k*math.pi/8),163-(13 if k%4==0 else 9 if k%2==0 else 4)*math.cos(k*math.pi/8))]],1.5,W2,-57,.2)
	plate(smooth_line([(52,-6),(56,14),(76,30),(82,50),(98,62),(104,84),(96,104),(108,118),(118,110),(118,40),(114,-6)]),1.5,W2,-58,.3); plate(smooth_line([(28,118),(38,102),(46,92),(48,108),(40,124),(44,140),(34,150),(28,136)]),1.5,W2,-58,.3); plate(smooth_line([(-6,60),(8,70),(14,92),(6,110),(-6,112)]),1.5,W2,-58,.3)
	# rolled charts on a shelf
	beam(at(118,128,-30),at(190,124,-30),7,30,W); 
	for x,y,R in ((153,62,21),(166,101,19),(136,107,12)):
		rod(at(x,y,-60),at(x,y,-14),R,PA); wire([(x+R*(1-k/52)*math.cos(k*.36),y+R*(1-k/52)*math.sin(k*.36),-13) for k in range(46)],.9,W2)
	# the plan of a ship on the other wall
	plate([(188,-6),(312,-6),(312,138),(190,140)],1,PA,-60).is_holdout=True; plate([(190,117)]+[(190+x,117+1.6*math.sin(x*.55)) for x in range(4,122,2)]+[(312,117),(312,136),(190,138)],1,W2,-56,.2); beam(at(186,141,-52),at(312,138,-52),6,8,W)
	g,ms=ship('brig'); g.rotation_euler=(0,0,math.radians(-90)); g.scale=(3.1,)*3
	bpy.context.view_layer.update(); c=[o.matrix_world@Vector(q) for o in ms for q in o.bound_box]; lo,hi=min(q.x for q in c),max(q.x for q in c); s=100/(hi-lo); g.scale=(3.1*s,)*3; g.location=at(249-(lo+hi)/2*s,119,-38)
	# table with a chart that hangs over its edge
	beam(at(-8,196,-8),at(142,192,-8),15,60,W,1.5); beam(at(-8,212,-14),at(136,209,-14),13,40,W2)
	for a,b,w in ((44,38,15),(100,96,13),(150-4,144,11)): beam(at(a,204,-12),at(b,352,-12),w,16,W,1.2)
	beam(at(-8,322,-22),at(150,314,-22),9,10,W2)
	rod(at(-6,186,16),at(124,182,16),6.5,PA); ring(at(124,182,16),5,1,W2,(0,math.pi/2,0)); plate([(20,184),(92,183),(90,214),(84,224),(30,226),(22,214)],1,PA,24,.3)
	# the anchor leans on it: shank, wooden stock with iron bands, ring, two arms with flukes
	top,crown=(212,162),(120,350); d=Vector((crown[0]-top[0],crown[1]-top[1],0)).normalized(); rod(at(*top,52),at(*crown,40),6.2,I,9.5)
	def on(t,o=0,n=0): return at(top[0]+(crown[0]-top[0])*t-d.y*o,top[1]+(crown[1]-top[1])*t+d.x*o,52-12*t+n)
	ring(at(221,148,52),18,3.4,I,(math.pi/2,.25,0)); ball(at(*top,52),8.5,I)
	a,b=Vector((102,140)),Vector((292,246)); st=lambda t:a+(b-a)*t
	for k in (0,1): p,q=st(k*.5),st(.5+k*.5); u=(b-a).normalized(); n=Vector((-u.y,u.x)); w=(9,14,9); plate([tuple(p-n*w[k]),tuple(q-n*w[k+1]),tuple(q+n*w[k+1]),tuple(p+n*w[k])],22,W,66,1.2)
	for t in (.05,.26,.44,.56,.74,.95): p=st(t); n=Vector((-u.y,u.x)); w=9+5*(1-abs(t-.5)*2)+1.6; v=u*3.0; plate([tuple(p-n*w-v),tuple(p-n*w+v),tuple(p+n*w+v),tuple(p+n*w-v)],26,I,66,.5)
	arms=[(72,246),(80,292),(96,328),(120,352),(150,352),(180,338),(196,326)]; wire([(x,y,40) for x,y in arms],6.5,I); wire([(x,y,40) for x,y in arms[1:-1]],8.5,I)
	plate(smooth_line([(70,226),(88,254),(94,284),(80,276),(68,262),(64,244)]),7,I,46,1); plate(smooth_line([(212,318),(190,346),(166,358),(170,340),(182,326),(196,318)]),7,I,46,1)
	barrel(247,398,128,24,90); wire([(70+24*math.cos(k*.42)*(1-k*.004),366+7*math.sin(k*.42)-k*.18,30) for k in range(60)],2.6,RO)
	done('yard')

def arms():
	flat('arms'); W,W2,I,PA,RO=colours(); r=random.Random(5)
	beam(at(-14,-16,-40),at(76,50,-40),34,24,W,1.5); beam(at(14,100,-16),at(320,38,-16),27,30,W,1.6); beam(at(53,96,-22),at(57,312,-22),25,30,W,1.6); beam(at(22,92,-6),at(42,136,-6),12,18,W2); 
	# a round shield, helmets and balls on the beam
	ball(at(121,42,-10),30,I,(1,.35,1)); ring(at(121,42,0),30,2.2,W2); ball(at(121,42,2),7,W2,(1,.6,1))
	for k in range(12): a=k*math.pi/6; wire([(121+9*math.cos(a),42+9*math.sin(a),2.5),(121+20*math.cos(a+.10),42+20*math.sin(a+.10),0),(121+29*math.cos(a+.16),42+29*math.sin(a+.16),-7)],1.1,W2)
	def helmet(x,y,s,near=0,lean=0): # a cap with a comb and a brim that is turned up at both ends
		ball(at(x,y,near),13*s,I,(1,1,1.05),lean); wire([(x+14.0*s*math.sin(t),y-14.8*s*math.cos(t),near) for t in np.linspace(-1.3,1.3,12)],2.2*s,W2)
		plate([(x+u*s,y+v*s) for u,v in smooth_line([(-26,-3),(-15,6),(0,8),(15,6),(26,-3),(18,11),(0,15),(-18,11)],4)],3*s,W2,near+14*s,.5)
	helmet(168,46,.8,2); helmet(204,38,.85,2); helmet(74,68,.62,6)
	# pistols: stock, barrel, lock and guard, 60 long
	P=smooth_line([(-30,-3),(-6,-3.4),(6,-4),(14,-1.5),(22,3),(27,10),(27,16),(22,18),(18,12),(12,6),(2,3.6),(-14,3),(-30,2.2)],5)
	def pistol(x,y,deg,s=1,flip=1):
		plate(turned(x,y,deg,P,s,flip),6*s,W,2,.7); q=turned(x,y,deg,[(-33,-3.8),(4,-4.6)],s,flip); rod(at(*q[0],5),at(*q[1],5),2.3*s,I,3.0*s); plate(turned(x,y,deg,[(-3,-4),(9,-4),(10,1),(4,3),(-3,1)],s,flip),3*s,I,6,.3); plate(turned(x,y,deg,smooth_line([(2,-4),(1,-10),(5,-12),(8,-9),(7,-4)],3),s,flip),2.5*s,I,6.5,.3); wire([(*p,5) for p in turned(x,y,deg,[(0,4),(2,9),(8,9.5),(11,5)],s,flip)],.8*s,I); q=turned(x,y,deg,[(25,16)],s,flip)[0]; ball(at(*q,3),3.4*s,I)
	pistol(149,126,170,.92,-1); pistol(143,150,-12,.80); pistol(156,172,172,1.15,-1)
	# a musket
	M=smooth_line([(-62,-2.6),(20,-3.2),(34,-4),(46,-2),(66,-1),(67,9),(48,8),(32,4),(18,2.4),(-62,2)],4); m=(93,205,73); plate(turned(*m,M),6,W,2,.7); q=turned(*m,[(-70,-3),(24,-3.4)]); rod(at(*q[0],4.5),at(*q[1],4.5),1.7,I,2.6); plate(turned(*m,[(20,-4),(34,-4.6),(35,1),(22,1)]),3,I,6,.3); plate(turned(*m,smooth_line([(28,-4),(26,-11),(31,-13),(34,-9),(33,-4)],3)),2.5,I,6.5,.3); wire([(*p,5) for p in turned(*m,[(24,3),(27,9),(36,9),(39,5)])],.9,I)
	for k in (-46,-26,-6): q=turned(*m,[(k,-5),(k,3)]); rod(at(*q[0],4.6),at(*q[1],4.6),1.6,I)
	# a dagger across a cutlass
	k=(168,243,49); plate(turned(*k,[(-20,-3),(46,-1),(50,0),(46,1),(-20,3)]),2,I,4,.4); q=turned(*k,[(-22,-13),(-22,13),(-23,0),(-41,0),(-44,0)]); rod(at(*q[0],5),at(*q[1],5),1.8,W2); rod(at(*q[2],5),at(*q[3],5),2.4,W); ball(at(*q[4],5),3.8,I)
	c=(176,236,142); plate(turned(*c,smooth_line([(-28,-3),(4,-2),(30,-6),(54,-17),(40,-1),(16,8),(-10,7),(-28,4)],5)),2,I,9,.4); q=turned(*c,[(-30,0),(-48,-1)]); rod(at(*q[0],10),at(*q[1],10),2.6,W); wire([(*p,11) for p in turned(*c,[(-29,-6),(-29,8),(-38,12),(-48,8),(-51,-1)])],1.8,I); ball(at(*turned(*c,[(-51,-1)])[0],10),3.4,I)
	# halberds and spears lean on the wall
	for x0,y0,x1,y1,k,n in ((204,330,296,98,'spear',-2),(232,345,262,122,'halberd',2),(250,350,283,130,'bill',6),(282,345,298,158,'spear',4),(236,352,306,196,'spear',8),(266,352,300,222,'halberd',11)):
		rod(at(x0,y0,n),at(x1,y1,n),2.1,W); g=math.degrees(math.atan2(y1-y0,x1-x0))
		plate(turned(x1,y1,g,smooth_line([(-4,-2),(4,-5.5),(24,0),(4,5.5),(-4,2)],3) if k=='spear' else [(-10,-2.4),(4,-2.2),(28,0),(4,2.2),(-10,2.4)]),2,I,n+1.5,.4)
		if k!='spear': plate(turned(x1,y1,g,[(-7,-2),(-9,-9),(-15,-15),(-6,-17),(2,-15.5),(10,-17),(15,-13),(8,-8),(5,-2)]),2,I,n+2,.4); plate(turned(x1,y1,g,[(-6,2),(-2,14 if k=='bill' else 10),(2,2)]),2,I,n+2,.4)
		for t in (.90,.84): p=Vector((x0+(x1-x0)*t,y0+(y1-y0)*t)); ball(at(p.x,p.y,n),3,W2)
	# arrows in their quiver
	for j in range(9): x=20+j*4.2+r.uniform(-1,1); y=222+r.uniform(-7,9); rod(at(36+(x-36)*.35,322,-4+j%3*3),at(x,y,-4+j%3*3),.8,W); plate([(x-3.4,y-9),(x,y-13),(x+3.4,y-9),(x+2.6,y+5),(x-2.6,y+5)],1,PA,-3+j%3*3,.3)
	rod(at(34,330,2),at(30,262,2),13,W2,15); ring(at(30,262,2),15,1.6,W,(0,-.06,0)); ring(at(33.4,318,2),13.4,1.6,W,(0,-.06,0))
	helmet(112,308,1.55,20,.2)
	# balls in a tray, a cannon on its carriage
	n=0
	for row,c in enumerate((9,8,6,4,2)):
		for j in range(c):
			ball(at(56+(j-(c-1)/2)*10.6,358-row*8.8,30-row*3+(j%2)*2),5.6,I)
	beam(at(2,368,30),at(110,368,30),9,34,W2)
	g,_=model('cannon_01'); g.scale=(68,)*3; g.rotation_euler=(math.radians(14),0,math.radians(CANNON[0])); g.location=at(*CANNON[1:])
	done('arms')
CANNON=(62,226,372,60)

for name in ARGS:
	for t in (bpy.data.meshes,bpy.data.materials,bpy.data.images,bpy.data.lights,bpy.data.cameras,bpy.data.curves):
		for o in list(t):
			if not o.users: t.remove(o)
	globals()[name]()
