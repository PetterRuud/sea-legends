# Simple models of the decks of the ten classes of ships, on green: an image generator (Tripo) painted over them to make the pictures in art/deck, from which deck.py makes
# game/data/deck. So the paintings have the ports where the game's guns point, the horizon where the game has it, and the shapes and colours of the ship's own hull
# (game/data/ships). The frigate's were painted first, over its hull itself, and are not here.
# usage: blender -b -P deck_guides.py -- <out folder> <class ...>   -> <class>_<side, bow or stern>.png
# The stern is LIFT units higher than in the game: otherwise the painter moves it up by itself. The pictures in art/deck are moved back, by 356 of 1536 rows.
# Each was painted whole first, and then broken over that painting.
# One stands at (0,0) and looks along y, the deck is at z 0; metres. A point (x,y,z) is at 2000+1111*x/y, 899+1111*(eye-z)/y of the painting, which is 4000 wide; a window of
# 16:9 shows 518 to 3481 of it, and it ends at 1668.
import bpy, bmesh, sys, math, os, numpy as np
from mathutils import Vector
# The colours: planks, wall (from below: height, colour), cap, frame, post, gild; c_<name> in a view: another one there. plan: the line of the rail, half of it. crest: half width and
# height of a raised middle of the taffrail. finials: x, size, gilded. lamps: x, size, height of the taffrail under it. yard: whether a sail hangs under the bowsprit, as in ships.py.
BROWN=(.20,.105,.05); OAK=(.50,.24,.11); DARK=(.105,.06,.035); GOLD=(.72,.42,.06); SEA=(.03,.25,.27); IRON=(.05,.05,.055); RUST=(.42,.17,.065); ORANGE=(.50,.215,.065); GREEN=(.018,.16,.045); BLUE=(.025,.065,.30)
SHIPS=dict(
 batship=dict(planks=(.40,.31,.235), wall=[(.30,(.15,.085,.05)),(9,SEA)], cap=GOLD, frame=(.16,.085,.045), post=(.15,.085,.05), gild=GOLD,
  side=dict(eye=1.95,far=3.75,tall=.98,sheer=(.0035,.35),cap=.13,mould=[.30],shrouds=(-3.75,.60,6)),
  bow=dict(eye=2.68,plan=[(0,5.3),(.55,5.18),(1.06,4.85),(1.7,4.42),(2.29,3.9),(2.85,3.2),(3.3,2.4),(3.65,1.4),(3.9,0)],tall=.98,rise=.10,cap=.13,mould=[.30],ports=[],posts=[1.15,2.35],head='lion',shrouds=[3.1,2.66,2.25],sprit=.25),
  stern=dict(eye=2.65,far=5.0,half=3.45,near=3.95,top=(1.38,1.02),tall=.52,rail=('balusters',GOLD,1.08),cap=.16,mould=[.30],ports=[],posts=[.7,2.1],lamps=[(-2.75,1.0,1.02),(0,1.25,1.42),(2.75,1.0,1.02)])),
 pinnace=dict(planks=(.42,.25,.13), wall=[(9,(.17,.09,.05))], cap=(.27,.135,.065), frame=DARK, post=DARK, gild=(.50,.29,.09),
  side=dict(eye=1.9,far=3.6,tall=.92,sheer=(.006,-.6),cap=.11,mould=[.80],planks=(.36,.135,.08),shrouds=(-3.3,.54,5)),
  bow=dict(eye=2.55,plan=[(0,4.05),(1.0,4.02),(1.75,3.92),(2.15,3.7),(2.45,3.2),(2.75,2.4),(3.0,1.4),(3.15,0)],tall=.66,rise=.05,cap=.11,mould=[],ports=[],head='grating',shrouds=[2.75,2.4,2.05],sprit=.21),
  stern=dict(eye=2.55,far=4.5,half=3.0,near=3.55,top=(1.12,.95),tall=.50,rail=('bars',DARK,1.0),cap=.13,mould=[],ports=[],back=(.26,.075,.045),lamps=[(-1.7,.95,1.0)])),
 warship=dict(planks=(.36,.28,.205), wall=[(.26,(.13,.085,.06)),(9,(.215,.15,.105))], cap=RUST, frame=(.12,.07,.045), post=(.14,.085,.055), gild=RUST,
  side=dict(eye=1.95,far=3.72,tall=.98,sheer=(.004,.2),cap=.13,mould=[.26],shrouds=(-3.75,.60,6)),
  bow=dict(eye=2.68,plan=[(0,5.0),(.55,4.88),(1.06,4.58),(1.7,4.12),(2.29,3.55),(2.8,2.85),(3.2,2.1),(3.5,1.2),(3.7,0)],tall=.96,rise=.10,cap=.13,mould=[.26],ports=[],posts=[1.2,2.35],head='figure',c_head=(RUST,),shrouds=[2.9,2.48,2.08],sprit=.25),
  stern=dict(eye=2.65,far=5.0,half=3.3,near=3.85,top=(1.20,1.02),tall=.50,rail=('lattice',RUST,1.06),cap=.15,mould=[.26],c_gild=GOLD,back=(.02,.03,.27),ports=[],posts=[1.1,2.2],finials=[(-3.32,1.15,1),(3.32,1.15,1)],lamps=[(-2.45,1.0,1.08),(0,1.25,1.22),(2.45,1.0,1.08)])),
 hooker=dict(planks=(.50,.33,.17), wall=[(9,(.42,.25,.115))], cap=(.48,.012,.018), frame=(.075,.06,.05), post=(.09,.07,.055), gild=(.42,.25,.115),
  side=dict(eye=1.85,far=3.5,tall=.90,sheer=(.005,-.3),cap=.11,mould=[],shrouds=(-2.95,.50,4)),
  bow=dict(eye=2.45,plan=[(0,3.60),(.8,3.48),(1.5,3.12),(2.05,2.55),(2.45,1.8),(2.7,.9),(2.8,0)],tall=.72,rise=.06,cap=.12,mould=[],ports=[],posts=[.8,1.75],head='stem',c_head=((.42,.24,.11),),yard=False,shrouds=[2.25,1.92,1.60],sprit=.15),
  stern=dict(eye=2.5,far=4.0,half=2.25,near=2.95,top=(.84,.82),tall=.76,rail=('solid',(.48,.012,.018),.8),cap=.13,mould=[],ports=[],posts=[1.0],lamps=[(0,.95,.83)])),
 galleon=dict(planks=(.36,.20,.105), wall=[(9,(.215,.105,.05))], cap=(.33,.15,.065), frame=DARK, post=(.25,.12,.055), gild=(.33,.15,.065),
  side=dict(eye=1.95,far=3.7,tall=.99,sheer=(.0045,.9),cap=.13,mould=[.20,.84],shrouds=(-3.75,.58,6)),
  bow=dict(eye=2.65,plan=[(0,4.45),(1.5,4.44),(2.55,4.36),(2.95,4.1),(3.15,3.5),(3.3,2.4),(3.42,1.2),(3.5,0)],tall=.90,rise=.0,cap=.13,mould=[.20],ports=[],posts=[.62,1.55,2.45],head='',c_cap=(.21,.115,.06),shrouds=[2.75,2.35,1.95],sprit=.23),
  stern=dict(eye=2.65,far=4.8,half=2.95,near=3.65,top=(.96,.92),crest=(1.0,.52),tall=.80,rail=('solid',(.33,.15,.065),.85),cap=.14,mould=[],ports=[],posts=[.95,2.05],back=(.40,.175,.07),c_cap=(.42,.19,.08),lamps=[(0,1.12,1.49)])),
 fluyt=dict(planks=(.52,.32,.15), wall=[(9,(.36,.175,.08))], cap=GREEN, frame=(.17,.085,.04), post=(.26,.125,.055), gild=ORANGE,
  side=dict(eye=1.9,far=3.6,tall=.93,sheer=(.006,.2),cap=.12,mould=[.80],shrouds=(-3.35,.54,5)),
  bow=dict(eye=2.55,plan=[(0,4.10),(1.0,4.0),(1.8,3.68),(2.32,3.2),(2.7,2.4),(2.95,1.4),(3.1,0)],tall=.70,rise=.06,cap=.13,mould=[],ports=[],head='grating',c_head=(ORANGE,(.55,.27,.085)),posts=[1.0,2.0],shrouds=[2.65,2.3,1.95],sprit=.20),
  stern=dict(eye=2.55,far=4.5,half=2.6,near=3.3,top=(1.42,.78),tall=.48,rail=('bars',GREEN,.98),cap=.14,mould=[],ports=[],back=(.42,.19,.07),c_cap=ORANGE,c_side=GREEN,c_wall=[(9,(.02,.13,.04))],finials=[(0,1.2,1)],lamps=[(-1.3,.95,1.17)])),
 pink=dict(planks=(.30,.17,.09), wall=[(9,(.25,.12,.058))], cap=(.17,.09,.048), frame=DARK, post=(.13,.07,.04), gild=(.17,.09,.048),
  side=dict(eye=1.85,far=3.45,tall=.91,sheer=(.006,-.5),cap=.09,mould=[],ribs=[345,790,1135,1590,1912,2368,2700,3155,3500],shrouds=(-2.8,.46,4)),
  bow=dict(eye=2.45,plan=[(0,3.55),(.55,3.42),(1.1,3.06),(1.6,2.48),(1.95,1.8),(2.2,.9),(2.3,0)],tall=.74,rise=.08,cap=.10,mould=[],ports=[],posts=[.5,1.0,1.45,1.8],head='stem',c_head=((.27,.14,.07),),yard=False,shrouds=[2.15,1.85,1.55],sprit=.13),
  stern=dict(eye=2.45,far=3.9,half=1.6,near=2.4,top=(1.02,.70),tall=.70,rail=('solid',(.17,.09,.048),.75),cap=.12,mould=[],ports=[],posts=[],c_cap=(.23,.12,.06),lamps=[(-.52,.9,.99)])),
 brig=dict(planks=(.47,.30,.155), wall=[(9,(.37,.18,.078))], cap=(.09,.052,.038), frame=(.12,.065,.04), post=(.20,.10,.045), gild=(.20,.10,.045),
  side=dict(eye=1.9,far=3.55,tall=.91,sheer=(.0055,.6),cap=.11,mould=[.18],shrouds=(-3.2,.52,5)),
  bow=dict(eye=2.55,plan=[(0,4.15),(.75,4.02),(1.45,3.68),(2.0,3.15),(2.45,2.4),(2.75,1.4),(2.9,0)],tall=.74,rise=.07,cap=.12,mould=[],ports=[],posts=[.9,1.75],head='scroll',c_head=((.33,.14,.065),),shrouds=[2.55,2.2,1.85],sprit=.18),
  stern=dict(eye=2.55,far=4.3,half=2.2,near=3.0,top=(1.18,.80),tall=.74,rail=('solid',(.09,.052,.038),.8),cap=.14,mould=[],ports=[],posts=[],c_cap=(.21,.105,.05),lamps=[(-.8,.98,1.13)])),
 wargal=dict(planks=(.36,.205,.115), wall=[(.52,(.37,.18,.065)),(9,BLUE)], cap=(.045,.105,.40), frame=(.17,.08,.04), post=(.25,.12,.05), gild=RUST,
  side=dict(eye=1.95,far=3.7,tall=.99,sheer=(.004,-.4),cap=.13,mould=[.52],shrouds=(-3.7,.58,6)),
  bow=dict(eye=2.65,plan=[(0,4.55),(.9,4.45),(1.75,4.12),(2.4,3.62),(2.85,2.9),(3.2,2.0),(3.4,1.1),(3.55,0)],tall=.88,rise=.08,cap=.13,mould=[.46],c_wall=[(.46,(.37,.18,.065)),(9,BLUE)],ports=[],posts=[1.05,2.2],head='platform',c_head=(RUST,(.30,.21,.15)),shrouds=[2.85,2.45,2.05],sprit=.23),
  stern=dict(eye=2.65,far=4.9,half=3.15,near=3.75,top=(1.30,.98),tall=.86,rail=('solid',(.045,.105,.40),.9),cap=.15,mould=[],ports=[],posts=[.95,2.05],back=BLUE,c_wall=[(9,BLUE)],c_cap=RUST,c_side=(.045,.105,.40),finials=[(-3.17,1.1,0),(0,1.35,1),(3.17,1.1,0)],lamps=[(-2.1,1.08,1.16),(2.1,1.08,1.16)])),
)
OUT,*NAMES=sys.argv[sys.argv.index('--')+1:]; OUT=os.path.abspath(OUT)+'/'; QUICK='QUICK' in os.environ; W,H=(1152,648) if QUICK else (2752,1548); U=W/1152; F=320/1152*4000; HOR=259/1152*4000; LIFT=150
def material(n,c,rough=.95):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; return m
shades=lambda n,c:[material(f'{n}{i}',tuple(min(1,v*k) for v in c)) for i,k in enumerate((1,.88,1.1,.95))]
def put(me,m): me.materials.append(m); o=bpy.data.objects.new('o',me); bpy.context.scene.collection.objects.link(o); return o
def box(at,size,m,rot=(0,0,0),round_=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at,rotation=rot); o=bpy.context.object; o.scale=size; o.data.materials.append(m)
    if round_: bpy.ops.object.transform_apply(location=False,rotation=False); b=o.modifiers.new('b','BEVEL'); b.width=round_; b.segments=3
    return o
