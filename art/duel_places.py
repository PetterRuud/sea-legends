# Makes the places of a sword fight on land for "New graphics": game/data/duel/town.webp and jungle.webp, and the three walls that pass by in front of them, wall_1 to
# wall_3.webp. They are laid out like the original's pictures (457x160, 277x160, 320x160 and 287x160 pixels), with 4.5 pixels across and 5.4 down for each of those, as in
# game/data/deck. Town and jungle go on for 120 of the original's pixels at both sides, and the first wall for 40 at the left, for wide windows.
# 1. blender -b --factory-startup -P duel_places.py -- <folder with the textures> <out folder> <size, 1> <samples, 160> town jungle wall_1 wall_2 wall_3
# 2. uv run --with pillow python duel_places.py <out folder> ../game/data/duel
# Textures and plants of Poly Haven (CC0), each in a folder of its name: sandy_gravel, yellow_plaster, plastered_stone_wall, medieval_wood, dark_wood and rough_wood
# (Diffuse.jpg, Displacement.jpg, Rough.jpg), and fern_02 and anthurium_botany_01 (.blend with its textures).
import math, os, sys, time
if '--' not in sys.argv:
    from PIL import Image
    for n in ('town','jungle','wall_1','wall_2','wall_3'):
        if os.path.exists(sys.argv[1]+'/%s.png'%n): f=sys.argv[2]+'/%s.webp'%n; Image.open(sys.argv[1]+'/%s.png'%n).convert('RGBA').save(f,quality=84,method=6,alpha_quality=90); print(n,os.path.getsize(f)//1024,'KB')
    sys.exit()
import bpy, numpy as np
from mathutils import Vector, Matrix
A=sys.argv[sys.argv.index('--')+1:]; PH,OUT,SIZE,SAMPLES=A[0]+'/',A[1]+'/',float(A[2]),int(A[3]); SIDE=540  # what is added at both sides
def smooth(a,s): f=lambda n:np.exp(-2*(np.pi*np.fft.fftfreq(n)*s)**2); return np.real(np.fft.ifft2(np.fft.fft2(a)*f(a.shape[0])[:,None]*f(a.shape[1])[None]))
def link(o): bpy.context.scene.collection.objects.link(o); return o
def mat(name,build):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; n.nodes.clear(); out=n.nodes.new('ShaderNodeOutputMaterial'); N=Nodes(n); s=build(N); n.links.new(s,out.inputs['Surface']); return m
class Nodes:
    def __init__(s,t): s.t=t
    def add(s,kind,_out=0,_set=(),**k):
        n=s.t.nodes.new('ShaderNode'+kind)
        for a,b in _set: setattr(n,a,b)
        for a,v in k.items():
            try: i=n.inputs[int(a[1:])] if a[0]=='i' and a[1:].isdigit() else n.inputs[a.replace('_',' ')]
            except (KeyError,IndexError): print('NO INPUT',kind,a,[q.name for q in n.inputs]); continue
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,i)
            else: i.default_value=v
        return n.outputs[_out]
    def attr(s,name,out='Fac'): return s.add('Attribute',out,[('attribute_name',name)])
    def math(s,op,a,b=0.0,c=None):
        k=dict(i0=a,i1=b);
        if c is not None: k['i2']=c
        return s.add('Math',0,[('operation',op)],**k)
    def mix(s,f,a,b,mode='MIX'):
        n=s.t.nodes.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode; n.clamp_factor=True
        for i,v in((0,f),(6,a),(7,b)):
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v if i==0 else (*v[:3],1)
        return n.outputs[2]
    def ramp(s,f,lo,hi): return s.add('MapRange',0,[('interpolation_type','SMOOTHSTEP')],i0=f,i1=lo,i2=hi)
    def noise(s,v,scale,detail=4,rough=0.55,dist=0.0): return s.add('TexNoise',0,Vector=v,Scale=scale,Detail=detail,Roughness=rough,Distortion=dist)
    def bump(s,h,strength,dist,normal=None):
        k=dict(Height=h,Strength=strength,Distance=dist)
        if normal is not None: k['Normal']=normal
        return s.add('Bump',0,**k)
def c(r,g,b): return tuple((q/255/12.92 if q/255<=0.04045 else ((q/255+0.055)/1.055)**2.4) for q in(r,g,b))
LIGHTS=dict(front=dict(sun=((-0.35,-0.95,0.55),(1,0.94,0.82),5.0),top=(0.40,0.55,0.80),low=(0.85,0.92,0.98),ground=(0.45,0.42,0.28),sky=1.25),day=dict(sun=((-0.45,-0.75,0.75),(1,0.93,0.82),4.2),top=(0.30,0.48,0.85),low=(0.62,0.74,0.88),ground=(0.30,0.20,0.11),sky=0.95))
def light(sky):
    L=LIGHTS[sky]; w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; n=w.node_tree; n.nodes.clear(); N=Nodes(n); out=n.nodes.new('ShaderNodeOutputWorld'); g=N.t.nodes.new('ShaderNodeSeparateXYZ'); n.links.new(N.add('TexCoord',0),g.inputs[0]); z=g.outputs[2]; col=N.mix(N.ramp(z,0.0,0.55),L['low'],L['top']); col=N.mix(N.ramp(z,0.0,-0.12),col,L['ground']); n.links.new(N.add('Background',0,Color=col,Strength=L['sky']),out.inputs[0])
    d,cc,e=L['sun']; s=bpy.data.lights.new('sun','SUN'); s.energy=e; s.color=cc; s.angle=0.03; o=link(bpy.data.objects.new('sun',s)); o.matrix_world=Vector(d).to_track_quat('Z','Y').to_matrix().to_4x4()
EYE,HOR,FOC=0.95,650,2016.0
def at(px,py,d,cx=1028): return ((px-cx)*d/FOC, d, EYE+(HOR-py)*d/FOC)  # what is seen at a pixel, so many metres away
def pbr(name,folder,size,tint=(1,1,1),bump=0.5,dist=0.02,rough=None,rot=0,vary=0.25,sat=1.0,second=None,ext='Diffuse.jpg'):
    def b(N):
        v=N.add('Mapping',0,Vector=N.add('TexCoord',3),Rotation=(0,rot,0),Scale=(1/size,)*3)
        def tex(f,col):
            i=bpy.data.images.load(PH+folder+'/'+f,check_existing=True); i.colorspace_settings.name='sRGB' if col else 'Non-Color'; n=N.t.nodes.new('ShaderNodeTexImage'); n.image=i; n.projection='BOX'; n.projection_blend=0.3; N.t.links.new(v,n.inputs[0]); return n.outputs[0]
        c0=N.mix(1.0,tex(ext,True),tint,'MULTIPLY'); c0=N.add('HueSaturation',0,Color=c0,Saturation=sat); n=N.noise(N.add('TexCoord',3),0.6,5,0.6); c0=N.mix(N.math('MULTIPLY',N.ramp(n,0.35,0.75),vary),c0,(0.10,0.08,0.06))
        if second: c0=N.mix(N.ramp(N.noise(N.add('TexCoord',3),1.1,6,0.65),0.50,0.62),c0,second)
        r=tex('Rough.jpg',False) if rough is None else rough; return N.add('BsdfPrincipled',0,Base_Color=c0,Roughness=r,Specular_IOR_Level=0.3,Normal=N.bump(tex('Displacement.jpg',False),bump,dist))
    return mat(name,b)
