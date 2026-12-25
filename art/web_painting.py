# The pictures at the top of the web page. The square painting of the start window gets as much sky and sea again on its left side, for the name and the downloads.
#   uv run --with numpy,opencv-python-headless,pillow python art/web_painting.py <painting.png> <other_painting.png>
# The clouds and waves come from the free strips beside the ships of both paintings, which were made in Tripo Studio for this port.
# Writes docs/images/painting.webp, and painting_tall.webp and logo.webp from game/data/ui.
import os, sys
import cv2
import numpy as np
from PIL import Image

HERE=os.path.dirname(os.path.abspath(__file__)); UI=os.path.join(HERE,'..','game','data','ui'); OUT=os.path.join(HERE,'..','docs','images')
WIDER=1000
rng=np.random.default_rng(7)
blur=lambda a,s: cv2.GaussianBlur(a,(0,0),s)
flat=lambda a: a.mean(1,keepdims=True)
ease=lambda t: t*t*(3-2*t)

def load(name): return np.asarray(Image.open(name).convert('RGB'))[6:-6,6:-6].astype(np.float32)
def horizon(a):
    """the strongest step from light to dark at the left side"""
    g=a[:, :30].mean((1,2)); return int(np.argmax(g[560:716]-g[564:720]))+562
def without(a,x0,x1,y0,y1):
    """a small ship taken out: from one side of it to the other, with the grain of the sky"""
    o=a.copy(); left,right=a[y0:y1,x0-16:x0].mean(1,keepdims=True),a[y0:y1,x1:x1+30].mean(1,keepdims=True); t=np.linspace(0,1,x1-x0)[None,:,None]
    grain=a[5:5+y1-y0,x0:x1]; fill=blur(left*(1-t)+right*t,1.2)+(grain-blur(grain,2))*.7
    k=np.minimum(np.linspace(0,8,x1-x0),np.linspace(8,0,x1-x0)).clip(0,1)[None,:,None]*np.linspace(0,6,y1-y0).clip(0,1)[:,None,None]
    o[y0:y1,x0:x1]=o[y0:y1,x0:x1]*(1-k)+fill*k; return o

def sky(a,b,h,hb):
    """strips from beside the ships, more than twice as wide, one after the other from the edge to the left"""
    b=cv2.resize(b[:hb],(b.shape[1],h),interpolation=cv2.INTER_CUBIC); edge=flat(a[:h,:60]); over=190
    o=np.zeros((h,WIDER,3),np.float32); total=np.zeros((1,WIDER,1),np.float32); x=0
    for i,(s,k) in enumerate([(a[:h,:195],2.2),(b[:,:185][:,::-1],2.7),(b[:,:185],2.7),(a[:h,:195][:,::-1],2.4)]):
        if x>=WIDER: break
        s=cv2.resize(s,(int(s.shape[1]*k),h),interpolation=cv2.INTER_CUBIC); s=s+(edge-flat(s))*(.85 if i else 0); w=np.ones(s.shape[1],np.float32); m=min(s.shape[1],WIDER-x)
        if i: w[:over]=np.linspace(0,1,over)
        w[-over:]=np.linspace(1,0,over); w=(ease(w)+1e-4)[None,:,None]
        o[:,x:x+m]+=(s*w)[:,:m]; total[:,x:x+m]+=w[:,:m]; x+=s.shape[1]-over
    grain=a[:110]-blur(a[:110],2.2); grain=np.concatenate([grain,grain[::-1]]*4)[:h]; grain=np.concatenate([grain[:,::-1],grain]*2,1)[:,-WIDER:]  # the stretching took it away
    near=np.ones(WIDER); near[-120:]=np.linspace(1,0,120); return (o/total)[:,::-1]+grain*.75*near[None,:,None]

def sea(a,b,h,hb,deep=250):
    """near the horizon small pieces of water as they come, below them the open water in front of the ship"""
    n=len(a)-h; free=b[hb:hb+n]; pieces=[np.minimum((p-blur(p,40))*k,26) for p,k in ((a[h:,2:190],1),(free[:,2:190],.6),(free[:,775:900],.6))]
    near=np.zeros((deep+80,WIDER+400,3),np.float32); power=np.zeros((deep+80,WIDER+400,1),np.float32); y=-6
    while y<deep:
        high=int(10+max(y,0)*.13); x=-int(rng.integers(0,90)); top=max(0,y)
        while x<WIDER+100:
            p=pieces[rng.integers(0,len(pieces))]; wide=min(120,p.shape[1]); q=int(rng.integers(0,p.shape[1]-wide+1)); q=p[top:top+high,q:q+wide]
            w=(np.hanning(high+2)[1:-1,None]*np.hanning(wide+2)[None,1:-1])[:len(q),:,None].astype(np.float32)
            near[top:top+len(q),x+100:x+100+wide]+=q*w; power[top:top+len(q),x+100:x+100+wide]+=w*w; x+=wide//2
        y+=max(3,high//2)
    near=(near/np.sqrt(np.maximum(power,.05)))[:deep,100:100+WIDER]; far=a[h:,-WIDER:]; far=far-blur(far,70)
    t=ease(np.clip((np.arange(n)-150)/90,0,1))[:,None,None]; r=np.zeros_like(far); r[:deep]=near; o=blur(flat(a[h:,:180]),1.5)+r*np.sqrt(1-t)+far*np.sqrt(t)
    for y in range(n):  # the mirrored part at the edge is short where its waves would be seen to turn
        m=int(150-100*min(1,max(0,(y-60)/80))); k=ease(np.linspace(0,1,m)[:,None]); o[y,-m:]=o[y,-m:]*(1-k)+a[h+y,:m][::-1]*k
    return o

painting,other=load(sys.argv[1]),load(sys.argv[2]); h,hb=horizon(painting),horizon(other)
a=without(without(painting,22,128,h-82,h+2),22,128,h-2,h+22); b=without(without(other,18,130,hb-80,hb+2),18,130,hb-2,hb+22)
left=np.concatenate([sky(a,b,h,hb),sea(a,b,h,hb)]); q=np.zeros(len(a)); q[h-9:h+8]=[.2,.4,.6,.8]+[1]*9+[.8,.6,.4,.2]; q=q[:,None,None]
left=left*(1-q)+a[:,132:190].mean(1,keepdims=True)*q  # one line of the horizon
Image.fromarray(np.clip(np.concatenate([left,painting],1),0,255).astype(np.uint8)).save(os.path.join(OUT,'painting.webp'),quality=88,method=6)
Image.open(os.path.join(UI,'launcher.webp')).save(os.path.join(OUT,'painting_tall.webp'),quality=88,method=6)
Image.open(os.path.join(UI,'logo.webp')).save(os.path.join(OUT,'logo.webp'),quality=88,method=6)
