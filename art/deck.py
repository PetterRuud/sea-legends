# Makes game/data/deck from the pictures in art/deck, which were made with Tripo for this port: for each class of ships its bow, side and stern, whole and
# broken, laid exactly over each other. The painter was shown a simple model of each deck (deck_guides.py), with the shapes and colours of the ship's own hull.
# Cuts them out of the green, enlarges them, and divides what is broken into five steps, small things first: like the original's, a deck has six states, and
# each keeps what is broken in the one before. The game mixes the two paintings itself, and only needs to know how much of the broken one shows where:
#   <class>/<view>_whole.webp, <view>_broken.webp   4000x1668, 1152x480 in the game; the broken one only where it is ever seen
#   <class>/damage.png   1000x417 for each view (bow, side and stern from left to right) and state (from above): the share of the broken one
#   <class>/covers.png   500x209 for each, one point for 8x8 of the painting: where the deck hides everything behind it, so that nothing need be drawn there. Points at an edge are left out
# And gun_ahead.webp, the gun in the middle, with a shadow under it; gun_side.py makes those beside it.
# usage, in art: uv run --with opencv-python-headless,torch,pillow python deck.py <realesr-general-x4v3.pth, see repaint_license.txt> [class ..., or guns]
import numpy as np, cv2, os, sys, torch, torch.nn as nn
from PIL import Image
SHIPS=['warship','hooker','pinnace','galleon','fluyt','pink','batship','brig','frigate','wargal']; VIEWS=('bow','side','stern'); DATA='../game/data/deck/'
FLOOR=dict(bow=.69,side=.655,stern=1)   # what is broken below this row lies on the floor, of the height of a picture of 16:9
SMALL=(1376,768); BIG=(4000,2250); SEEN=1668   # sizes for that shape; only the rows above are in the paintings and in the game
# The stays of the bowsprit break together with it: outlines in points of the painting.
STAYS=dict(
 frigate=[(918,1418,1495,770,1540,800,960,1450),(680,1668,822,1496,866,1512,770,1668),(3096,1396,2500,770,2455,800,3050,1420)],
 batship=[(1606,723,1522,723,888,1400,972,1400),(2478,723,2394,723,3028,1400,3112,1400)],
 pinnace=[(1564,740,1480,740,942,1533,1026,1533),(2520,740,2436,740,2944,1488,3028,1488)],
 warship=[(1531,781,1615,781,1016,1471,932,1471),(2385,781,2469,781,3068,1471,2984,1471)],
 hooker=[(1958,426,2042,426,978,1642,894,1642),(1958,426,2042,426,3106,1642,3022,1642)],
 galleon=[(1504,770,1588,770,747,1526,663,1526),(2412,770,2496,770,3337,1526,3253,1526)],
 fluyt=[(1484,751,1568,751,977,1578,893,1578),(2432,751,2516,751,3107,1578,3023,1578)],
 pink=[(1958,424,2042,424,1146,1671,1062,1671),(1958,424,2042,424,2938,1671,2854,1671)],
 brig=[(1487,752,1571,752,1036,1591,952,1591),(2429,752,2513,752,3048,1591,2964,1591)],
 wargal=[(1509,771,1593,771,951,1500,867,1500),(2407,771,2491,771,3133,1500,3049,1500)])