def mesh(name,v,f,m,smooth=False,attr=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,p)) for p in v],[],f); me.materials.append(m); me.polygons.foreach_set('use_smooth',[smooth]*len(f))
    if attr is not None: a=me.attributes.new('tone','FLOAT','FACE'); a.data.foreach_set('value',np.asarray(attr,np.float32))
    me.validate(); me.update(); return link(bpy.data.objects.new(name,me))
BOXF=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
class Place:
    """things put down in a corner of the world with a turn: x to the right, y away, z up"""
    def __init__(s,o,turn=0): s.M=Matrix.Translation(Vector(o))@Matrix.Rotation(turn,4,'Z')
    def p(s,*q): return s.M@Vector(q)
    def box(s,x,y,z,m,bevel=0.015,tilt=None):
        c=[Vector((x[i],y[j],z[k])) for k in(0,1) for i,j in((0,0),(1,0),(1,1),(0,1))]
        if tilt: c=[tilt@q for q in c]
        o=mesh('box',[s.M@q for q in c],BOXF,m);
        if bevel: b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=2
        return o
    def poly(s,pts,m,thick_=0): o=mesh('poly',[s.p(*q) for q in pts],[tuple(range(len(pts)))],m); return o
    def beam(s,a,b,w,m,h=None):
        a,b=s.p(*a),s.p(*b); d=b-a; q=d.to_track_quat('X','Z').to_matrix().to_4x4(); h=h or w; L=d.length; c=[Vector((x,y,z)) for z in(-h/2,h/2) for x,y in((0,-w/2),(L,-w/2),(L,w/2),(0,w/2))]; o=mesh('beam',[a+q@k for k in c],BOXF,m); k=o.modifiers.new('b','BEVEL'); k.width=min(w,h)*0.12; k.segments=2; return o
    def tiles(s,a,b,c_,m,rows=None,cols=None,seed=0):
        """a roof of clay tiles: from the eave's corner a along the eave to b, and up to c_"""
        g=np.random.default_rng(seed); a,b,c_=[np.array(s.p(*q)) for q in(a,b,c_)]; u,v=b-a,c_-a; Lu,Lv=np.linalg.norm(u),np.linalg.norm(v); u,v=u/Lu,v/Lv; n=np.cross(u,v); n*=np.sign(n[2]); W_,L_=0.19,0.34; nu,nv=int(Lu/W_)+1,int(Lv/(L_*0.8))+1; V,Fc,tone=[],[],[]
        for layer in(0,1):
            for i in range(nu+layer):
                for j in range(nv):
                    x=(i+(0.5 if layer==0 else 0))*Lu/nu; y=j*Lv/nv; r=W_*0.56*(1+0.05*g.standard_normal()); t=g.random()*0.6+0.2*(layer); k=len(V); tw=0.03*g.standard_normal()
                    for e,(yy,rr,lift) in enumerate(((y-0.04+0.02*g.standard_normal(),r,0.030),(y+L_,r*0.80,0.0))):
                        for q in range(7):
                            an=math.pi*q/6; cz=math.sin(an)*rr*0.62*(1 if layer else -0.8)+(0.02 if layer else 0.03)+lift; V.append(a+u*(x+math.cos(an)*rr*(0.95 if layer else 1)+tw*e)+v*yy+n*cz)
                    for q in range(6): Fc.append((k+q,k+q+1,k+8+q,k+7+q)); tone.append(t)
        o=mesh('tiles',V,Fc,m,True,tone); z=o.modifiers.new('t','SOLIDIFY'); z.thickness=0.014; mesh('under',[a-n*0.03,b-n*0.03,b+(c_-a)-n*0.03,c_-n*0.03],[(0,1,2,3)],m,attr=[0.1]); return o
def tilemat(lo=c(120,38,24),hi=c(206,84,50)):
    def b(N): t=N.attr('tone'); r=N.add('TexCoord',3); q=N.mix(t,lo,hi); q=N.mix(N.math('MULTIPLY',N.ramp(N.noise(r,2.5,5,0.65),0.45,0.72),0.55),q,c(84,58,40)); return N.add('BsdfPrincipled',0,Base_Color=q,Roughness=0.85,Specular_IOR_Level=0.2,Normal=N.bump(N.noise(r,60,4),0.4,0.006))
    return mat('tile',b)
def leafmat(name,cols,gloss=0.42,trans=0.35):
    def b(N):
        t=N.attr('tone'); r=N.add('TexCoord',3); q=N.mix(t,cols[0],cols[1]); q=N.mix(N.math('MULTIPLY',N.ramp(N.noise(r,3,3),0.4,0.7),0.4),q,cols[2]); p=N.add('BsdfPrincipled',0,Base_Color=q,Roughness=gloss,Specular_IOR_Level=0.4); tr=N.t.nodes.new('ShaderNodeBsdfTranslucent'); N.t.links.new(N.mix(1.0,q,(1.5,1.7,0.6),'MULTIPLY'),tr.inputs[0]); m=N.t.nodes.new('ShaderNodeMixShader'); m.inputs[0].default_value=trans; N.t.links.new(p,m.inputs[1]); N.t.links.new(tr.outputs[0],m.inputs[2]); return m.outputs[0]
    return mat(name,b)
