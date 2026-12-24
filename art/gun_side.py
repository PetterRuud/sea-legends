# Makes game/data/deck/gun_aslant.webp, the guns at the sides, from the right half of art/deck/guns.jpg. That one was painted turned; those of the original
# stand square to the ship's side, like the one in the middle, and only lean because they are seen from there. So the painted gun is seen anew, from another
# place: each point of it goes where a simple model of the gun has it. The wheels and the ends of the axles are turned on their own, so they stay round.
# usage, in art, after deck.py: uv run --with numpy,scipy,opencv-python-headless,pillow python gun_side.py
import numpy as np, cv2
from PIL import Image
from scipy.interpolate import RBFInterpolator, LinearNDInterpolator, NearestNDInterpolator
ASIDE=2.1    # how far to its side we stand, in lengths between its axles: with this it leans as much as in the original
SIZE=408/953 # as the one in the middle, see deck.py
PAD=40; K=2  # room around it; made larger, then reduced

# The model, found by fitting it to both guns of the picture; x to the right, y forward, z up from the deck, 1 is from axle to axle.
CHEEK,CHEEK_IN,REAR,AXLE_END=.423,.3038,-.2647,.695                       # outer and inner side of the carriage, its rear, how far the axles reach
STEPS=[(-.2647,.5895),(.0164,.679),(.2609,.8034),(.4755,.9261)]; FRONT=1.2377; LOW,LOW_FRONT=.3496,.3681   # its steps: where and how high; its lower edge
AXIS=lambda y:np.array([0,y,.8443+.10701*(y+.3219)])                      # of the barrel
WHEELS={'left':(-.551,0,.234,.201,-.628),'front':(.608,1,.232,.222,.485),'right':(.597,0,.229,.212,.481)}  # face x, y, z, radius, back x
# How we see it: turned by, to the side, away, our height, looking down by, size, middle of the picture
PAINTED=(-.49982,-.87551,3.88581,2.31709,.32845,2186.7,747.03,401.75)
WANTED=(0,-ASIDE,3.835,2.379,0,2013,385.5,948-2013*2.379/3.835)           # level, as the one in the middle
def see(p,cam):
    t,x,away,up,down,size,cx,cy=cam; p=np.asarray(p,float); c,s=np.cos(t),np.sin(t); X=p[...,0]*c-p[...,1]*s+x; Y=p[...,0]*s+p[...,1]*c+away; Z=p[...,2]-up
    far=Y*np.cos(down)-Z*np.sin(down); return np.stack([cx+size*X/far,cy-size*(Y*np.sin(down)+Z*np.cos(down))/far],-1)
def on(q,axis,value):
    """The point of the model that is painted at q, if it lies on the plane where this axis has this value."""
    t,x,away,up,down,size,cx,cy=PAINTED; a,b=(q[0]-cx)/size,(cy-q[1])/size; c,s=np.cos(t),np.sin(t); y=np.cos(down)+b*np.sin(down); z=-np.sin(down)+b*np.cos(down)
    o=np.array([-x*c-away*s,x*s-away*c,up]); r=np.array([a*c+y*s,-a*s+y*c,z]); return o+r*(value-o[axis])/r[axis]

def cut_out():
    """The right half of the picture without its green, premultiplied, as in deck.py."""
    c=cv2.imread('deck/guns.jpg').astype(np.float32); d=c[...,1]-np.maximum(c[...,2],c[...,0]); far=(d>150).astype(np.float32); blur=lambda i:cv2.GaussianBlur(i,(0,0),25)
    bg=blur(c*far[...,None])/np.maximum(blur(far),1e-3)[...,None]; bd=np.clip(bg[...,1]-np.maximum(bg[...,0],bg[...,2]),150,255); a=1-np.clip((d-12)/(bd*.86-12),0,1); a[a<.04]=0
    col=np.clip((c-(1-a[...,None])*bg)/np.maximum(a[...,None],.15),0,255); col[...,1]=np.minimum(col[...,1],np.maximum(col[...,2]*.6+col[...,0]*.4,col[...,0])); col[a==0]=0
    p=np.dstack([col*a[...,None],a*255])[:,905:]; m=p[...,3]>40; ys,xs=np.where(m.any(1))[0],np.where(m.any(0))[0]; return p[ys[0]:ys[-1]+1,xs[0]:xs[-1]+1]
