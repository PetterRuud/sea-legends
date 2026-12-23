# Makes game/data/deck from the pictures in art/deck, which were made with Tripo for this port: cuts them out of the green, enlarges them,
# fits the deck to the original's rail and gun ports, and puts a shadow under the guns. 4000x1667 is 576x200 pixels of the original.
# The deck has six states, like the original's. Each keeps what is broken in the one before and adds pieces of the damaged pictures, which are the same
# deck, laid exactly over the whole one.
# usage, in art: uv run --with opencv-python-headless,torch,pillow python deck.py <realesr-general-x4v3.pth, see repaint_license.txt>
import numpy as np, cv2, os, sys, torch, torch.nn as nn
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
def key(f):
    c=cv2.imread(f).astype(np.float32); b,g,r=c[...,0],c[...,1],c[...,2]; d=g-np.maximum(r,b)
    bg=cv2.GaussianBlur(np.where((d>150)[...,None],c,0),(0,0),25)/np.maximum(cv2.GaussianBlur((d>150).astype(np.float32),(0,0),25),1e-3)[...,None]
    bd=np.clip(bg[...,1]-np.maximum(bg[...,0],bg[...,2]),150,255); a=1-np.clip((d-12)/(bd*.86-12),0,1)
    a[a<.04]=0; col=np.clip((c-(1-a[...,None])*bg)/np.maximum(a[...,None],.15),0,255); lim=np.maximum(col[...,2]*.6+col[...,0]*.4,col[...,0]*1.0); col[...,1]=np.minimum(col[...,1],np.maximum(lim,0)); low=col[...,2]*.68+col[...,0]*.26; col[...,1]=np.where(a<.98,np.maximum(col[...,1],low),col[...,1])   # no green left, but no red edge either
    col[a==0]=0
    return np.dstack([col*a[...,None],a*255])   # premultiplied
def straight(p): a=p[...,3:]; return np.dstack([np.clip(p[...,:3]*255/np.maximum(a,1),0,255),a]).round().astype(np.uint8)
W,H=4000,1667
DARK=np.array([14,20,30.])   # below deck
# what each state adds: a picture and x0,y0,x1,y1 in it; only a picture: what lies on its floor; only x,y,radius: a glowing spot that has gone out
STATES={'side':[[('light',690,520,860,640),('light',150,570,360,812)],
  [('light',300,-20,700,556),('light',1040,520,1212,640)],
  [('medium',600,515,905,660),('heavy_c',925,618,1235,842),('medium',1160,-20,1510,345),('heavy_c',)],
  [('heavy_b',900,520,1250,842),('heavy_b',1160,-20,2000,560),('heavy_b',)],
  [('heavy_c',0,-20,720,556),('heavy_a',560,553,900,842),('heavy_a',600,520,900,570),('heavy_c',1400,-20,2000,560),('heavy_a',)]],
 'stern':[[('light_a',430,358,580,432),('light_a',820,270,1030,425),(462,383,9),(485,392,9),(541,388,11),(527,412,9),(482,423,9)],
  [('light_b',820,270,1030,425)],
  [('medium_a',740,270,1030,515),('medium_a',)],
  [('medium_b',740,270,1030,515),('medium_b',)],
  [('heavy',340,240,748,515),('heavy',936,270,1030,362),('heavy',)]]}
WHOLE={'side':'deck/side.jpg','stern':'deck/stern.webp'}; FLOOR={'side':846,'stern':515}   # where the floor begins; that of the side is seen from edge to edge
def litter(cur,i,kind):   # the darker one of the two, so it gathers
    i=i.copy(); g=i[...,1]>i[...,2]*1.15; l=lambda p:cv2.GaussianBlur(p@np.array([.114,.587,.299],np.float32),(0,0),1.2)
    if kind=='side': i[i[...,1]>i[...,2]]=DARK; g[:]=False
    g|=(cur[...,1]>cur[...,2]*1.15)&(kind!='side'); keep=1-cv2.GaussianBlur(cv2.dilate(g.astype(np.float32),np.ones((5,5))),(0,0),1.2)
    m=np.clip((l(cur)-l(i)-12)/20,0,1)*keep; m[:FLOOR[kind]]=0; m=m[...,None]; return cur*(1-m)+i*m
def out(cur,x,y,r):   # a spot of glowing wood becomes black
    Y,X=np.mgrid[:cur.shape[0],:cur.shape[1]]; m=np.clip((r-np.hypot(X-x,(Y-y)*1.3))/3,0,1)*np.clip((cur[...,2]-cur[...,0]-35)/40,0,1); m=cv2.GaussianBlur(m.astype(np.float32),(0,0),.8)[...,None]; return cur*(1-m)+cur.mean(2,keepdims=True)*.3*m