class Leaves:
    """many blades in one mesh"""
    def __init__(s,seed): s.V,s.F,s.t,s.g=[],[],[],np.random.default_rng(seed)
    def blade(s,o,d,L,w,droop,fold=0.35,n=8,tone=None,tip=0.0,twist=0.0):
        g=s.g; d=np.array(d,float); d/=np.linalg.norm(d); p=np.array(o,float); side=np.cross(d,(0,0,1)); side/=np.linalg.norm(side)+1e-9; tone=g.random() if tone is None else tone; k=len(s.V); a=g.random()*0.5
        for i in range(n+1):
            t=i/n; ww=w*(math.sin(math.pi*min(1,(0.12+0.88*t)**0.75))**0.9+tip*0); up=np.cross(side,d); up*=np.sign(up[2]+1e-9); s2=side*math.cos(twist*t)+up*math.sin(twist*t); s.V+= [p-s2*ww+up*ww*fold,p-up*0.0,p+s2*ww+up*ww*fold]; p=p+d*L/n; d=d+np.array([0,0,-droop/n*(0.5+1.5*t)]); d/=np.linalg.norm(d); side=np.cross(d,(0,0,1)); side/=np.linalg.norm(side)+1e-9
        for i in range(n):
            for j in(0,1): q=k+i*3+j; s.F.append((q,q+1,q+4,q+3)); s.t.append(tone)
        return p
    def frond(s,o,d,L,droop,leaf=0.45,n=26):
        """a leaf of a palm: a bent rib with narrow leaves at both sides"""
        g=s.g; d=np.array(d,float); d/=np.linalg.norm(d); p=np.array(o,float); tone=g.random()*0.7
        for i in range(n):
            t=i/n; side=np.cross(d,(0,0,1)); side/=np.linalg.norm(side)+1e-9; up=np.cross(side,d); up*=np.sign(up[2]+1e-9)
            if t>0.12:
                l=leaf*(math.sin(math.pi*(0.18+0.78*t))**0.7)
                for e in(-1,1): s.blade(p,side*e*0.9+d*0.75+up*0.25+0.12*g.standard_normal(3),l*(0.85+0.3*g.random()),0.014+0.01*(L/3),0.9+0.5*g.random(),0.5,4,min(1,max(0,tone+0.25*g.standard_normal())))
            q=p+d*L/n; s.blade(p,d,L/n*1.05,0.012*(1.2-t),0,0,1,0.9); p=q; d=d+np.array([0,0,-droop/n*(0.4+1.6*t)]); d/=np.linalg.norm(d)
    def done(s,m,name='leaves'): return mesh(name,s.V,s.F,m,True,s.t)
def scatter(blend,spots,seed=0,scale=1.0,pick=None):
    """plants of Poly Haven (CC0) at many places"""
    g=np.random.default_rng(seed)
    with bpy.data.libraries.load(PH+'%s/%s.blend'%(blend,blend)) as (a,b): b.objects=[o for o in a.objects if pick is None or any(q in o for q in pick)]
    obs=[o for o in b.objects if o is not None and o.type=='MESH']; print(blend,[(o.name,[round(x,2) for x in o.dimensions],len(o.data.vertices)) for o in obs][:8])
    for x,y,z,s in spots:
        o=obs[g.integers(len(obs))]; q=bpy.data.objects.new('p',o.data); link(q); q.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(g.random()*6.28,4,'Z')@Matrix.Rotation(0.15*g.standard_normal(),4,'X')@Matrix.Scale(s*scale*(0.8+0.4*g.random()),4)
def ground(m,x=130,y0=1.5,y1=160,amp=0.04,seed=1):
    X=np.linspace(-x,x,260); Y=y0+(y1-y0)*np.linspace(0,1,260)**2.6; g=np.random.default_rng(seed); H=smooth(g.standard_normal((260,260)),4); H=H/H.std()*amp; v=[(a,b,H[j,i]*min(1,b/8)) for j,b in enumerate(Y) for i,a in enumerate(X)]; f=[(j*260+i,j*260+i+1,j*260+261+i,j*260+260+i) for j in range(259) for i in range(259)]; return mesh('ground',v,f,m,True)