def soft(poly,shape,blur=.7):
    m=np.zeros(shape,np.uint8); cv2.fillPoly(m,[np.round(np.array(poly)*8).astype(np.int32)],255,cv2.LINE_AA,3); return cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),blur)
hull=lambda p:cv2.convexHull(p.astype(np.float32))[:,0]
TURN=np.linspace(0,2*np.pi,360,endpoint=False)
rim=lambda x,y,z,r,turn=TURN:np.stack([x+0*turn,y+r*np.cos(turn),z+r*np.sin(turn)],-1)
painted=cut_out(); SHAPE=painted.shape[:2]; colour=np.clip(painted[...,:3]*255/np.maximum(painted[...,3:],1),0,255); empty=((painted[...,3]<200)*255).astype(np.uint8)

# The ends of the axles in the picture: outline, where it comes out of the wheel, its tip
AXLES={'front':([(804,622),(822,619),(848,618),(858,625),(861,640),(857,662),(845,675),(822,668),(803,660),(800,640)],(803,641),(848,647)),
       'right':([(553,824),(575,818),(603,815),(615,825),(619,845),(612,870),(599,882),(575,876),(553,868),(549,845)],(553,845),(603,850))}
def without_wheels():
    """The gun without its wheels, with the wood they hide."""
    hide=np.zeros(SHAPE,np.uint8)
    for name,(outline,*_) in AXLES.items():
        x,y,z,r,back=WHEELS[name]; wheel=np.concatenate([see(rim(x,y,z,r),PAINTED),see(rim(back,y,z,r),PAINTED)]); end=np.array(outline,float); end=end.mean(0)+(end-end.mean(0))*1.15
        for p in (wheel,end): cv2.fillConvexPoly(hide,np.round(hull(p)).astype(np.int32),255)
    hide=cv2.dilate(hide,np.ones((9,9))); near=cv2.dilate(hide,np.ones((25,25)))
    c=cv2.inpaint(colour.astype(np.uint8),cv2.bitwise_and(cv2.bitwise_or(hide,empty),near),7,cv2.INPAINT_TELEA)
    beyond=soft([(400,848),(446,866),(446,840),(563,716),(629,648),(700,668),(716,664),(784,604),(784,530),(1100,530),(1100,1100),(400,1100)],SHAPE)   # below the carriage and before it
    left=soft([(-20,590),(30,603),(36,612),(43,723),(84,735),(95,738),(95,757),(150,773),(170,781),(170,830),(-20,830)],SHAPE)                         # the wheel on the left
    a=np.where(hide>0,1-beyond,painted[...,3]/255)*(1-left); return np.dstack([c*a[...,None],a*255]).astype(np.float32)