def upscale(f,times=2):
    os.makedirs('../work/deck/cut',exist_ok=True); o=f'../work/deck/cut/{os.path.splitext(os.path.basename(f))[0]}_{times}x.png'
    if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(f):
        w=torch.load(sys.argv[1],map_location='cpu'); w=w.get('params',w); L=[nn.Conv2d(3,64,3,1,1),nn.PReLU(64)]
        for _ in range(32): L+=[nn.Conv2d(64,64,3,1,1),nn.PReLU(64)]
        L+=[nn.Conv2d(64,48,3,1,1)]; b=nn.Sequential(*L); b.load_state_dict({k.replace('body.',''):v for k,v in w.items()}); d='mps' if torch.backends.mps.is_available() else 'cpu'; b.to(d).eval()
        im=cv2.imread(f); t=torch.from_numpy(im[...,::-1].copy()).float().permute(2,0,1)[None].to(d)/255; Hh=t.shape[2]; out=np.zeros((Hh*times,t.shape[3]*times,3),np.uint8)
        with torch.no_grad():
            for y in range(0,Hh,256):
                y0,y1=max(0,y-40),min(Hh,y+296); p=t[:,:,y0:y1]; r=(nn.functional.pixel_shuffle(b(p),4)+nn.functional.interpolate(p,scale_factor=4)).clamp(0,1)[0].permute(1,2,0).cpu().numpy()[...,::-1]*255
                r=cv2.resize(r,None,fx=times/4,fy=times/4,interpolation=cv2.INTER_AREA); e=min(Hh,y+256); out[y*times:e*times]=r[(y-y0)*times:(e-y0)*times]
        cv2.imwrite(o,cv2.addWeighted(out,.7,cv2.resize(im,(out.shape[1],out.shape[0]),interpolation=cv2.INTER_CUBIC),.3,0))
    return o
def key(f,painted=False):
    c=cv2.imread(f).astype(np.float32); b,g,r=c[...,0],c[...,1],c[...,2]; d=g-np.maximum(r,b)
    bg=cv2.GaussianBlur(np.where((d>150)[...,None],c,0),(0,0),25)/np.maximum(cv2.GaussianBlur((d>150).astype(np.float32),(0,0),25),1e-3)[...,None]
    bd=np.clip(bg[...,1]-np.maximum(bg[...,0],bg[...,2]),150,255); a=1-np.clip((d-12)/(bd*.86-12),0,1)
    a[a<.04]=0; col=np.clip((c-(1-a[...,None])*bg)/np.maximum(a[...,None],.15),0,255); lim=np.maximum(col[...,2]*.6+col[...,0]*.4,col[...,0]*1.0); col[...,1]=np.minimum(col[...,1],np.maximum(lim,0)); low=col[...,2]*.68+col[...,0]*.26; col[...,1]=np.where(a<.98,np.maximum(col[...,1],low),col[...,1])   # no green left, but no red edge either
    col[a==0]=0
    if painted:   # wood that is painted green stays: it is far less green than what is behind the ship. At its edges the local paint is what the green is mixed with
        near=lambda i,w,q:cv2.GaussianBlur(i*(w if i.ndim==2 else w[...,None]),(0,0),q); m=((d>7)&(d<88)&(g<192)).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13)))
        inner=cv2.erode(m,np.ones((5,5),np.uint8)).astype(np.float32); w=np.maximum(cv2.GaussianBlur(inner,(0,0),9),1e-4); paint,pd=near(c,inner,9)/w[...,None],near(d,inner,9)/w
        zone=(cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19)))>0)&(w>1e-3); over=np.clip((d-pd-14)/(bd*.9-pd-14),0,1); a=np.where(zone,1-over,a); keep=np.clip(over*6,0,1)[...,None]; col=np.where(zone[...,None],c*(1-keep)+np.minimum(c,paint)*keep,col); a[a<.04]=0; col[a==0]=0
    return np.dstack([col*a[...,None],a*255])   # premultiplied
def straight(p): a=p[...,3:]; return np.dstack([np.clip(p[...,:3]*255/np.maximum(a,1),0,255),a]).round().astype(np.uint8)
def ropes(k):
    """Thin ropes get some of the opposite of the green when they are enlarged: that purple becomes hemp again. Wood and iron stay as they are. k is premultiplied, 4000 wide."""
    a=k[...,3]/255; solid=(a>.5).astype(np.uint8); thin=a*(1-cv2.dilate(cv2.morphologyEx(solid,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(97,97))),np.ones((9,9),np.uint8)))
    b,g,r=k[...,0],k[...,1],k[...,2]; w=np.clip((b/np.maximum(g,1)-.74)/.12,0,1)*(thin>0); want=np.maximum(g,.70*r+.24*b); k=k.copy(); k[...,1]=g+(want-g)*w; k[...,0]=np.where(w>0,b+(np.minimum(b,want*.80)-b)*w,b); return k