def town():
    sand=pbr('sand','sandy_gravel',3.0,(1.42,0.98,0.60),0.6,0.03,0.95,vary=0.12); ground(sand)
    cream=pbr('cream','yellow_plaster',3.2,(1.15,1.05,0.86),0.4,0.02,0.9,second=c(196,160,112)); white=pbr('white','yellow_plaster',4.0,(1.75,1.85,2.25),0.4,0.02,0.9,vary=0.10,sat=0.45,second=c(186,172,150)); ochre=pbr('ochre','yellow_plaster',3.0,(0.95,0.62,0.42),0.6,0.03,0.95,second=c(150,96,66)); wine=pbr('wine','medieval_wood',1.6,(1.1,0.42,0.30),0.6,0.01,0.6); dark=pbr('dark','dark_wood',1.2,(0.55,0.25,0.18),0.5,0.01,0.6); tl=tilemat(); hole=mat('hole',lambda N:N.add('BsdfPrincipled',0,Base_Color=(0.012,0.009,0.008,1),Roughness=0.9)); stone=pbr('stone','plastered_stone_wall',2.2,(1.2,1.1,0.95),0.6,0.03,0.9)
    # the big house with the long balcony; its narrow side to the left
    x,y,_=at(228*4.5,713,27); H=Place((x,27,0),math.radians(17)); W_,D_,E=6.6,6.0,5.3; H.box((0,W_),(0,D_),(0,E),cream,0.05); H.poly([(0,0,E),(0,D_,E),(0,D_/2,E+1.55)],cream); H.poly([(W_,0,E),(W_,D_,E),(W_,D_/2,E+1.55)],cream)
    r=1.55/(D_/2); ov=0.75; H.tiles((-0.35,-ov,E-ov*r+0.10),(W_+0.35,-ov,E-ov*r+0.10),(-0.35,D_/2,E+1.55+0.10),tl,seed=1); H.tiles((W_+0.35,D_+ov,E-ov*r+0.10),(-0.35,D_+ov,E-ov*r+0.10),(W_+0.35,D_/2,E+1.65),tl,seed=2)
    for i in range(12): X_=0.15+i*(W_-0.3)/11; H.beam((X_,0.1,E-0.12),(X_,-ov+0.05,E-ov*r-0.02),0.13,wine,0.17)
    bz0,bz1,bd=2.45,4.65,1.0
    H.box((0.5,W_-0.35),(-bd,0),(bz0-0.14,bz0),wine); H.box((0.5,W_-0.35),(-bd,0),(bz1,bz1+0.10),wine)
    for i in range(27): X_=0.5+i*(W_-0.85)/26; H.box((X_-0.03,X_+0.03),(-bd-0.03,-bd+0.03),(bz0,bz1),wine,0.008)
    for z in(bz0+0.08,bz0+0.95,bz0+1.02,bz1-0.35): H.box((0.5,W_-0.35),(-bd-0.045,-bd+0.045),(z-0.04,z+0.04),wine,0.01)
    H.box((0.55,W_-0.4),(-bd+0.06,-bd+0.09),(bz0,bz0+0.95),dark,0); H.box((0.55,W_-0.4),(-0.4,-0.35),(bz0,bz1),hole,0)
    for i in range(8): X_=0.7+i*(W_-1.25)/7; H.beam((X_,0.05,bz0-0.75),(X_,-bd+0.05,bz0-0.10),0.15,wine,0.20)
    H.box((W_-1.55,W_-0.65),(-0.03,0.2),(0,2.0),hole,0); H.box((W_-1.68,W_-0.52),(-0.05,0.0),(2.0,2.16),wine);
    for X_ in(W_-1.68,W_-0.65): H.box((X_,X_+0.13),(-0.05,0.0),(0,2.1),wine)
    H.box((-0.03,0.2),(D_/2-0.28,D_/2+0.28),(3.9,4.75),hole,0); H.box((-0.08,0.0),(D_/2-0.40,D_/2+0.40),(3.78,3.90),stone); H.box((-0.03,0.2),(1.2,1.6),(1.7,2.4),hole,0); H.box((-0.03,0.2),(4.3,4.7),(1.7,2.4),hole,0)
    # the second house, a little back, with an open balcony
    G=Place(H.p(W_,0.9,0),math.radians(24)); w2,d2,e2=5.2,5.5,4.5; G.box((0,w2),(0,d2),(0,e2),cream,0.05); r2=1.2/(d2/2); G.tiles((0.0,-1.0,e2-r2+0.1),(w2+0.35,-1.0,e2-r2+0.1),(0.0,d2/2,e2+1.3),tl,seed=3); G.poly([(w2,0,e2),(w2,d2,e2),(w2,d2/2,e2+1.2)],cream)
    G.box((0,w2),(-0.95,0),(2.25,2.38),wine); G.box((0,w2),(-0.97,-0.88),(3.20,3.28),wine); G.box((0,w2),(-0.97,-0.88),(e2-0.55,e2-0.42),wine)
    for i in range(6): X_=0.06+i*(w2-0.12)/5; G.box((X_-0.06,X_+0.06),(-0.98,-0.86),(0,e2-0.45),wine)
    for i in range(30): X_=0.1+i*(w2-0.2)/29; G.box((X_-0.022,X_+0.022),(-0.95,-0.90),(2.38,3.22),wine,0.006)
    for a,b in((0.7,1.6),(3.2,4.1)): G.box((a,b),(-0.03,0.2),(0,2.0),hole,0); G.box((a,b),(-0.03,0.2),(2.4,4.0),hole,0)
    # small white house and the white wall at the right
    q=at(384*4.5,713,44); S=Place((q[0],44,0),math.radians(-24)); S.box((0,4.2),(0,6),(0,3.3),white,0.05); S.poly([(0,0,3.3),(4.2,0,3.3),(2.1,0,5.0)],white); S.poly([(0,6,3.3),(4.2,6,3.3),(2.1,6,5.0)],white); S.tiles((4.55,-0.3,3.12),(4.55,6.3,3.12),(2.1,-0.3,5.12),tl,seed=4); S.tiles((-0.35,6.3,3.12),(-0.35,-0.3,3.12),(2.1,6.3,5.12),tl,seed=5); S.box((1.5,2.6),(-0.03,0.2),(0,2.0),dark,0); S.box((1.8,2.4),(-0.03,0.2),(3.3,4.0),hole,0)
    q=at(418*4.5,713,36); A_=Place((q[0],36,0),math.radians(-4)); A_.box((0,14),(0,0.5),(0,2.0),white,0.06); A_.box((-0.05,14),(-0.06,0.56),(2.0,2.14),white,0.04); A_.box((1.6,2.5),(-0.03,0.2),(0,1.65),dark,0)
    # the church: tower, nave and the wall with the gate
    q=at(108*4.5,713,42); C_=Place((q[0]-1.9,42,0),math.radians(20)); C_.box((0,3.6),(0,3.6),(0,7.0),white,0.05); C_.box((-0.18,3.78),(-0.18,3.78),(7.0,7.25),stone,0.05); C_.box((0.12,3.48),(0.12,3.48),(7.25,10.2),white,0.05); C_.box((-0.1,3.7),(-0.1,3.7),(10.2,10.45),stone,0.05)
    for a,b in((0.55,1.45),(2.15,3.05)):
        C_.box((a,b),(0.10,0.4),(7.9,9.4),hole,0); C_.box((0.10,0.4),(a,b),(7.9,9.4),hole,0); C_.box((a-0.12,b+0.12),(0.02,0.14),(7.72,7.88),stone,0.02); C_.box((0.02,0.14),(a-0.12,b+0.12),(7.72,7.88),stone,0.02)
    for i in range(4):
        P4=Place(C_.p(1.8,1.8,0),math.radians(20)+i*math.pi/2); P4.poly([(-1.95,-1.95,10.45),(1.95,-1.95,10.45),(0,0,12.6)],tl)
    C_.box((1.755,1.845),(1.755,1.845),(12.4,13.9),dark,0.01); C_.box((1.42,2.18),(1.76,1.84),(13.25,13.36),dark,0.01)
    q=at(-6,713,38); N_=Place((q[0]-3.5,38,0),math.radians(12)); wn=9.2; N_.box((0,wn),(0,11),(0,3.9),white,0.05); N_.poly([(0,0,3.9),(wn,0,3.9),(wn/2,0,6.9)],white); N_.tiles((wn+0.3,-0.35,3.80),(wn+0.3,11,3.80),(wn/2,-0.35,7.05),tl,seed=6); N_.tiles((-0.3,11,3.80),(-0.3,-0.35,3.80),(wn/2,11,7.05),tl,seed=7); N_.box((wn/2+0.9,wn/2+1.7),(-0.03,0.2),(3.9,5.1),hole,0)
    q=at(47*4.5,713,29); B_=Place((q[0],29,0),math.radians(3)); gw=3.7
    for a in(0.0,gw-0.72): B_.box((a,a+0.72),(0,0.9),(0,2.55),white,0.05); B_.box((a-0.08,a+0.80),(-0.08,0.98),(2.0,2.14),stone,0.03)
    V=[]; n=14
    for i in range(n+1): an=math.pi*i/n; V+=[(gw/2-math.cos(an)*(gw/2-0.72),0.0,2.1+math.sin(an)*0.75),(gw/2-math.cos(an)*(gw/2),0.0,2.4+math.sin(an)*1.15)]
    V2=[(a,0.9,b) for a,_,b in V]; k=len(V); FC=[]
    for i in range(n): j=2*i; FC+=[(j,j+2,j+3,j+1),(k+j+1,k+j+3,k+j+2,k+j),(j,k+j,k+j+2,j+2),(j+1,j+3,k+j+3,k+j+1)]
    mesh('arch',[B_.p(*v) for v in V+V2],FC,white)
    for a in(0.36,gw-0.36): B_.box((a-0.16,a+0.16),(0.3,0.6),(2.55,2.95),stone,0.05)
    for a,b in((-9.5,0.0),(gw,gw+6.4)):
        B_.box((a,b),(0.2,0.65),(0,1.35),ochre,0.06); u=int((b-a)/0.95)
        for i in range(u): X_=a+(i+0.5)*(b-a)/u; V=[(X_+math.cos(math.pi*j/8)*0.42,yy,1.33+math.sin(math.pi*j/8)*0.34) for yy in(0.24,0.61) for j in range(9)]; mesh('cap',[B_.p(*v) for v in V],[(j,j+1,j+10,j+9) for j in range(8)]+[tuple(range(9)),tuple(range(17,8,-1))],ochre)
    # trees behind the wall and far away
    g=np.random.default_rng(3); green=leafmat('green',(c(30,62,22),c(76,112,44),c(48,84,30))); L=Leaves(4)
    for cx,d,R,n in((150,36,1.5,1700),(172,37,1.7,1900),(192,38,1.3,1300),(440,52,2.0,1700),(375,47,1.6,1100)):
        x,_,_=at(cx*4.5,650,d)
        for _ in range(n): v=g.standard_normal(3); v/=np.linalg.norm(v); rr=R*(0.62+0.42*g.random())*(1+0.18*math.sin(v[0]*5+cx)); L.blade((x+v[0]*rr*1.25,d+v[1]*rr,1.5+v[2]*rr*0.95),v*0.8+g.standard_normal(3)*0.6,0.30,0.07,0.8,0.3,3)
    for _ in range(3): x=at(362*4.5+g.random()*50,650,40)[0]; [L.blade((x,40,0.1),(math.cos(a),math.sin(a),1.5),2.2,0.13,1.0,0.3,7) for a in g.random(26)*6.28]
    # beyond the original's picture: the walls go on, with trees behind them
    B_.box((-26,-9.5),(0.2,0.65),(0,1.35),ochre,0.06)
    for i in range(17): X_=-9.98-i*0.95; V=[(X_+math.cos(math.pi*j/8)*0.42,yy,1.33+math.sin(math.pi*j/8)*0.34) for yy in(0.24,0.61) for j in range(9)]; mesh('cap',[B_.p(*v) for v in V],[(j,j+1,j+10,j+9) for j in range(8)]+[tuple(range(9)),tuple(range(17,8,-1))],ochre)
    A_.box((14,34),(0,0.5),(0,2.0),white,0.06); A_.box((14,34),(-0.06,0.56),(2.0,2.14),white,0.04)
    for cx,d,R,n in((-62,40,2.1,1900),(-84,43,1.8,1500),(-112,41,2.3,1900),(-138,42,1.9,1500),(-50,46,1.7,1200),(470,50,2.2,1700),(497,46,1.7,1400),(520,49,2.4,1900),(552,45,1.8,1500),(585,47,2.3,1700)):
        x,_,_=at(cx*4.5,650,d)
        for _ in range(n): v=g.standard_normal(3); v/=np.linalg.norm(v); rr=R*(0.62+0.42*g.random())*(1+0.18*math.sin(v[0]*5+cx)); L.blade((x+v[0]*rr*1.25,d+v[1]*rr,1.7+v[2]*rr*0.95),v*0.8+g.standard_normal(3)*0.6,0.30,0.07,0.8,0.3,3)
    L.done(green); weeds=Leaves(8)
    for _ in range(1500): x=g.uniform(-36,36); y=g.uniform(24,29.5); weeds.blade((x,y+0.3,0),(g.normal(),g.normal(),2),0.14,0.012,1.2,0.3,3)
    weeds.done(green)
