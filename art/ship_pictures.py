# One of the ten ships of the game on our own sea, for the small pictures in their frame. The view, the light and which way it sails are those of the original's picture.
#   blender -b --factory-startup -P art/ship_pictures.py -- <work folder> <percent> <kind> [kind ...]
# First art/ship_skies.py. The sky is put behind the ship afterwards (menu_wood.py ... ships), so that its stars and clouds stay sharp.
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from menu_blender import *; import json
S=json.load(open(D+'maps/skies.json')); PERCENT=int(ARGS.pop(0))
# kind: light, the bow (1 right, -1 left), part of the picture's width that it fills, crosses on the sails, flag (-1: only a pennant)
K={'warship':('night2',1,.90,True,-1),'hooker':('day2',1,.37,False,-1),'pinnace':('storm',1,.86,False,-1),'galleon':('day',1,.78,False,-1),'fluyt':('storm2',-1,.66,False,-1),'pink':('day2',-1,.33,False,-1),'batship':('evening',-1,.86,False,-1),'brig':('dusk',1,.56,False,-1),'frigate':('night',-1,.70,False,-1),'wargal':('dusk2',-1,.86,False,-1)}
LAMP={'day':(5.2,.95),'stor':(2.6,1.15),'even':(2.6,1.3),'dusk':(2.6,1.3),'nigh':(2.7,1.9)} # strength of sun or moon, and of the sky
WAVES={'day':(9,.55,1.0),'stor':(16,1.5,1.15),'even':(12,1.0,1.1),'dusk':(9,.6,1.),'nigh':(10,.8,1.05)}
def scene(kind):
	light,bow,wide,cross,flag=K[kind]; q=S[light]; key=light[:4] if light[:3]!='day' else 'day'; start(1280,910,56,PERCENT); sc.render.film_transparent=True; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='16'
	g,ms=ship(kind,cross,flag); bpy.context.view_layer.update()
	P=np.concatenate([np.array([o.matrix_world@v.co for v in o.data.vertices]) for o in ms]); L=P[:,1].max()-P[:,1].min(); mid=(P[:,1].max()+P[:,1].min())/2; low=P[np.abs(P[:,2])<max(.6,L*.012)]; print(kind,'long %.1f high %.1f deep %.1f'%(L,P[:,2].max(),P[:,2].min()))
	# which way it goes: to the side and a little away
	turn=math.radians(-90+12) if bow>0 else math.radians(90-12); fov=42
	span=(P@np.array([[math.cos(turn),math.sin(turn)],[-math.sin(turn),math.cos(turn)],[0,0]]))[:,0]; w=span.max()-span.min(); dist=w/wide/2/math.tan(math.radians(fov/2));
	dist=max(dist,(P[:,2].max()+.8-3)*3.3)
	heel=math.radians(3.5 if key!='stor' else 6)*-bow; g.rotation_mode='XYZ'; g.rotation_euler=(math.radians(1.2),heel*.7,turn); c0=(span.max()+span.min())/2; g.location=(-c0,dist,-.1)
	eye=max(2.6,dist*.055); cam=look((0,0,eye),(0,100,eye),18/math.tan(math.radians(fov/2))); cam.data.sensor_width=36; cam.data.shift_y=-(.5-.585)*910/1280;
	# the sea: a square of real waves, and a flat rest up to the horizon
	wind,scale,chop=WAVES[key]; size=70; bpy.ops.mesh.primitive_plane_add(location=(0,0,0)); sea=bpy.context.object; m=sea.modifiers.new('o','OCEAN'); m.geometry_mode='GENERATE'; m.resolution=m.viewport_resolution=17; m.spatial_size=size; m.size=1; m.repeat_x=5; m.repeat_y=6; m.wind_velocity=wind; m.wave_scale=scale*min(1.3,max(.55,L/45)); m.choppiness=chop; m.wave_alignment=.35; m.wave_direction=math.radians(200 if bow>0 else 340); m.time=3.3; m.random_seed=2; m.wave_scale_min=.02
	sea.location=(-2.5*size+0,-size*.4,0); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(sea.evaluated_get(dg)); bpy.data.objects.remove(sea); sea=bpy.data.objects.new('sea',me); sc.collection.objects.link(sea); me.shade_smooth()
	n=len(me.vertices); a=np.empty(n*3,np.float32); me.vertices.foreach_get('co',a); a=a.reshape(-1,3);
	cx,cy=a[:,0].min(),a[:,1].min(); a[:,0]+=-(a[:,0].max()+cx)/2; a[:,1]+=-cy-size*.35; end=a[:,1].max(); a[:,2]*=1-np.clip((a[:,1]-end+160)/150,0,1)
	me.vertices.foreach_set('co',a.ravel()); print('sea',n,'waves %.2f..%.2f'%(a[:,2].min(),a[:,2].max()),'to',end)
	# foam: along the hull, two waves from the bow, and the wake; in the ship's own measures
	X=a[:,0]-g.location.x; Y=a[:,1]-g.location.y; x=X*math.cos(turn)+Y*math.sin(turn); y=-X*math.sin(turn)+Y*math.cos(turn); B=np.linspace(low[:,1].min(),low[:,1].max(),40); H=np.array([np.abs(low[np.abs(low[:,1]-b)<L/40][:,0]).max() if (np.abs(low[:,1]-b)<L/40).any() else 0 for b in B]); half=np.interp(y,B,H); d=np.abs(x)-half; bowy,stern=B[-1],B[0]
	side=np.where((y>stern)&(y<bowy),np.exp(-np.maximum(d,0)/(L*.013))*(.55+.5*np.clip((y-stern)/(bowy-stern),0,1)**2),0)
	ahead=np.exp(-np.hypot(x,np.maximum(y-bowy,0))/(L*.018))*(y>=bowy); back=bowy-y; arm=np.exp(-((np.abs(x)-back*.20-L*.01)/(L*.010+back*.035))**2)*np.exp(-back/(L*.42))*(back>0)*.85
	wake=np.exp(-(x/(H.max()*.75+np.maximum(stern-y,0)*.10))**2)*np.exp(-np.maximum(stern-y,0)/(L*1.1))*(y<=stern)*.8; foam=np.clip(np.maximum.reduce([side,ahead,arm,wake]),0,1)
	a[:,2]+=foam*L*.006; me.vertices.foreach_set('co',a.ravel()); at=me.color_attributes.new('foam','FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.stack([foam]*3+[np.ones(n)],-1).astype(np.float32).ravel()); me.update()
	bpy.ops.mesh.primitive_plane_add(size=1,location=(0,end+9000,-.02)); rest=bpy.context.object; rest.scale=(24000,18000,1)
	m=mat('sea',linear(q['mid']),.06); N=m.node_tree.nodes; T=m.node_tree.links; b=N['Principled BSDF']; b.inputs['IOR'].default_value=1.33
	ge=N.new('ShaderNodeNewGeometry'); se=N.new('ShaderNodeSeparateXYZ'); T.new(ge.outputs['Position'],se.inputs[0])
	hi=N.new('ShaderNodeMapRange'); T.new(se.outputs[2],hi.inputs[0]); hi.inputs[1].default_value=-.5*scale; hi.inputs[2].default_value=1.1*scale; body=N.new('ShaderNodeMix'); body.data_type='RGBA'; T.new(hi.outputs[0],body.inputs[0]); body.inputs[6].default_value=(*linear(q['deep']),1); body.inputs[7].default_value=(*linear([(u+v)/2 for u,v in zip(q['mid'],q['shallow'])]),1)
	at=N.new('ShaderNodeVertexColor'); at.layer_name='foam'; tx=N.new('ShaderNodeTexCoord'); no=N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=55/L; no.inputs['Detail'].default_value=8; no.inputs['Roughness'].default_value=.68; T.new(tx.outputs['Object'],no.inputs['Vector'])
	f1=N.new('ShaderNodeMath'); f1.operation='MULTIPLY_ADD'; T.new(at.outputs[0],f1.inputs[0]); f1.inputs[1].default_value=1.05; f2=N.new('ShaderNodeMath'); f2.operation='MULTIPLY_ADD'; T.new(no.outputs[0],f2.inputs[0]); f2.inputs[1].default_value=2.2; f2.inputs[2].default_value=-1.62; T.new(f2.outputs[0],f1.inputs[2]); ra=N.new('ShaderNodeMapRange'); T.new(f1.outputs[0],ra.inputs[0]); ra.inputs[1].default_value=0; ra.inputs[2].default_value=.42; has=N.new('ShaderNodeMath'); has.operation='MULTIPLY'; T.new(ra.outputs[0],has.inputs[0]); gt=N.new('ShaderNodeMapRange'); T.new(at.outputs[0],gt.inputs[0]); gt.inputs[1].default_value=.02; gt.inputs[2].default_value=.2; T.new(gt.outputs[0],has.inputs[1])
	white=N.new('ShaderNodeMix'); white.data_type='RGBA'; T.new(has.outputs[0],white.inputs[0]); T.new(body.outputs[2],white.inputs[6]); white.inputs[7].default_value=(.80,.84,.86,1); T.new(white.outputs[2],b.inputs['Base Color'])
	ro=N.new('ShaderNodeMapRange'); T.new(has.outputs[0],ro.inputs[0]); ro.inputs[3].default_value=.07; ro.inputs[4].default_value=.8; T.new(ro.outputs[0],b.inputs['Roughness'])
	wv=N.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value=1.4; wv.inputs['Detail'].default_value=6; wv.inputs['Roughness'].default_value=.6; mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.55,1.3,1); T.new(ge.outputs['Position'],mp.inputs[0]); T.new(mp.outputs[0],wv.inputs['Vector']); bu=N.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.16*scale**.5; bu.inputs['Strength'].default_value=.55; T.new(wv.outputs[0],bu.inputs['Height']); T.new(bu.outputs[0],b.inputs['Normal'])
	cd=N.new('ShaderNodeCameraData'); fa=N.new('ShaderNodeMapRange'); fa.interpolation_type='SMOOTHSTEP'; T.new(cd.outputs['View Distance'],fa.inputs[0]); fa.inputs[1].default_value=dist*1.6; fa.inputs[2].default_value=2600; fa.inputs[4].default_value=.80; em=N.new('ShaderNodeEmission'); em.inputs[0].default_value=(*linear([.62*u+.38*v for u,v in zip(q['far_colour'],q['mid'])]),1); mi=N.new('ShaderNodeMixShader'); T.new(fa.outputs[0],mi.inputs[0]); T.new(b.outputs[0],mi.inputs[1]); T.new(em.outputs[0],mi.inputs[2]); T.new(mi.outputs[0],N['Material Output'].inputs[0])
	me.materials.clear(); me.materials.append(m); rest.data.materials.append(m)
	po,sk=LAMP[key]; to=[-.45,-.80,.62]
	if key in ('dusk','even'): to=[-.6,-.85,.40] # after sunset: what is left of the light, from behind us
	if key=='nigh': to=[-.50,-.75,.55]
	if key=='stor': to=[-.4,-.75,.65]
	col={'day':(1,.95,.86),'stor':(.80,.93,1),'even':(.62,.78,1),'dusk':(1,.66,.66),'nigh':(.62,.76,1)}[key]; sun(to,po,col,.03 if key in('day','nigh') else .4); sky(sk,(1,1,1),D+f'maps/pano_{light}.png')
	out(f'ship_{kind}')
for k in ARGS:
	for t in (bpy.data.meshes,bpy.data.materials,bpy.data.images,bpy.data.lights,bpy.data.cameras):
		for o in list(t):
			if not o.users: t.remove(o)
	scene(k)