def gaps(c):
    """Narrow gaps between thin ropes are half green, half rope, and come out as a pale film. Such points get the colour of the rope beside them and let more through."""
    c=c.astype(np.float32); a=c[...,3]/255; rgb=c[...,:3]; solid=np.clip((a-.8)/.18,0,1); wt=cv2.GaussianBlur(solid,(0,0),7); near=cv2.GaussianBlur(rgb*solid[...,None],(0,0),7)/np.maximum(wt,1e-3)[...,None]
    l=lambda p:p@np.array([.114,.587,.299],np.float32); w=np.clip((l(rgb)-l(near)*1.08)/22,0,1)*np.clip((.97-a)/.12,0,1)*(wt>.01)*(a>0)
    thin=np.clip((a-.34)/.5,0,1); a2=a+(np.minimum(thin,a)-a)*w; col=rgb+(near-rgb)*w[...,None]
    edge=cv2.GaussianBlur(cv2.dilate((a<.5).astype(np.float32),np.ones((31,31),np.uint8)),(0,0),4); g=col[...,1]; col[...,1]=g+np.maximum(np.minimum(col[...,0],col[...,2])-g,0)*edge   # no purple edge
    return np.clip(np.dstack([col,a2*255])+.5,0,255).astype(np.uint8)
def cut(f): k=key(upscale(f),'fluyt' in f); k=cv2.resize(k,(BIG[0],round(cv2.imread(f).shape[0]*BIG[1]/1536)),interpolation=cv2.INTER_AREA); return gaps(straight(ropes(k))[:SEEN])
def pieces(a,b,floor):
    H,W=a.shape[:2]; k=W/1376; blur=lambda i,s:cv2.GaussianBlur(i,(0,0),s*k)
    d=np.abs(blur(a,1.2)-blur(b,1.2)).max(-1); green=lambda i:np.clip((i[...,1]-np.maximum(i[...,0],i[...,2]))/120,0,1); g=np.abs(blur(green(a),1)-blur(green(b),1))
    both=(green(a)>.6)&(green(b)>.6); m=((d>34)|(g>.25))&~both; m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); s=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(n*k)|1,)*2)
    near=cv2.dilate(m,s(13)); n,l,st,mid=cv2.connectedComponentsWithStats(near); out=[]
    for i in range(1,n):
        part=(l==i)&(m>0); size=float((part*np.clip(d/80,0,1)).sum())/k/k
        if size<45: continue
        gone=float((part&(green(b)>.5)&(green(a)<.5)).sum())/k/k; y,x=np.nonzero(part)
        if size<700 and gone>.8*(part.sum()/k/k): continue   # a small thing that is gone altogether, like a block in a rope: goes with its neighbour below
        out.append(dict(mask=part,size=size,gone=gone,x=x.mean()/k,y=y.mean()/k,box=[int(v/k) for v in (x.min(),y.min(),x.max(),y.max())],floor=y.mean()>floor*H and gone<.1*size))
    # traces of thin ropes and the like go with the piece nearest to them
    if out:
        ga,gb=green(a),green(b); trace=(np.abs(ga-gb)>.07)|((gb>.9)&(d>9)); taken=np.zeros((H,W),bool)
        for p in out: taken|=p['mask']
        taken=cv2.dilate(taken.astype(np.uint8),s(11))>0   # the fringe of a piece is its own
        n,l,st,mid=cv2.connectedComponentsWithStats(cv2.morphologyEx((trace&~taken).astype(np.uint8),cv2.MORPH_CLOSE,s(5)))
        dist=[cv2.distanceTransform((~p['mask']).astype(np.uint8),cv2.DIST_L2,3) for p in out]
        for i in range(1,n):
            if st[i,4]<4: continue
            q=l==i; j=int(np.argmin([x[q].min() for x in dist]))
            if dist[j][q].min()<60*k: out[j].setdefault('more',np.zeros((H,W),bool)); out[j]['more']|=q
        for p in out:
            if 'more' in p: p['mask']=p['mask']|p['more']
    return out,k