def ball(at,size,m): bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=16,radius=1,location=at); o=bpy.context.object; o.scale=size; o.data.materials.append(m); [setattr(f,'use_smooth',True) for f in o.data.polygons]; return o
def line(points,r,m,radii=None):
    c=bpy.data.curves.new('l','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=4; s=c.splines.new('POLY'); s.points.add(len(points)-1)
    for k,(q,p) in enumerate(zip(s.points,points)): q.co=(*p,1); q.radius=radii[k] if radii else 1
    o=bpy.data.objects.new('l',c); c.materials.append(m); bpy.context.scene.collection.objects.link(o)
def smooth(P,n=14):   # Catmull-Rom through the points
    P=[2*np.array(P[0],float)-P[1]]+[np.array(p,float) for p in P]+[2*np.array(P[-1],float)-P[-2]]; out=[]
    for a,b,c,d in zip(P,P[1:],P[2:],P[3:]):
        for t in np.arange(n)/n: out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return out+[P[-2]]
class Path:
    """A wall seen from inside, from left to right. at(s): point, direction, outward; s in metres from its left end."""
    def __init__(p,pts): p.P=np.array(pts,float); d=np.hypot(*np.diff(p.P,axis=0).T); p.S=np.concatenate([[0],np.cumsum(d)]); p.L=p.S[-1]
    def at(p,s):
        q=lambda s:np.array([np.interp(s,p.S,p.P[:,0]),np.interp(s,p.S,p.P[:,1])]); t=q(min(p.L,s+.06))-q(max(0,s-.06)); t/=max(1e-9,np.hypot(*t)); return q(s),t,np.array([-t[1],t[0]])
    def steps(p,d=.06): return np.linspace(0,p.L,max(2,int(p.L/d)))
    def near(p,x,y=None): q=p.steps(.01); k=[abs(p.at(s)[0][0]-x)+(abs(p.at(s)[0][1]-y) if y is not None else 0) for s in q]; return float(q[int(np.argmin(k))])
def sweep(path,shape,z,m,s0=0,s1=None,bevel=.02):
    """shape: corners (outwards, up) going around; z(s): height of the deck or top there"""
    S=[s for s in path.steps() if s>=s0 and (s1 is None or s<=s1)]; v=[]; f=[]; n=len(shape)
    for k,s in enumerate(S):
        q,t,o=path.at(s); v+=[(q[0]+o[0]*a,q[1]+o[1]*a,z(s)+b) for a,b in shape]
        if k: f+=[(n*k+i,n*k+(i+1)%n,n*k-n+(i+1)%n,n*k-n+i) for i in range(n)]
    f+=[tuple(range(n)),tuple(range(len(v)-n,len(v)))]; me=bpy.data.meshes.new('s'); me.from_pydata(v,[],f); o=put(me,m); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    if bevel: b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=3; b.limit_method='ANGLE'
    return o
rect=lambda a,b,c,d:[(a,c),(b,c),(b,d),(a,d)]
def planked(path,deck,top,layers,holes,h=.235):
    """The inner face of a wall: boards along it, dark seams between them, open where the ports are. holes: (s0,s1,z0,z1)"""
    mats=[(up,shades('w',c)) for up,c in layers]; seam=material('seam',(.05,.03,.02)); S=path.steps(.05); V={}
    for a,b in zip(S,S[1:]):
        m=(a+b)/2; end=top(m); k=0
        while k*h<end:
            for z0,z1,dark in ((k*h,(k+1)*h-.013,0),((k+1)*h-.013,(k+1)*h,1)):
                z1=min(z1,end)
                if z1<=z0: continue
                mt=seam if dark else next(q for up,q in mats if (z0+z1)/2<up)[k*3%4]; parts=[(z0,z1)]
                for s0,s1,y0,y1 in holes:
                    if s0<m<s1: parts=[p for u,v in parts for p in ((u,min(v,y0)),(max(u,y1),v)) if p[1]-p[0]>.002]
                for u,v in parts:
                    vs,fs=V.setdefault(mt.name,([],[])); i=len(vs); p,q=path.at(a)[0],path.at(b)[0]; d0,d1=deck(a),deck(b); vs+=[(*p,d0+u),(*q,d1+u),(*q,d1+v),(*p,d0+v)]; fs.append((i,i+1,i+2,i+3))
            k+=1
    for n,(vs,fs) in V.items(): me=bpy.data.meshes.new('w'); me.from_pydata(vs,[],fs); put(me,bpy.data.materials[n])
def port(path,s,half,z0,z1,frame,deep=.26):
    q,t,o=path.at(s); r=math.atan2(t[1],t[0]); at=lambda a,u,z:(q[0]+t[0]*a+o[0]*u,q[1]+t[1]*a+o[1]*u,z); m=(z0+z1)/2; f=.05; g=.10
    for k in (-1,1):
        box(at(k*(half+f/2),deep/2-.03,m),(f,deep,z1-z0+2*f),frame,(0,0,r)); box(at(0,deep/2-.03,m+k*((z1-z0)/2+f/2)),(half*2+2*f,deep,f),frame,(0,0,r))
        box(at(k*(half+g/2),-.045,m),(g,.09,z1-z0+2*g),frame,(0,0,r),.012); box(at(0,-.05,m+k*((z1-z0)/2+g/2)),(half*2+2*g,.10,g),frame,(0,0,r),.012)
def post(path,s,z0,z1,m,w=.17,d=.13): q,t,o=path.at(s); box((q[0]-o[0]*d/2,q[1]-o[1]*d/2,(z0+z1)/2),(w,d,z1-z0),m,(0,0,math.atan2(t[1],t[0])),.015)
def floor(cells,m,seam):
    V={}
    for q,k in cells: vs,fs=V.setdefault(k,([],[])); i=len(vs); vs+=q; fs.append((i,i+1,i+2,i+3))
    for k,(vs,fs) in V.items(): me=bpy.data.meshes.new('f'); me.from_pydata(vs,[],fs); put(me,seam if k<0 else m[k])
def deadeye(p,d,r,face,m): o=ball(p,(r,r,r*.45),m); o.rotation_euler=Vector(face).to_track_quat('Z','Y').to_euler()
def shrouds(feet,top,face,hemp,block,th=.03,r=.115,step=.40,first=1.25,rows=26):
    feet=[Vector(q) for q in feet]; top=Vector(top)
    for q in feet:
        d=(top-q).normalized(); a=d.cross(Vector(face)).normalized(); line([q+d*1.02,top],th,hemp); deadeye(q+d*.12,d,r,face,block); deadeye(q+d*.98,d,r,face,block); [line([q+d*.14+a*r*.55*j,q+d*.98+a*r*.55*j],.013,hemp) for j in (-1,0,1)]
    L=(top-feet[0]).length
    for k in range(rows):
        t=(first+step*k)/L; A=[q.lerp(top,t) for q in feet]
        if t>.9: break
        line([a.lerp(b,u)-Vector((0,0,.05*4*u*(1-u)*(a-b).length)) for a,b in zip(A,A[1:]) for u in (0,.2,.4,.6,.8)]+[A[-1]],.012,hemp)
def build(v):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; c=C[v]; own=lambda n:c.get('c_'+n,C[n]); E=c['eye']; out=dict(ports=[],lamps=[])
    planks=shades('plank',c.get('planks',C['planks'])); seam=material('dark',(.09,.05,.03)); capm=material('cap',own('cap')); frame=material('frame',C['frame']); postm=material('post',own('post')); gild=material('gild',own('gild'),.5); gold=material('gold',GOLD,.5)
    hemp=material('hemp',(.27,.18,.095)); block=material('block',(.13,.07,.035),.8); spar=material('spar',(.33,.19,.09)); canvas=material('canvas',(.72,.65,.52)); iron=material('iron',IRON,.7); glass=material('glass',(.62,.55,.42),.4)
    px=lambda x,y,z:(round(2000+F*x/y),round(HOR+F*(E-z)/y))
    layers=[(q[0],q[1]) for q in own('wall')]
    if v=='side':
        D=c['far']; k,x0=c['sheer']; path=Path([(-14,D),(14,D)]); X=lambda s:s-14; deck=lambda s:k*(X(s)-x0)**2-k*x0*x0; T=c['tall']; holes=[]
        for x in (2140,1362,2928,562,3728):   # the game's muzzles; the light in each port is centred there, from 1222 to 1372 of the painting
            deep=.2; q=(x-2000)/F*D; far=q*(1-D/(D+deep)); half=.325+abs(far)/2; lo,hi=E-(1372-HOR)/F*(D+deep),E-(1222-HOR)/F*D; m=q+far/2; port(path,m+14,half,lo,hi,frame,deep+.03); holes.append((m+14-half-.02,m+14+half+.02,lo-deck(m+14)-.02,hi-deck(m+14)+.02)); out['ports'].append((x,1297)); print('PORT',x,'above the deck %.2f %.2f'%(lo-deck(m+14),hi-deck(m+14)))
        planked(path,deck,lambda s:T,layers,holes)
        for x in (173,962,1751,2534,3328,*c.get('ribs',[])): post(path,(x-2000)/F*D+14,deck((x-2000)/F*D+14)-.02,deck((x-2000)/F*D+14)+T,postm)
        h=c['cap']; sweep(path,rect(-.16,.42,T,T+h),deck,capm,bevel=.025); sweep(path,rect(-.09,0,T-.09,T),deck,capm,bevel=.015)
        for z in c['mould']:   # not across the ports
            cut=sorted((h[0]-.09,h[1]+.09) for h in holes if h[2]-.12<z<h[3]+.12); at=0
            for a_,b_ in cut+[(28,28)]: sweep(path,rect(-.035,0,z-.03,z+.03),deck,gild,at,a_,bevel=.012); at=b_
        cells=[]; w=.24
        for j in range(20):
            for a in np.arange(-13,13,.5):
                for y0,y1,n,up in ((D-j*w-w+.014,D-j*w,(j*7+3)%4,0),(D-j*w-w,D-j*w-w+.014,-1,0)): cells.append(([(a,y0,deck(a+14)+up),(a+.5,y0,deck(a+14.5)+up),(a+.5,y1,deck(a+14.5)+up),(a,y1,deck(a+14)+up)],n))
        floor(cells,planks,seam); x,step,n=c['shrouds']; feet=[(x+step*i,D+.12,deck(x+step*i+14)+T+h) for i in range(n)]; shrouds(feet,(x+step*(n-1)*.28,D-1.1,14.5),(0,-1,0),hemp,block)
        line_at=lambda s:deck(s)+T+h
    if v=='bow':
        half=smooth(c['plan']); pts=[(-x,y) for x,y in half[::-1]]+[tuple(q) for q in half[1:]]; path=Path(pts); D=c['plan'][0][1]; wide=lambda y:float(np.interp(y,[q[1] for q in half[::-1]],[q[0] for q in half[::-1]])) if y<D else 0
        deck=lambda s:c['rise']*max(0,path.at(s)[0][1]/D)**2; T=c['tall']; h=c['cap']; holes=[]
        for x,a,b,z in c['ports']:
            for g in (-1,1): s_=path.near(g*x,None) if False else min((abs(path.at(q)[0][0]-g*x)+(9 if path.at(q)[0][1]<1 else 0),q) for q in path.steps(.02))[1]; q=path.at(s_)[0]; d=deck(s_); port(path,s_,a,d+z-b,d+z+b,frame); holes.append((s_-a-.02,s_+a+.02,z-b-.02,z+b+.02)); out['ports'].append(px(q[0],q[1],d+z))
        planked(path,deck,lambda s:T,layers,holes); sweep(path,rect(-.09,.50,T,T+h),deck,capm,bevel=.03); sweep(path,rect(-.10,0,T-.10,T-.01),deck,capm,bevel=.02)
        for z in c['mould']: sweep(path,rect(-.035,0,z-.03,z+.03),deck,gild,bevel=.012)
        free=c.get('posts',[1.1,1.95])
        for x in free:
            for g in (-1,1): s_=min((abs(path.at(q)[0][0]-g*x)+(9 if path.at(q)[0][1]<1 else 0),q) for q in path.steps(.02))[1]; post(path,s_,deck(s_),deck(s_)+T,postm)
        cells=[]; w=.24
        for j in range(-20,20):
            for y in np.arange(-.2,D,.12):
                for u0,u1,n,up in ((j*w,j*w+w-.014,(j*7+3)%4,0),(j*w+w-.014,j*w+w,-1,0)):
                    r0,r1=wide(max(0,y))+.02,wide(max(0,y+.12))+.02
                    if min(abs(u0),abs(u1))>max(r0,r1): continue
                    z=lambda y:c['rise']*max(0,y/D)**2+up; cells.append(([(max(-r0,min(r0,u0)),y,z(y)),(max(-r0,min(r0,u1)),y,z(y)),(max(-r1,min(r1,u1)),y+.12,z(y+.12)),(max(-r1,min(r1,u0)),y+.12,z(y+.12))],n))
        floor(cells,planks,seam); rail=lambda y:c['rise']*max(0,y/D)**2+T+h
        for g in (-1,1): shrouds([(g*(wide(y)+.16),y,rail(y)) for y in c['shrouds']],(g*.7,-.9,13.2),(g*.35,1,0),hemp,block,.026,.092,.31,1.0)
        r=c['sprit']; foot,tip=Vector((0,D-1.6,.10)),Vector((0,D+11.3,8.9)); line([foot.lerp(tip,-.06),foot.lerp(tip,.5)],r,spar); line([foot.lerp(tip,.42)+Vector((0,0,.22)),tip],r*.55,spar)
        for t in (.17,.21,.31,.46): bpy.ops.mesh.primitive_cylinder_add(radius=r+.02,depth=.09,location=foot.lerp(tip,t),rotation=(tip-foot).to_track_quat('Z','Y').to_euler()); bpy.context.object.data.materials.append(iron)
        yard=c.get('yard',True)
        if not yard:
            for g in (-1,1): y=c['shrouds'][0]+.12; line([foot.lerp(tip,.97),(g*(wide(y)+.1),y,rail(y))],.022,hemp)
        q=foot.lerp(tip,.435)+Vector((0,.1,-.28)); q=q if yard else Vector((0,-50,-50)); line([q+Vector((-3.6,0,0)),q+Vector((3.6,0,0))],.10,spar); line([q+Vector((x,-.05,-.20-.06*abs(math.sin(x*2.3)))) for x in np.linspace(-3.3,3.3,60)],.15,canvas)
        for x in np.arange(-3,3.01,.75): line([q+Vector((x,-.24,-.40)),q+Vector((x,-.24,.10))],.02,hemp)
        y=c['shrouds'][0]+.12
        for g in (-1,1) if yard else (): line([q+Vector((g*3.5,0,0)),foot.lerp(tip,.88)],.022,hemp); line([q+Vector((g*3.5,0,0)),(g*(wide(y)+.1),y,rail(y))],.022,hemp)
        if c['head']=='lion':   # gilded rails that meet at a lion
            for g in (-1,1):
                for z in (0,-.55): line(smooth([(g*1.75,D-.1,T+.02+z),(g*1.35,D+1.5,T-.05+z),(g*.75,D+3.6,T+.22+z*.8),(g*.12,D+5.6,T+.85+z*.4)]),.10,gild)
            ball((0,D+5.7,T+.80),(.80,.4,.62),gild); ball((0,D+5.9,T+1.45),(.55,.35,.45),gild)
        if c['head']=='stem':   # the top of the stem, just outside the rail and beside the bowsprit's foot
            box((0,D+.50,T+.10),(.30,.34,.62),material('stem',c['c_head'][0]),(0,0,0),.04)
        if c['head']=='scroll':
            m=material('stem',c['c_head'][0]); line(smooth([(0,D+.35,T-.3),(0,D+1.2,T-.05),(0,D+1.9,T+.45),(0,D+2.0,T+.95)]),.20,m); ball((0,D+1.95,T+1.05),(.34,.26,.34),m)
            for g in (-1,1): line(smooth([(g*.95,D-.02,T+.02),(g*.55,D+.9,T-.02),(g*.12,D+1.8,T+.30)]),.07,m)
        if c['head']=='figure':   # heavy rails that run together at a figurehead
            m=material('stem',c['c_head'][0])
            for g in (-1,1):
                for z in (0,-.6): line(smooth([(g*1.75,D-.1,T-.02+z),(g*1.30,D+1.6,T-.08+z),(g*.70,D+3.6,T+.15+z*.8),(g*.14,D+5.4,T+.75+z*.4)]),.15,m)
            line([(0,D+.4,T-.35),(0,D+5.4,T+.45)],.17,m); ball((0,D+5.5,T+.75),(.62,.4,.55),m); ball((0,D+5.7,T+1.45),(.46,.35,.62),m)
        if c['head']=='platform':   # a pointed deck between two heavy rails
            m=material('stem',c['c_head'][0]); tip_=Vector((0,D+5.2,T+.42)); A=[Vector((g*2.05,D+.35,T-.12)) for g in (-1,1)]
            me=bpy.data.meshes.new('p'); me.from_pydata([*[a-Vector((0,0,.10)) for a in A],tip_-Vector((0,0,.10))],[],[(0,1,2)]); put(me,material('low',c['c_head'][1]))
            for a in A: line([a,a.lerp(tip_,.5),tip_],.17,m)
            line([a.lerp(tip_,.06) for a in A],.10,m); ball(tip_,(.20,.20,.20),m)
        if c['head']=='grating':
            h0,h1=[material('head%d'%i,q) for i,q in enumerate(c['c_head'])] if 'c_head' in c else (gild,postm)
            a,b=Vector((0,D+.45,T-.10)),Vector((0,D+6.0,T+.62)); side=lambda t,g:Vector((g*(1.95*(1-t)**.8+.10),a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t**1.5))
            for g in (-1,1): line([side(t,g) for t in np.linspace(0,1,30)],.10,h0); line([side(t,g)+Vector((g*.05,0,.10*(1-t)+.10)) for t in np.linspace(0,.92,30)],.05,spar)
            for t in np.linspace(.02,.92,17): line([side(t,-1),side(t,1)],.055,h1)
            line([Vector((0,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t**1.5+.06)) for t in np.linspace(0,1,20)],.11,h0); line([b,b+Vector((0,.15,.95))],.12,h0); ball(b+Vector((0,.15,1.15)),(.27,.27,.36),gold)
    if v=='stern':
        D=c['far']; w=c['half']; n=c['near']; hi,lo=c['top']; T=c['tall']; h=c['cap']; back=Path([(-w,D),(w,D)]); up=lambda s:lo+(hi-lo)*max(0,1-((s-w)/w)**2)**.85+c.get('crest',(0,0))[1]*(abs(s-w)<c.get('crest',(0,0))[0]); holes=[]; zero=lambda s:0
        for x,a,b,z in c['ports']:
            for g in (-1,1): port(back,g*x+w,a,z-b,z+b,frame); holes.append((g*x+w-a-.02,g*x+w+a+.02,z-b-.02,z+b+.02)); out['ports'].append(px(g*x,D,z))
        planked(back,zero,up,[(9,c['back'])] if 'back' in c else layers,holes); parts=[(0,2*w)] if 'crest' not in c else [(0,w-c['crest'][0]),(w-c['crest'][0]+.01,w+c['crest'][0]-.01),(w+c['crest'][0],2*w)]
        for a_,b_ in parts: sweep(back,rect(-.14,.30,-.03,h),lambda s:up(min(max(s,a_+.03),b_-.03)),capm,a_,b_,bevel=.03)
        if 'crest' in c:
            for g in (-1,1): x=g*c['crest'][0]; z=up(w+x*1.1); box((x,D+.05,(z+up(w)+h)/2),(.20,.34,up(w)+h-z+.10),capm,(0,0,0),.03)
        for x,k,which in c.get('finials',[]):
            z=up(min(max(x+w,.02),2*w-.02))+h; m=gold if which else capm; ball((x,D+.05,z+.05*k),(.13*k,.13*k,.07*k),m); ball((x,D+.05,z+.22*k),(.15*k,.15*k,.17*k),m)
        for x in c.get('posts',[]):
            for g in (-1,1): post(back,g*x+w,0,up(g*x+w),postm)
        for z in c['mould']: sweep(back,rect(-.035,0,z-.03,z+.03),zero,gild,bevel=.012)
        for g in (-1,1):
            P=smooth([(g*n,-.6),(g*(n*.62+w*.38),D*.45),(g*w,D)]); P=P if g<0 else P[::-1]; path=Path(P); planked(path,zero,lambda s:T,layers,[]); sweep(path,rect(-.09,.24,T,T+.09),zero,material('side',c['c_side']) if 'c_side' in c else capm,bevel=.02)
            kind,colour,top=c['rail']; m=material('rail',colour,.6)
            if kind!='solid': sweep(path,rect(-.06,.17,top-.10,top+.02),zero,m,bevel=.03)
            S=np.arange(.15,path.L,.30 if kind=='balusters' else .95)
            if kind=='lattice':
                for s_ in np.arange(.15,path.L-.3,.42):
                    for u,w_ in ((T+.09,top-.09),(top-.09,T+.09)): q0,t,o=path.at(s_); q1=path.at(s_+.42)[0]; line([(q0[0]+o[0]*.055,q0[1]+o[1]*.055,u),(q1[0]+o[0]*.055,q1[1]+o[1]*.055,w_)],.032,m)
                    ball((*(path.at(s_+.21)[0]+o*.03),(T+top)/2),(.05,.05,.05),gold)
                S=np.arange(.15,path.L,1.68)
            for s_ in S if kind!='solid' else ():
                q,t,o=path.at(s_); p=q+o*.055
                if kind=='balusters': z=np.linspace(T+.08,top-.09,9); line([(p[0],p[1],a) for a in z],.055,m,[1,.75,.9,1.25,1.3,1.0,.7,.8,1])
                else: box((p[0],p[1],(T+top)/2),(.13,.13,top-T),m,(0,0,math.atan2(t[1],t[0])),.015)
            if kind=='bars': sweep(path,rect(.02,.09,(T+.09+top-.1)/2-.03,(T+.09+top-.1)/2+.03),zero,m,bevel=.01)
            box((g*(w+.02),D-.05,(lo+.2)/2),(.24,.26,lo+.24),capm if kind in ('balusters','solid') else m,(0,0,0),.03)   # the corner
        cells=[]; q=.24; wide=lambda y:float(np.interp(y,[-.6,D*.45,D],[n,n*.62+w*.38,w]))
        for j in range(-20,20):
            for y in np.arange(-.2,D,.25):
                for u0,u1,k,z in ((j*q,j*q+q-.014,(j*7+3)%4,0),(j*q+q-.014,j*q+q,-1,0)):
                    r0,r1=wide(y)+.02,wide(y+.25)+.02
                    if min(abs(u0),abs(u1))<max(r0,r1): cells.append(([(max(-r0,min(r0,u0)),y,z),(max(-r0,min(r0,u1)),y,z),(max(-r1,min(r1,u1)),min(D,y+.25),z),(max(-r1,min(r1,u0)),min(D,y+.25),z)],k))
        floor(cells,planks,seam)
        for x,k,z in c['lamps']:   # x, size, height of the taffrail under it
            z+=h; y=D+.08; line([(x,y,z-.1),(x,y,z+.34*k)],.035*k,iron); b=z+.34*k; g=lambda r,z,n=6:[(x+r*math.sin(math.pi*2*i/n+math.pi/6),y-r*math.cos(math.pi*2*i/n+math.pi/6),z) for i in range(n+1)]
            r0,r1,t=.20*k,.30*k,.78*k; A,B=g(r0,b),g(r1,b+t); me=bpy.data.meshes.new('g'); me.from_pydata([*A[:6],*B[:6]],[],[(i,(i+1)%6,6+(i+1)%6,6+i) for i in range(6)]); put(me,glass)
            [line([a,q_],.022*k,iron) for a,q_ in zip(A,B)]; line(A,.03*k,iron); line(B,.03*k,iron); line([(x,y,b-.05*k),(x,y,b)],r0*1.05,iron)
            R_=g(.40*k,b+t); Q=g(.13*k,b+t+.26*k); me=bpy.data.meshes.new('r'); me.from_pydata([*R_[:6],*Q[:6]],[],[(i,(i+1)%6,6+(i+1)%6,6+i) for i in range(6)]+[tuple(range(6,12)),tuple(range(6))]); put(me,iron); ball((x,y,b+t+.30*k),(.10*k,.10*k,.09*k),iron)
            m=px(x,y,b+t/2); out['lamps'].append((m[0],m[1],round(F*(r0+r1)/2/y),round(F*t/2/y)))
    wd=bpy.data.worlds.new('w'); s.world=wd; wd.use_nodes=True; g=wd.node_tree.nodes['Background'].inputs; g[0].default_value=(.36,.50,.70,1); g[1].default_value=.9
    l=bpy.data.lights.new('sun','SUN'); l.energy=3.2; l.angle=.01; l.color=(1,.94,.84); o=bpy.data.objects.new('sun',l); o.rotation_euler=(math.radians(48),0,math.radians(20 if v=='side' else -32)); s.collection.objects.link(o)
    s.render.engine='CYCLES'; s.cycles.samples=12 if QUICK else 80; s.cycles.use_denoising=True
    try: p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices(); [setattr(d,'use',True) for d in p.devices]; s.cycles.device='GPU'
    except Exception as e: print('CPU',e)
    s.render.film_transparent=True; s.render.image_settings.color_mode='RGBA'; s.render.resolution_x=W; s.render.resolution_y=H; s.view_settings.view_transform='Standard'; s.view_settings.exposure=-.1
    k=bpy.data.cameras.new('c'); k.sensor_width=36; k.lens=36*320*U/W; k.clip_start=.05; k.shift_y=((259-(LIFT if v=='stern' else 0))*U-H/2)/W; o=bpy.data.objects.new('c',k); s.collection.objects.link(o); o.location=(0,0,E); o.rotation_euler=(math.pi/2,0,0); s.camera=o
    s.render.filepath=f'{OUT}{name}_{v}.png'; bpy.ops.render.render(write_still=True); print(name,v,'lanterns (middle, half width and height), for LAMPS in new_deck.gd',out['lamps'])
    i=bpy.data.images.load(s.render.filepath); p=np.empty(len(i.pixels),np.float32); i.pixels.foreach_get(p); p=p.reshape(-1,4); p[:,:3]=p[:,:3]*p[:,3:]+np.array((0,1,0))*(1-p[:,3:]); p[:,3]=1; i.pixels.foreach_set(p.ravel()); i.save()
for name in NAMES:
    C=SHIPS[name]
    for v in ('side','bow','stern'): build(v)