def jungle():
    ground(pbr('floor','sandy_gravel',2.4,(0.30,0.38,0.18),0.7,0.04,0.95,vary=0.3)); g=np.random.default_rng(5); mid=leafmat('mid',(c(40,92,34),c(92,150,58),c(54,116,42))); lite=leafmat('lite',(c(74,132,54),c(146,186,92),c(104,154,66))); deep=leafmat('deep',(c(26,66,26),c(62,112,44),c(36,84,30)))
    # the outline of the original's jungle: a high dome at the left, a second one, then lower to the right
    top=lambda px:np.interp(px,[-640,-470,-300,-150,0,130,330,520,640,800,990,1130,1230,1330,1500,1700,1900,2060,2230,2400,2700],[330,250,215,300,290,200,150,90,170,300,235,120,230,250,250,310,330,350,290,270,340])
    A_=Leaves(1); B_=Leaves(2); C_=Leaves(3)
    for _ in range(9000):
        d=g.uniform(15,20); px=g.uniform(-120,2180); t=top(px)+30; py=t+(700-t)*g.random()**0.8; x,y,z=at(px,py,d); (C_).blade((x,y,max(0.05,z)),g.standard_normal(3)+np.array([0,-0.8,0.4]),0.75,0.11,1.0,0.3,4)
    for _ in range(1050):  # the higher, the farther: a slope that the sun reaches
        u=g.random()**0.85; px=g.uniform(-100,2160); t=top(px); py=t+35+(690-t-35)*(1-u); d=8.6+5.6*u+g.uniform(-0.5,0.5); x,_,z=at(px,py,d); L=(B_,A_,B_,C_)[g.integers(4)]; n=g.integers(7,13); a0=g.random()*6.28; R=g.uniform(0.75,1.45)*(0.75+0.35*u); wd=g.uniform(0.035,0.10)
        for i in range(n): a=a0+i*2.4; L.blade((x,d,max(0,z-0.45*R)),(math.cos(a)*0.9,math.sin(a)*0.9-0.35,g.uniform(0.6,1.9)),R*g.uniform(0.8,1.15),wd*R,g.uniform(0.9,1.9),0.35,9)
    for _ in range(34):  # leaves of bananas
        px=g.uniform(-60,1650); d=g.uniform(8.5,13); x,_,z=at(px,top(px)+g.uniform(40,220),d)
        for i in range(6): a=g.random()*6.28; A_.blade((x,d,max(0.2,z-0.8)),(math.cos(a)*0.7,math.sin(a)*0.7-0.2,1.6),g.uniform(1.2,1.7),0.135,g.uniform(1.0,1.9),0.25,12)
    for px,py,d,n in((1130,140,11,13),(540,130,13,14),(300,210,12,10),(1010,300,9.5,9)):  # palms
        x,_,z=at(px,py+110,d)
        for i in range(n): a=i*2.4; B_.frond((x,d,z),(math.cos(a),math.sin(a),g.uniform(0.5,1.7)),g.uniform(1.7,2.3),g.uniform(1.3,2.0),0.55)
    for _ in range(170):  # reeds at the right
        px=g.uniform(1330,2160); d=g.uniform(8.5,13); x,_,z=at(px,top(px)+g.uniform(0,170),d); [B_.blade((x+g.normal()*0.1,d,0),(g.normal()*0.22,g.normal()*0.22,1),max(0.8,z)*g.uniform(0.75,1.1),0.035,0.35,0.4,8) for _ in range(9)]
    for _ in range(2600): d=g.uniform(6.5,10.5); x=at(g.uniform(-100,2150),0,d)[0]; [A_.blade((x+g.normal()*0.05,d,0),(g.normal()*0.6,g.normal()*0.6,1),g.uniform(0.15,0.45),0.010,1.6,0.3,4) for _ in range(5)]
    # beyond the original's picture, and low plants everywhere at the foot
    for x0,x1 in((-660,-60),(2110,2700)):
        for _ in range(2300): d=g.uniform(15,20); px=g.uniform(x0,x1); t=top(px)+30; py=t+(700-t)*g.random()**0.8; x,y,z=at(px,py,d); C_.blade((x,y,max(0.05,z)),g.standard_normal(3)+np.array([0,-0.8,0.4]),0.75,0.11,1.0,0.3,4)
        for _ in range(270):
            u=g.random()**0.85; px=g.uniform(x0,x1); t=top(px); d=8.6+5.6*u+g.uniform(-0.5,0.5); x,_,z=at(px,t+35+(655-t)*(1-u),d); L=(B_,A_,B_,C_)[g.integers(4)]; a0=g.random()*6.28; R=g.uniform(0.75,1.45)*(0.75+0.35*u); wd=g.uniform(0.035,0.10)
            for i in range(g.integers(7,13)): a=a0+i*2.4; L.blade((x,d,max(0,z-0.45*R)),(math.cos(a)*0.9,math.sin(a)*0.9-0.35,g.uniform(0.6,1.9)),R*g.uniform(0.8,1.15),wd*R,g.uniform(0.9,1.9),0.35,9)
        for _ in range(9):
            px=g.uniform(x0,x1); d=g.uniform(8.5,13); x,_,z=at(px,top(px)+g.uniform(40,220),d)
            for i in range(6): a=g.random()*6.28; A_.blade((x,d,max(0.2,z-0.8)),(math.cos(a)*0.7,math.sin(a)*0.7-0.2,1.6),g.uniform(1.2,1.7),0.135,g.uniform(1.0,1.9),0.25,12)
    for _ in range(1500):
        px=g.uniform(-640,2700); d=g.uniform(8.0,11.0); x=at(px,0,d)[0]; a0=g.random()*6.28; L=(B_,C_)[g.integers(2)]
        for i in range(7): a=a0+i*2.4; L.blade((x,d,0),(math.cos(a)*0.9,math.sin(a)*0.9-0.3,g.uniform(0.6,1.6)),g.uniform(0.35,0.7),0.04,g.uniform(0.9,1.8),0.35,6)
    h=np.random.default_rng(6)
    for _ in range(1300):  # and farther back, so that no bare ground is seen between them
        d=h.uniform(11.0,16.0); x=at(h.uniform(-680,2740),0,d)[0]; a0=h.random()*6.28
        for i in range(8): a=a0+i*2.4; C_.blade((x,d,0),(math.cos(a)*0.8,math.sin(a)*0.8-0.3,h.uniform(0.8,1.8)),h.uniform(0.6,1.1),0.06,h.uniform(0.9,1.8),0.35,6)
    for _ in range(1500): d=g.uniform(6.5,10.5); x=at(g.uniform(-640,2700),0,d)[0]; [A_.blade((x+g.normal()*0.05,d,0),(g.normal()*0.6,g.normal()*0.6,1),g.uniform(0.15,0.45),0.010,1.6,0.3,4) for _ in range(5)]
    A_.done(lite,'l1'); B_.done(mid,'l2'); C_.done(deep,'l3'); sp=lambda n,d0,d1,s0,s1:[(at(g.uniform(-600,2660),0,d)[0],d,0.0,g.uniform(s0,s1)) for d in g.uniform(d0,d1,n)]
    scatter('fern_02',sp(86,7.0,9.5,1.0,1.8),1); scatter('anthurium_botany_01',sp(37,7.5,9.5,1.0,1.6),2)