def plan(a,b,floor,steps=5):
    """The pieces, each with the step in which it breaks."""
    P,k=pieces(a,b,floor); W=a.shape[1]; seen=lambda p:p['mask'][:,int(.13*W):int(.87*W)].sum()/p['mask'].sum()   # a window of 16:9 shows only that much
    away=lambda p:p['floor'] or seen(p)<.3; built=sorted([p for p in P if not away(p)],key=lambda p:p['size']); litter=[p for p in P if away(p)]
    # equal steps of what can be seen, but at least one piece in each as long as there are enough
    total=sum(p['size']**.5 for p in built); c=0
    for n,p in enumerate(built): c+=p['size']**.5; p['step']=max(1,min(steps,int(np.ceil(c/total*steps-1e-6))))
    for want in range(steps,0,-1):   # no empty steps
        if built and not any(p['step']==want for p in built):
            low=[p for p in built if p['step']<want]
            if len(low)>=want: low[-1]['step']=want
    for p in litter: q=min(built,key=lambda q:abs(q['x']-p['x'])+.3*abs(q['y']-p['y'])-min(q['size'],4000)*.02); p['step']=q['step']
    for want in range(1,steps+1):
        if not any(p['step']==want for p in P):
            later=sorted([p for p in P if p['step']>want],key=lambda p:p['size'])
            if later: later[0]['step']=want
    return P,k
def mask(m):
    m=cv2.dilate(m.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)); f=np.zeros(SMALL[::-1],np.float32); f[:len(m)]=m; f[len(m):]=m[-1:]
    return cv2.GaussianBlur(cv2.resize(f,BIG,interpolation=cv2.INTER_LINEAR)[:SEEN],(0,0),4)
