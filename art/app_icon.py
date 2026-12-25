# The icon of the app: the ship of the start window's painting within a raised golden edge.
#   uv run --with numpy,opencv-python-headless,pillow python art/app_icon.py <painting.png>
# The painting was made in Tripo Studio for this port. Writes game/data/icon.png (Windows, Linux), game/data/icon_mac.png (with the margins and the shadow
# of a Mac's icons) and docs/images/icon.png.
import os, sys
import cv2
import numpy as np
from PIL import Image

HERE=os.path.dirname(os.path.abspath(__file__)); DATA=os.path.join(HERE,'..','game','data'); DOCS=os.path.join(HERE,'..','docs','images')
SHIP=(158,112,936,890)      # the ship in the painting
BODY,CORNER=824,186         # of 1024, as on a Mac
EDGE,LINE=27,7              # the gold and the dark line inside it
blur=lambda a,s: cv2.GaussianBlur(a.astype(np.float32),(0,0),s)
clip=lambda a: np.clip(a,0,1)

def draw(size,body,k=2):
    """the icon, its body in the middle; drawn k times as large"""
    n=size*k; u=body*k/BODY; y,x=(np.mgrid[0:n,0:n].astype(np.float32)+.5-n/2)
    r=CORNER*u; half=body*k/2; qx,qy=np.abs(x)-half+r,np.abs(y)-half+r
    d=-(np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r)/u       # how far inside
    long=np.maximum(np.hypot(np.maximum(qx,0),np.maximum(qy,0)),1e-6); corner=(qx>0)&(qy>0)
    nx=np.where(corner,qx/long,qx>=qy)*np.sign(x); ny=np.where(corner,qy/long,qx<qy)*np.sign(y)     # the way out
    t=np.clip(d/EDGE,0,1)*2-1; lean=-t*.92; up=np.sqrt(1-lean**2)                                 # a half round moulding
    e=-2*up*(lean*ny)*.86-2*up*(lean*nx)*.30+(2*up*up-1)*.32
    env=np.interp(e,[-1,-.45,-.1,.12,.30,.42,.60,.85,1.1],[.20,.15,.25,.52,.86,.96,1.02,1.45,1.8])[...,None]; hot=np.clip(env-1,0,1)
    gold=clip(clip(np.array([1.,.70,.27])*env)*(1-hot*.55)+np.array([1,.93,.70])*hot*.55)
    b=int(round(body*k)); o=(n-b)//2; a=np.zeros((n,n,3),np.float32)
    ship=Image.open(sys.argv[1]).convert('RGB').crop(SHIP).resize((b,b),Image.LANCZOS); a[o:o+b,o:o+b]=np.asarray(ship,np.float32)/255
    a=a*(1-clip((EDGE+LINE+26-d)/26)[...,None]*.45)
    line=clip((EDGE+LINE-d)*u+.5)[...,None]; a=a*(1-line)+np.array([.12,.05,.02])*line
    rim=clip((EDGE-d)*u+.5)[...,None]; a=a*(1-rim)+gold*rim; return a,clip(d*u+.5)

def small(rgb,alpha,size):
    p=cv2.resize(np.dstack([rgb*alpha[...,None],alpha]).astype(np.float32),(size,size),interpolation=cv2.INTER_AREA); p[...,:3]/=np.maximum(p[...,3:],1e-6)
    return Image.fromarray((clip(p)*255+.5).astype(np.uint8))

if __name__=='__main__':
    rgb,alpha=draw(1024,BODY); s=2; shade=np.roll(blur(alpha,13*s),12*s,0)*.42; whole=alpha+shade*(1-alpha)
    small(rgb*(alpha/np.maximum(whole,1e-6))[...,None],whole,1024).save(os.path.join(DATA,'icon_mac.png'),optimize=True)
    rgb,alpha=draw(512,504,4); full=small(rgb,alpha,512); full.save(os.path.join(DATA,'icon.png'),optimize=True)
    small(rgb,alpha,128).save(os.path.join(DOCS,'icon.png'),optimize=True)