def stones(N,t,s,mortar,dark=c(92,94,94),light_=c(178,174,162),brown=c(128,104,80),spots=c(48,58,68),moss=c(70,84,58),much=0.85):
    """round stones with spots, and what is between them (s = 0)"""
    r=N.add('TexCoord',3); base=N.mix(t,dark,light_); base=N.mix(N.math('MULTIPLY',N.ramp(N.noise(r,1.6,4),0.45,0.65),0.8),base,brown); base=N.mix(N.math('MULTIPLY',N.ramp(N.noise(r,38,5,0.7),0.46,0.62),much),base,spots); base=N.mix(N.math('MULTIPLY',N.ramp(N.noise(r,9,5,0.7),0.55,0.72),0.5),base,moss); q=N.mix(s,mortar,base); return N.add('BsdfPrincipled',0,Base_Color=q,Roughness=0.86,Specular_IOR_Level=0.3,Normal=N.bump(N.noise(r,120,5,0.7),0.6,0.006))
def relief(name,XX,ZZ,d,H,tone,stone,keep,m):
    """a wall with the heights H towards us"""
    NZ,NX=XX.shape; v=np.stack([XX,d-H,ZZ],-1).reshape(-1,3); ii=np.arange(NX*NZ).reshape(NZ,NX); f=np.stack([ii[:-1,:-1],ii[:-1,1:],ii[1:,1:],ii[1:,:-1]],-1).reshape(-1,4)[keep[:-1,:-1].ravel()]
    me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype=np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(f),bool)); me.update(); me.validate()
    for n,a in(('tone',tone),('stone',stone)): q=me.attributes.new(n,'FLOAT','POINT'); q.data.foreach_set('value',a.astype(np.float32).ravel())
    me.materials.append(m); return link(bpy.data.objects.new(name,me))
def laid(P_,XX,ZZ,g,power=2.6,wild=0.010):
    """stones at (x, z, width, height, tone, tilt): how high they are, which one it is, 0 to 1 where there is one"""
    best=np.full(XX.shape,9.0); sec=np.full(XX.shape,9.0); idx=np.zeros(XX.shape,int); wx=smooth(g.standard_normal(XX.shape),16); wx/=wx.std(); wz=smooth(g.standard_normal(XX.shape),16); wz/=wz.std(); qx,qz=XX+wx*wild,ZZ+wz*wild
    for i,(a,b,w,h,_,tl) in enumerate(P_):
        m=(np.abs(XX-a)<w)&(np.abs(ZZ-b)<h); u=(qx[m]-a)/w*2; v=(qz[m]-b)/h*2+u*tl; e=(np.abs(u)**power+np.abs(v)**power)**(1/power); bb,ss_=best[m],sec[m]; nw=e<bb; ss_=np.where(nw,bb,np.minimum(ss_,e)); idx[m]=np.where(nw,i,idx[m]); best[m]=np.where(nw,e,bb); sec[m]=ss_
    gap=np.clip((sec-best),0,1); inside=np.clip(1.06-best,0,1); r_=np.clip(np.minimum(inside*2.2,gap*2.6),0,1); return r_,np.array([p[4] for p in P_])[idx]