def points():
    """Points of the picture, and where they belong now."""
    P,Q=[],[]
    def add(q,p): P.append(q); Q.append(see(p,WANTED)+np.array(q)-see(p,PAINTED))
    for (y,z),inner,outer in zip(STEPS,[(335,685),(424,578),(497,480),(557,388)],[(387,698),(479,605),(549,487),(607,398)]): add(inner,(CHEEK_IN,y,z)); add(outer,(CHEEK,y,z))
    for q,p in (((399,825),(CHEEK,REAR,LOW)),((335,800),(CHEEK_IN,REAR,LOW)),((786,302),(CHEEK,FRONT,STEPS[3][1])),((784,532),(CHEEK,FRONT,LOW_FRONT)),
                ((37,605),(-CHEEK,*STEPS[0])),((45,715),(-CHEEK,REAR,LOW)),((87,732),(-CHEEK_IN,REAR,LOW))): add(q,p)
    for q in ((560,717),(629,648),(560,690),(480,740),(700,600),(737,443),(784,400),(784,470),(608,445),(549,537),(479,640),(690,350),(735,352),(784,600),(470,640),(520,640),(540,690),(615,608),
              (450,665),(440,800)): add(q,on(q,0,CHEEK))   # on the side of the carriage
    for q in ((184,617),(292,628),(190,688),(292,700),(152,705),(275,775),(330,835),(85,600),(85,732),(445,862),(250,800),(100,757),(165,640),(210,700),(300,710)): add(q,on(q,1,REAR))   # and at its rear
    ys=np.linspace(-.8,3.3,1600); line=np.array([AXIS(y) for y in ys]); before,after=see(line,PAINTED),see(line,WANTED)
    def ring(middle,around):   # the barrel: what is around a point of its axis turns with the axis and keeps its thickness
        i=np.argmin(((before-middle)**2).sum(1)); a,b=(v[min(i+12,1599)]-v[max(i-12,0)] for v in (before,after)); a/=np.hypot(*a); b/=np.hypot(*b); c,s=a@b,a[0]*b[1]-a[1]*b[0]
        k=WANTED[5]/(WANTED[2]+ys[i])/(PAINTED[5]/(PAINTED[2]+ys[i]*np.cos(PAINTED[0])))
        for q in around: P.append(q); Q.append(after[i]+np.array([[c,-s],[s,c]])@(np.array(q)-before[i])*k)
    for a,b in (((141,450),(309,612)),((229,358),(372,560)),((330,300),(440,500)),((454,240),(565,372)),((545,196),(645,322)),((629,152),(728,278)),((740,98),(815,215)),((849,40),(915,158)),((899,1),(950,130)),
                ((935,5),(973,95))): m=(np.array(a,float)+b)/2; ring(m,(a,b,m))
    knob=np.array((169.,538.)); ring(knob,[knob]+[knob+48*np.array([np.cos(t),np.sin(t)]) for t in np.arange(8)*np.pi/4]); return np.array(P,float),np.array(Q,float)

P,Q=points(); corner=np.floor(Q.min(0)-140); w,h=(np.ceil(Q.max(0)+140-corner)*K).astype(int); canvas=np.zeros((h,w,4),np.float32); place=lambda p:(see(p,WANTED)-corner)*K
def over(layer): global canvas; canvas=canvas*(1-layer[...,3:]/255)+layer
def wheel(name,c):
    x,y,z,r,back=WHEELS[name]; face=place(rim(x,y,z,r)); from_=see(rim(x,y,z,r),PAINTED); whole=soft(hull(np.concatenate([face,place(rim(back,y,z,r))])),(h,w))
    def seen(cam): t,sx,away,up=cam[:4]; e=np.array([-sx*np.cos(t)-away*np.sin(t),sx*np.sin(t)-away*np.cos(t),up]); return (e[1]-y)*np.cos(TURN)+(e[2]-z)*np.sin(TURN)>r*1.004
    now,before=TURN[seen(WANTED)],TURN[seen(PAINTED)]; before=before[np.abs((now[:,None]-before[None]+np.pi)%(2*np.pi)-np.pi).argmin(1)]   # the tread: from the nearest part of it that is painted
    to=np.concatenate([place(rim(x+(back-x)*u,y,z,r,now)) for u in np.linspace(-.04,1.04,12)]); of=np.concatenate([see(rim(x+(back-x)*np.clip(u,.03,.96),y,z,r,before),PAINTED) for u in np.linspace(-.04,1.04,12)])
    ys,xs=np.where(whole>0); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1; g=np.stack(np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)),-1).reshape(-1,2).astype(float)
    m=LinearNDInterpolator(to,of)(g); out=np.isnan(m[:,0]); m[out]=NearestNDInterpolator(to,of)(g[out]); m=cv2.GaussianBlur(m.reshape(y1-y0,x1-x0,2).astype(np.float32),(0,0),1.5)
    t=np.zeros((h,w,3),np.float32); t[y0:y1,x0:x1]=np.clip(cv2.remap(c,m,None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),0,255); over(np.dstack([t*whole[...,None],whole*255]))
    H,_=cv2.findHomography(face.astype(np.float32),(from_*.99+from_.mean(0)*.01).astype(np.float32)); disc=soft(hull(face),(h,w))
    t=cv2.warpPerspective(c,H,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE); over(np.dstack([np.clip(t,0,255)*disc[...,None],disc*255]))
    if name in AXLES:
        outline,root,tip=AXLES[name]; three=np.array([(x,y,z),(AXLE_END,y,z),(x,y,z+r*.3)]); up=see(three[2],PAINTED)-see(three[0],PAINTED); m=soft(outline,SHAPE,.6)[...,None]
        A=cv2.getAffineTransform(np.array([root,tip,np.array(root)+up],np.float32),place(three).astype(np.float32)); over(np.clip(cv2.warpAffine(np.dstack([c*m,m*255]).astype(np.float32),A,(w,h),flags=cv2.INTER_CUBIC),0,255))