def states(kind):
    read=lambda n:cv2.imread(n).astype(np.float32); cur=read(WHOLE[kind]); os.makedirs('../work/deck/cut',exist_ok=True); names=[WHOLE[kind]]
    for n,pieces in enumerate(STATES[kind]):
        for name,*at in pieces:
            if not isinstance(name,str): cur=out(cur,name,*at); continue
            i=read(f'deck/{kind}_{name}.jpg')
            if not at: cur=litter(cur,i,kind); continue
            x0,y0,x1,y1=at; m=np.zeros(cur.shape[:2],np.float32); m[max(0,y0):y1,x0:x1]=1; m=cv2.GaussianBlur(m,(0,0),2.5,borderType=cv2.BORDER_REPLICATE)[...,None]; cur=cur*(1-m)+i*m
        names.append(f'../work/deck/cut/{kind}_{n+1}.png'); cv2.imwrite(names[-1],cur.round().astype(np.uint8))
    return names
pts_dst=np.array([0,533,709,740,833])*2.; pts_src=np.array([0,551,773,847,985])*2.   # rail, below the gun ports, foot of the wall, planks
Y=np.arange(H); src=np.interp(Y,pts_dst,pts_src).astype(np.float32); slope=np.gradient(src)
def blur_rows(im):
    out=im.copy()
    for lo,hi in zip(pts_src[1:-1],pts_src[2:]):
        s=(hi-lo)/(pts_dst[list(pts_src).index(hi)]-pts_dst[list(pts_src).index(lo)]); a,b=int(lo),int(hi)+4
        if s>1.05: out[a:b]=cv2.sepFilter2D(im,-1,np.ones(1),cv2.getGaussianKernel(9,(s-1)*.6+.05))[a:b]
    return out
x,y=np.meshgrid(np.arange(W,dtype=np.float32),src)
def store(name,p):
    from PIL import Image
    os.makedirs('../game/data/deck',exist_ok=True); Image.fromarray(straight(p)[...,[2,1,0,3]]).save(f'../game/data/deck/{name}.webp',quality=90,alpha_quality=95,method=6)
for n,f in enumerate(states('side')):
    k=key(upscale(f)); fl=slice(FLOOR['side']*2+8,None); k[fl,:,:3]+=(1-k[fl,:,3:]/255)*DARK; k[fl,:,3]=255
    store(f'side_{n}',cv2.remap(blur_rows(k),x,y,cv2.INTER_LINEAR))
for kind,files in (('bow',['deck/bow.webp']),('stern',states('stern'))):   # these fit as they are; the lowest rows are spare
    for n,f in enumerate(files): k=key(upscale(f,4)); store(f'{kind}_{n}',cv2.resize(k,(W,round(k.shape[0]*W/k.shape[1])),interpolation=cv2.INTER_AREA)[:H])
g=key(upscale('deck/guns.jpg')); halves=[]
for h in (g[:,:1810],g[:,1810:]):
    m=h[...,3]>40; ys=np.where(m.any(1))[0]; xs=np.where(m.any(0))[0]; halves.append(h[ys[0]:ys[-1]+1,xs[0]:xs[-1]+1])
# where the wheels stand, in the cut-out at its first size: middle, foot, half width
WHEELS=[[(88,948,48),(687,948,48),(142,695,34),(632,695,34)],[(530,951,62),(92,806,55),(788,736,48),(400,660,36)]]
PAD=40
for n,(h,wheels,height) in enumerate(zip(halves,WHEELS,(408,424))):
    f=height/h.shape[0]; i=cv2.resize(h,None,fx=f,fy=f,interpolation=cv2.INTER_AREA); q=2*f; hh,ww=i.shape[0]+PAD,i.shape[1]+3*PAD; c=np.zeros((hh,ww,4),np.float32); c[:i.shape[0],PAD:PAD+i.shape[1]]=i
    s=np.zeros((hh*2,ww+200),np.float32); P=[(int(x*q)+PAD,int(yy*q)) for x,yy,_ in wheels]
    under=s.copy(); hull=cv2.convexHull(np.array([(a+12,b-4) for a,b in P],np.int32)); cv2.fillConvexPoly(under,hull,1.); under=cv2.GaussianBlur(under,(0,0),13)*.62
    touch=s.copy()
    for (a,b),(_,_,r) in zip(P,wheels): cv2.ellipse(touch,(a+int(r*q*.35),b-3),(int(r*q*1.25),max(4,int(r*q*.26))),0,0,360,1.,-1)
    touch=cv2.GaussianBlur(touch,(0,0),3.2)*.85; sh=1-(1-under)*(1-touch); sh=sh[:hh,:ww]
    ga=c[...,3:]/255; out=np.dstack([c[...,:3],(ga[...,0]+sh*(1-ga[...,0]))*255]); store(('gun_ahead','gun_aslant')[n],out)
    m=c[:int(40*q+30),:,3]; mx=np.average(np.where(m[10:30]>128)[1]); print(n,out.shape,'muzzle x',mx,'foot',i.shape[0])
