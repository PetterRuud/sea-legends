# The name of the game for the launcher, in the gold letters of the book's cover (art/book.py), standing free.
#   uv run --with numpy,opencv-python-headless,pillow python art/logo.py <lobster.ttf>
# writes game/data/ui/logo.webp. The font is Lobster (SIL Open Font License 1.1), which is not in this repository.
import os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'..','game','data','ui','logo.webp')
soft=lambda a,s: cv2.GaussianBlur(a.astype(np.float32),(0,0),s)
def logo(lines,size,pitch,w,h):
    im=Image.new('L',(w,h)); f=ImageFont.truetype(sys.argv[1],size); d=ImageDraw.Draw(im)
    for i,(t,dx) in enumerate(lines): d.text((w/2+dx,size*1.05+i*pitch),t,255,f,anchor='ms')
    m=np.asarray(im).astype(np.float32)/255; u=size/116.0*2  # as the book: 2 pixels in a unit at 116
    dist=cv2.distanceTransform((m>.5).astype(np.uint8),cv2.DIST_L2,5)/u
    rng=np.random.default_rng(4); grain=soft(rng.random((h,w)),2.2*u)-.5; grain/=grain.std(); slow=soft(rng.random((h,w)),14*u)-.5; slow/=slow.std()
    e=np.minimum(dist,3.2)/3.2; up=soft(np.sqrt(np.clip(1-(1-e)**2,0,1))*2.6,.45*u)*u+grain*.10*u+slow*.8*u
    gx,gy=(cv2.Sobel(up,cv2.CV_32F,*q,ksize=3)/8 for q in((1,0),(0,1))); n=np.stack([-gx,-gy,np.ones_like(up)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
    r=2*n[...,2:]*n-np.array([0,0,1]); el=-r[...,1]*.86+r[...,2]*.32-r[...,0]*.30  # what the gold mirrors: a bright sky above and to the left, something dark below
    env=np.interp(el,[-1,-.45,-.1,.12,.30,.42,.60,.85,1.1],[.20,.13,.22,.52,.90,.98,1.05,1.65,2.1])
    c=np.array([1.0,.70,.27])*env[...,None]; hot=np.clip(env-1.05,0,1)[...,None]; c=c*(1-hot*.5)+np.array([1,.90,.62])*hot*.85
    y=np.mgrid[0:h,0:w][0].astype(np.float32)
    out=np.zeros((h,w,4),np.float32)
    def lay(col,a): 
        a=np.clip(a,0,1)[...,None]; A=out[...,3:]; na=a+A*(1-a); out[...,:3]=np.where(na>0,(col*a+out[...,:3]*A*(1-a))/np.maximum(na,1e-6),0); out[...,3:]=na
    ring=lambda r: soft(cv2.dilate((m*255).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(2*r*u)+1,)*2)).astype(np.float32)/255,.35*u)
    sh=np.roll(soft(ring(3.0),4*u),(int(3.5*u),int(2.2*u)),(0,1)); lay(np.array([.05,.02,.01]),sh*.80)
    lay(np.array([.05,.02,.01]),np.roll(soft(ring(1.6),1.0*u),(int(1.8*u),int(1.2*u)),(0,1))*.85); lay(np.array([.16,.055,.02]),ring(1.25))
    lay(np.clip(c,0,1),m)
    ys,xs=np.where(out[...,3]>.02); o=out[ys.min():ys.max()+1,xs.min():xs.max()+1]
    im=Image.fromarray((np.clip(o,0,1)*255+.5).astype(np.uint8)); im.resize((1048,round(im.height*1048/im.width)),Image.LANCZOS).save(OUT,lossless=True,exact=False)  # shown 262 wide, on screens of up to four pixels a point
logo([('Sea',-14),('Legends',0)],420,335,1900,1000)
