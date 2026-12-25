# The painting of the launcher: a square picture, made in Tripo Studio for this port, gets more sky above and more sea below from its own edges.
#   uv run --with numpy,opencv-python-headless,pillow python art/launcher.py <painting.png>
# writes game/data/ui/launcher.webp, in the shape of the window (470x700).
import os, sys
import cv2
import numpy as np
from PIL import Image

OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','game','data','ui','launcher.webp')
def tall(x0,w,top,clear,rim=6):
    """x0, w: the part that is used. top: rows to add above. clear: rows of nothing but sky at its top. rim: left out at the upper and lower edge"""
    a=np.asarray(Image.open(sys.argv[1]).convert('RGB'))[rim:-rim].copy()
    a=a.astype(np.float32); h=round(w*700/470); foot=h-top-len(a); clear-=rim
    sky=np.pad(a[:clear],((top,0),(0,0),(0,0)),'reflect')[:top]; low=cv2.GaussianBlur(a[:clear],(0,0),25)[:1]; grain=sky-cv2.GaussianBlur(sky,(0,0),14)
    slope=(cv2.GaussianBlur(a[:clear],(0,0),12)[clear//2]-cv2.GaussianBlur(a[:clear],(0,0),12)[4]).mean(0)/(clear/2-4)  # goes on getting darker or lighter as it did
    d=np.arange(top,0,-1)[:,None,None]; ext=low-slope*np.minimum(d,160)*.8+grain; t=np.clip(d/40,0,1); up=(sky*(1-t)+ext*t)
    f=70; src=a[-(foot+f):].copy(); src+=a[-60:].mean((0,1))-src[:60].mean((0,1)); t=np.linspace(0,1,f)[:,None,None]; o=np.concatenate([up,a,src[f:]]); q=top+len(a); o[q-f:q]=o[q-f:q]*(1-t)+src[:f]*t
    Image.fromarray(np.clip(o[:,x0:x0+w],0,255).astype(np.uint8)).save(OUT,quality=93,method=6)
tall(128,882,162,160)