hidden=np.zeros(SHAPE,np.uint8); cv2.fillPoly(hidden,[np.array([(30,560),(260,560),(260,800),(158,776),(95,756),(95,740),(80,738),(40,728),(32,620)])],255)
wheel('left',cv2.inpaint(colour.astype(np.uint8),cv2.bitwise_or(hidden,empty),9,cv2.INPAINT_TELEA).astype(np.float32))
back_=RBFInterpolator(Q,P,kernel='thin_plate_spline',smoothing=2); step=4*K; gy,gx=np.mgrid[0:h//step+2,0:w//step+2]*float(step)
m=back_(np.stack([gx.ravel()/K+corner[0],gy.ravel()/K+corner[1]],1)).reshape(gx.shape+(2,)).astype(np.float32); yy,xx=np.mgrid[0:h,0:w].astype(np.float32)/step
over(np.clip(cv2.remap(without_wheels(),cv2.remap(m,xx,yy,cv2.INTER_LINEAR),None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=0),0,255))
wheel('front',colour); wheel('right',colour)

# At its size, with the shadow under it as in deck.py
gun=cv2.resize(canvas,None,fx=SIZE/K,fy=SIZE/K,interpolation=cv2.INTER_AREA); there=gun[...,3]>40; ys,xs=np.where(there.any(1))[0],np.where(there.any(0))[0]; y0,x0=ys[0],xs[0]; gun=gun[y0:ys[-1]+1,x0:xs[-1]+1]
feet=[(tuple(place(((-1)**(i+1)*.57,y,0))*SIZE/K-(x0-PAD,y0)),half) for i,(y,half) in enumerate(((0,48),(0,48),(1,34),(1,34)))]
hh,ww=gun.shape[0]+PAD,gun.shape[1]+3*PAD; c=np.zeros((hh,ww,4),np.float32); c[:gun.shape[0],PAD:PAD+gun.shape[1]]=gun; under,touch=np.zeros((2,hh*2,ww+200),np.float32)
cv2.fillConvexPoly(under,cv2.convexHull(np.array([(a+12,b-4) for (a,b),_ in feet],np.int32)),1.); under=cv2.GaussianBlur(under,(0,0),13)*.62
for (a,b),half in feet: q=half*SIZE; cv2.ellipse(touch,(int(a+q*.35),int(b-3)),(int(q*1.25),max(4,int(q*.26))),0,0,360,1.,-1)
shade=(1-(1-under)*(1-cv2.GaussianBlur(touch,(0,0),3.2)*.85))[:hh,:ww]; a=c[...,3:]/255; out=np.dstack([c[...,:3],(a[...,0]+shade*(1-a[...,0]))*255])
a=out[...,3:]; rgba=np.dstack([np.clip(out[...,:3]*255/np.maximum(a,1),0,255)[...,::-1],a]).round().astype(np.uint8)
muzzle=np.average(np.where(c[8:28,:,3]>128)[1]); print('gun_aslant',rgba.shape,'muzzle x',round(muzzle,1),'foot',round(feet[0][0][1],1))
Image.fromarray(rgba).save('../game/data/deck/gun_aslant.webp',quality=90,method=6)