FAR=6.2  # metres to the walls
def field(x0,x1,cx,NX,NZ): X=np.linspace(at(x0,0,FAR,cx)[0],at(x1,0,FAR,cx)[0],NX); Z=np.linspace(-0.05,at(0,-14,FAR,cx)[2],NZ); return np.meshgrid(X,Z)
def rough_(g,shape,s): n=smooth(g.standard_normal(shape),s); return n/n.std()
def boulder(p,size,m,seed,turn=0.0):
    """a loose round stone"""
    g=np.random.default_rng(seed); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,radius=1); o=bpy.context.object; me=o.data; v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3).astype(float); ph=g.random((5,3))*6.28; k=g.standard_normal((5,3))*1.6; lump=1+0.05*sum(np.sin(v@k[i]+ph[i,0]) for i in range(5)); v=np.sign(v)*np.abs(v)**0.86*lump[:,None]; a=v*np.array(size); ca,sa=math.cos(turn),math.sin(turn); a=np.stack([a[:,0]*ca-a[:,2]*sa,a[:,1],a[:,0]*sa+a[:,2]*ca],-1)+np.array(p); me.vertices.foreach_set('co',a.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(m); me.update()
def red_wood(turn): return pbr('red%d'%turn,'dark_wood',1.1,(1.10,0.30,0.20),0.5,0.01,0.6,math.radians(turn))  # which way its grain runs, in degrees
def woods(): return pbr('beam','medieval_wood',1.3,(1.35,0.85,0.55),0.8,0.012,0.7),pbr('beam2','rough_wood',1.2,(1.15,0.62,0.42),0.8,0.012,0.7),red_wood(0)
def wall_1():
    """the side of a house: plaster between big brown stones, a small red door, and at the right a stair with its rail"""
    cx=803; o=180; q=lambda px,py,dd=FAR:at(px*2.25+o,py*2.25,dd,cx); XX,ZZ=field(-60,443*2.25+o+40,cx,1500,900); g=np.random.default_rng(11); u=1/2016.0*FAR*2.25  # of the original's half pixels, in metres
    P_=[]; st=lambda x0,x1,y0,y1:P_.append(((q((x0+x1)/2,0)[0]),q(0,(y0+y1)/2)[2],(x1-x0)*u,(y1-y0)*u,g.random(),g.normal()*0.05))
    for x0,x1,ys in((-86,-34,(-14,40,84,120,170,214,262,316,372,420)),(0,53,(-6,27,66,101,140,163,196,232,286,344,400)),(80,164,(-12,54,117,169,237)),(414,443,(-4,68,178,284,332,372,420))):
        for a,b in zip(ys,ys[1:]): st(x0+g.normal()*2,x1+g.normal()*2,a+1,b-1)
    for q_ in((228,360,5,80),(226,298,90,131),(310,388,92,143),(168,284,228,294),(136,190,293,334),(190,313,289,336),(137,346,334,400),(54,86,268,312),(112,136,280,318),(60,132,342,392)): st(*q_)
    r_,tone=laid(P_,XX,ZZ,g,3.4,0.008); st_=np.clip(r_*5,0,1); H=np.sqrt(1-(1-r_)**2)*0.10*(0.75+0.5*tone); n0,n1,n2=rough_(g,XX.shape,60),rough_(g,XX.shape,9),rough_(g,XX.shape,2.5); H+=(1-st_)*(n0*0.010+n1*0.0035+0.012)+n1*0.0075*st_+n2*0.0016*(0.3+st_)
    door=(XX>q(300,0)[0])&(XX<q(371,0)[0])&(ZZ>q(0,283)[2])&(ZZ<q(0,158)[2]); hole=(XX>q(89,0)[0])&(XX<q(112,0)[0])&(ZZ>q(0,341)[2])&(ZZ<q(0,266)[2]); H=np.where(door,-0.10,np.where(hole,-0.5,H)); lim=q(436,0)[0]+0.05*np.sin(ZZ[:,0]*8)+0.02*np.sin(ZZ[:,0]*21+1)
    def b(N):
        r=N.add('TexCoord',3); white=N.mix(N.ramp(N.noise(r,1.3,5,0.6),0.42,0.68),c(226,218,204),c(214,186,140)); white=N.mix(N.math('MULTIPLY',N.ramp(N.noise(r,5,6,0.7),0.5,0.75),0.5),white,c(166,152,138)); return stones(N,N.attr('tone'),N.attr('stone'),white,c(150,92,52),c(212,160,104),c(120,64,38),c(86,48,32),c(196,168,128),0.65)
    relief('house',XX,ZZ,FAR,H,tone,st_,XX<lim[:,None],mat('house',b)); pale,brown,red=woods(); P0=Place((0,0,0)); iron=mat('iron',lambda N:N.add('BsdfPrincipled',0,Base_Color=(0.02,0.018,0.018,1),Roughness=0.45,Metallic=0.8))
    for i in range(6): a=q(300+i*71/6+0.5,0)[0]; b_=q(300+(i+1)*71/6-0.5,0)[0]; P0.box((a,b_),(FAR+0.00+0.006*(i%2),FAR+0.06),(q(0,283)[2],q(0,158)[2]),red_wood(90),0.006)
    for y in(176,262): P0.box((q(302,0)[0],q(369,0)[0]),(FAR-0.012,FAR+0.01),(q(0,y+5)[2],q(0,y-5)[2]),red,0.006)
    a=q(359,221,FAR-0.03); bpy.ops.mesh.primitive_torus_add(location=a,rotation=(math.pi/2,0,0),major_radius=0.052,minor_radius=0.010); bpy.context.object.data.materials.append(iron); P0.box((a[0]-0.02,a[0]+0.02),(a[1]-0.005,a[1]+0.03),(a[2]+0.04,a[2]+0.075),iron,0.004)
    P0.box((q(80,0)[0],q(120,0)[0]),(FAR+0.45,FAR+0.5),(q(0,350)[2],q(0,255)[2]),mat('hole',lambda N:N.add('BsdfPrincipled',0,Base_Color=(0.012,0.009,0.008,1),Roughness=0.9)),0)
    # the stair, down to the right
    slope=red_wood(-50); s=lambda a,b_,w,m,h,dd:P0.beam((q(*a,dd)[0],dd,q(*a,dd)[2]),(q(*b_,dd)[0],dd,q(*b_,dd)[2]),w,m,h); near=FAR-0.55
    s((430,72),(575,247),0.10,slope,0.13,near); s((430,240),(590,412),0.09,slope,0.24,near); s((425,300),(575,470),0.06,slope,0.50,near+0.10); s((430,250),(590,422),0.09,slope,0.20,near+0.85)
    for x in(457,498,540,582): y0=72+(x-430)*175/145.0; y1=240+(x-430)*172/160.0; s((x,y0),(x,y1),0.075,brown,0.075,near)
    for i in range(9): x=446+i*17; y=258+i*18.3; a,b_=q(x-10,y,near),q(x+12,y,near); P0.box((a[0],b_[0]),(near,near+0.85),(a[2]-0.03,a[2]+0.02),brown,0.008)
def wall_2():
    """the wall of round stones with a post and a beam, close behind the two"""
    cx=720; d=FAR; g=np.random.default_rng(7); NX,NZ=1250,820; x0,x1=at(-60,0,d,cx)[0],at(1290,0,d,cx)[0]; z0,z1=-0.05,at(0,96,d,cx)[2]; X=np.linspace(x0,x1,NX); Z=np.linspace(z0,z1,NZ); XX,ZZ=np.meshgrid(X,Z)
    P_=[]; z=z0  # stones in loose rows
    while z<z1+0.2:
        h=g.uniform(0.17,0.29); x=x0-g.random()*0.3
        while x<x1+0.3: w=g.uniform(0.24,0.52); P_.append((x+w/2,z+h/2+g.normal()*0.025,w,h,g.random(),g.normal()*0.10)); x+=w
        z+=h
    r_,hs=laid(P_,XX,ZZ,g); H=np.sqrt(1-(1-r_)**2)*0.105; H*=0.75+0.5*hs; H+=(rough_(g,XX.shape,7)*0.0045+rough_(g,XX.shape,2)*0.0014)*(0.35+r_); st_=np.clip(r_*4,0,1)
    # both ends are ragged
    lim=at(1215,0,d,cx)[0]+0.10*np.sin(Z*9)+0.05*np.sin(Z*23+1); low=at(34,0,d,cx)[0]+0.05*np.sin(Z*8+2)+0.035*np.sin(Z*19); keep=(XX<lim[:,None])&(XX>low[:,None]); H=H-0.6*np.clip((low[:,None]+0.10-XX)/0.10,0,1)**2*0.5
    relief('stones',XX,ZZ,d,H,hs,st_,keep,mat('stones',lambda N:stones(N,N.attr('tone'),N.attr('stone'),c(112,104,92))))
    pale,red,_=woods(); P0=Place((0,0,0)); q=lambda px,py,dd=d:at(px,py,dd,cx)
    a,b_=q(56,104),q(520,20); P0.beam((a[0],d-0.05,a[2]),(b_[0],d-0.05,b_[2]),0.30,red,0.34)
    a,b_=q(640,48),q(1500,60); P0.beam((a[0],d-0.12,a[2]),(b_[0],d-0.12,b_[2]),0.36,pale,0.40)   # the long beam above
    a=q(455,100,5.6); P0.beam((a[0],5.62,a[2]-0.10),(a[0],5.62,a[2]+0.9),0.62,red,0.62)          # the thick end of a post that hangs down
    a=q(1195,0,5.9); P0.beam((a[0],5.95,-0.1),(a[0]-0.02,5.95,3.2),0.34,pale,0.34); a=q(1080,60,5.9); b_=q(1195,240,5.9); P0.beam((a[0],5.95,a[2]),(b_[0],5.95,b_[2]),0.20,pale,0.22)
def wall_3():
    """a heavy beam in three steps on two posts and a wall of planks, with stones at its foot"""
    cx=646; q=lambda px,py,dd=FAR:at(px*2.25,py*2.25,dd,cx); pale,brown,red=woods(); P0=Place((0,0,0)); g=np.random.default_rng(13); box=lambda x0,x1,y0,y1,d0,d1,m,b=0.012:P0.box((q(x0,0,d0)[0],q(x1,0,d0)[0]),(d0,d1),(q(0,y1,d0)[2],q(0,y0,d0)[2]),m,b)
    box(4,570,-60,33,5.45,6.5,brown,0.03); box(26,543,34,62,5.60,6.5,brown,0.03); box(50,498,63,98,5.75,6.5,brown,0.03)
    box(72,118,97,420,5.95,6.12,brown,0.02); upright=red_wood(90); box(156,180,97,420,6.00,6.14,upright,0.015)
    for y in(162,230): box(144,170,y-4,y+4,6.02,6.06,red,0.01)
    x=186.0
    for i in range(8): w=(443-186)/8.0+g.normal()*3; w=443-x if i==7 else w; box(x+0.6,x+w-0.6,96,420,6.02+g.random()*0.05,6.2,(brown,pale,brown,brown,pale,upright,brown,brown)[i],0.012); x+=w
    grey=mat('stones',lambda N:stones(N,N.math('MULTIPLY',N.add('ObjectInfo',4),1.0),1.0,c(112,104,92),c(118,120,120),c(178,176,168)));
    for i,(x,y,w,h) in enumerate(((165,382,30,14),(200,362,34,17),(226,340,33,15),(262,346,32,17),(290,366,30,19),(236,376,34,16),(312,384,26,14),(182,392,30,14),(366,378,16,11),(392,374,24,13),(424,378,28,12),(452,386,22,11),(262,392,34,14),(410,392,30,12))): a=q(x,y,5.86); u=5.86/2016.0*2.25; boulder((a[0],5.86+g.uniform(-0.05,0.08),a[2]),(w*u,0.13,h*u),grey,i,g.normal()*0.12)
if __name__=='__main__':
    WIDE_=dict(town=2056+2*SIDE,jungle=2056+2*SIDE,wall_1=1427,wall_2=1440,wall_3=1292)
    for job in A[4:]:
        t0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); globals()[job](); light('front' if job=='jungle' else 'day'); w=WIDE_[job]; cam=bpy.data.cameras.new('c'); o=link(bpy.data.objects.new('c',cam)); s=bpy.context.scene; s.camera=o; o.location=(0,0,EYE); o.rotation_euler=(math.pi/2,0,0); cam.sensor_fit='HORIZONTAL'; cam.angle=2*math.atan(w/2/FOC); cam.shift_y=-(432-HOR)/w; cam.clip_end=500
        s.render.resolution_x=round(w*SIZE); s.render.resolution_y=round(864*SIZE); print('built %.1f s'%(time.time()-t0),flush=True)
        s.render.engine='CYCLES'; q=bpy.context.preferences.addons['cycles'].preferences; q.compute_device_type='METAL'; q.get_devices(); [setattr(d,'use',True) for d in q.devices]; s.cycles.device='GPU'; s.cycles.samples=SAMPLES; s.cycles.use_denoising=True; s.cycles.max_bounces=6; s.cycles.transparent_max_bounces=12; s.render.film_transparent=True; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=0.35
        s.render.filepath=OUT+job+'.png'; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'; bpy.ops.render.render(write_still=True); print('done',job,'%.1f s'%(time.time()-t0),flush=True)