def shares(ship,view):
    """How much of the broken painting each of the six states shows."""
    rows=round(SMALL[1]*SEEN/BIG[1]); small=lambda f:(lambda i:cv2.resize(i,(SMALL[0],i.shape[0]//2),interpolation=cv2.INTER_AREA)[:rows].astype(np.float32))(cv2.imread(f))
    P,_=plan(small(f'deck/{ship}_{view}.jpg'),small(f'deck/{ship}_{view}_broken.jpg'),FLOOR[view]*BIG[1]/SEEN)
    if view=='bow':
        y0,y1,x0,x1=[round(v*SMALL[0]/BIG[0]) for v in (640,840,1620,2380)]; step=max(P,key=lambda p:p['mask'][y0:y1,x0:x1].sum() if p['size'] else -1)['step']   # that of the crossbar
        for o in STAYS[ship]:
            q=np.array(o,float).reshape(-1,2)*SMALL[0]/BIG[0]; q[:,1]*=(SMALL[1]/SMALL[0])/(BIG[1]/BIG[0]); m=np.zeros(P[0]['mask'].shape,np.uint8); cv2.fillPoly(m,[q.round().astype(np.int32)],1)
            for p in P: p['mask']=p['mask']&(m==0)
            P.append(dict(mask=m>0,size=0,step=step))
    keep=np.ones((SEEN,BIG[0]),np.float32); out=[]
    for n in range(6):
        for p in P:
            if p['step']==n: keep*=1-mask(p['mask'])
        out.append(1-keep)
    return out
def hides(alpha,each=8,around=8,wide=500,tall=209):
    solid=np.pad(alpha>=254,((around,tall*each-alpha.shape[0]+around),(around,around)),'edge'); n=np.pad(np.cumsum(np.cumsum(solid,0),1),((1,0),(1,0))); ys,xs=np.arange(tall)*each,np.arange(wide)*each; s=each+2*around
    return (n[np.ix_(ys+s,xs+s)]-n[np.ix_(ys,xs+s)]-n[np.ix_(ys+s,xs)]+n[np.ix_(ys,xs)]==s*s)*np.uint8(255)
def store(name,p): os.makedirs(os.path.dirname(DATA+name),exist_ok=True); Image.fromarray(p[...,[2,1,0,3]]).save(f'{DATA}{name}.webp',quality=90,alpha_quality=95,method=6)
def ship(name):
    damage,covers=[],[]
    for view in VIEWS:
        whole,broken,share=cut(f'deck/{name}_{view}.jpg'),cut(f'deck/{name}_{view}_broken.jpg'),shares(name,view); seen=cv2.dilate((share[-1]>.002).astype(np.uint8),np.ones((33,33),np.uint8))
        store(f'{name}/{view}_whole',whole); store(f'{name}/{view}_broken',broken*seen[...,None]); print(name,view,'of the broken one %.0f %%'%(100*seen.mean()),flush=True)
        damage.append(np.vstack([cv2.resize(s,(1000,417),interpolation=cv2.INTER_AREA) for s in share])); covers.append(np.vstack([hides((whole[...,3]*(1-s)+broken[...,3]*s+.5).astype(np.uint8)) for s in share]))
    Image.fromarray((np.hstack(damage)*255+.5).astype(np.uint8)).save(f'{DATA}{name}/damage.png',optimize=True); Image.fromarray(np.hstack(covers)).save(f'{DATA}{name}/covers.png',optimize=True)
which=sys.argv[2:] or SHIPS+['guns']
for name in which:
    if name in SHIPS: ship(name)
if 'guns' not in which: sys.exit()
# the gun in the middle; gun_side.py makes those at the sides
h=key(upscale('deck/guns.jpg'))[:,:1810]; m=h[...,3]>40; ys=np.where(m.any(1))[0]; xs=np.where(m.any(0))[0]; h=h[ys[0]:ys[-1]+1,xs[0]:xs[-1]+1]
WHEELS=[(88,948,48),(687,948,48),(142,695,34),(632,695,34)]; PAD=40; HEIGHT=408   # where the wheels stand, in the cut-out at its first size: middle, foot, half width
f=HEIGHT/h.shape[0]; i=cv2.resize(h,None,fx=f,fy=f,interpolation=cv2.INTER_AREA); q=2*f; hh,ww=i.shape[0]+PAD,i.shape[1]+3*PAD; c=np.zeros((hh,ww,4),np.float32); c[:i.shape[0],PAD:PAD+i.shape[1]]=i
s=np.zeros((hh*2,ww+200),np.float32); P=[(int(x*q)+PAD,int(yy*q)) for x,yy,_ in WHEELS]
under=s.copy(); hull=cv2.convexHull(np.array([(a+12,b-4) for a,b in P],np.int32)); cv2.fillConvexPoly(under,hull,1.); under=cv2.GaussianBlur(under,(0,0),13)*.62
touch=s.copy()
for (a,b),(_,_,r) in zip(P,WHEELS): cv2.ellipse(touch,(a+int(r*q*.35),b-3),(int(r*q*1.25),max(4,int(r*q*.26))),0,0,360,1.,-1)
touch=cv2.GaussianBlur(touch,(0,0),3.2)*.85; sh=1-(1-under)*(1-touch); sh=sh[:hh,:ww]
ga=c[...,3:]/255; out=np.dstack([c[...,:3],(ga[...,0]+sh*(1-ga[...,0]))*255]); store('gun_ahead',straight(out))
m=c[:int(40*q+30),:,3]; mx=np.average(np.where(m[10:30]>128)[1]); print(out.shape,'muzzle x',mx,'foot',i.shape[0])
