"""Makes the textures of the ships in game/data/ships: the wood of the hulls from the free ship models of Poly Haven (CC0), canvas and flags from scratch.
usage: uv run --with numpy,pillow,scipy python ships_paint.py <folder with the Poly Haven models>"""
import sys,os,math,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import gaussian_filter
P=sys.argv[1]; O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/data/ships/'); rng=np.random.default_rng(7)
def save(a,n,q=90): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(O+n+'.webp',quality=q,method=6); print(n,a.shape,os.path.getsize(O+n+'.webp')//1024,'KB')
def pics(model,part):
    r=lambda k:np.asarray(Image.open(f'{P}/{model}/textures/{model}_{part}_{k}_2k.jpg').convert('RGB')).astype(np.float32)/255
    c,n,a=r('diff'),r('nor_gl'),r('arm'); return c*(.35+.65*a[...,:1]),n   # the corners into which little light falls are darker already
c,n=pics('dutch_ship_large_01','hull'); save(c,'dutch_colour'); save(n,'dutch_normal',94)
# The five pictures of the pinnace in one, see atlas() in ships.py.
C=np.zeros((2048,4096,3),np.float32); N=C.copy()
for k,p in enumerate(['hull','aft','details','deck','interior']):
    c,n=pics('ship_pinnace',p)
    if not k: C[:,:2048],N[:,:2048]=c,n; continue
    k-=1; h=lambda a:a.reshape(1024,2,1024,2,3).mean((1,3)); y,x=k//2*1024,2048+k%2*1024; C[y:y+1024,x:x+1024],N[y:y+1024,x:x+1024]=h(c),h(n)
f=lambda a:np.asarray(Image.fromarray((a*255).astype(np.uint8)).resize((3072,1536),Image.LANCZOS)).astype(np.float32)/255
save(f(C),'pinnace_colour'); save(f(N),'pinnace_normal',94)
def noise(size,cells,seed):
    r=np.random.default_rng(seed); a=np.zeros((size,size),np.float32); much=1
    for c in cells:
        g=np.pad(r.random((c,c)),((0,1),(0,1)),'wrap'); t=np.arange(size)/size*c; i=t.astype(int); u=t-i; u=u*u*(3-2*u); a+=much*((g[i][:,i]*(1-u)+g[i][:,i+1]*u)*(1-u[:,None])+(g[i+1][:,i]*(1-u)+g[i+1][:,i+1]*u)*u[:,None]); much*=.55
    return (a-a.min())/(a.max()-a.min())
# Canvas: cloths sewn together, stains, the lines of the reefs. In alpha the noise by which it is torn, stretched downwards.
S=1024; y,x=np.mgrid[0:S,0:S]/S; cloths=11; u=x*cloths%1; seam=np.exp(-(np.minimum(u,1-u)/.035)**2)
tone=np.repeat(rng.random(cloths),math.ceil(S/cloths))[:S][None]; stain=noise(S,[3,6,12,24,48],1); weave=noise(S,[128,256],2); run=gaussian_filter(rng.random((S,S)),(60,1.5),mode='wrap'); run=(run-run.min())/(run.max()-run.min())
v=.90+.05*(tone-.5)-.17*np.clip(stain-.42,0,1)*1.5-.10*(run-.5)-.20*seam+.05*(weave-.5)-.10*np.exp(-((y-1)/.05)**2)-.06*np.exp(-(y/.03)**2)
for k in (.12,.24): v-=.10*np.exp(-((y-k)/.004)**2)+.18*np.exp(-((y-k-.012)/.010)**2)*(np.abs(x*44%1-.5)<.09)
c=v[...,None]*np.array([1,.975,.925])-np.clip(stain-.5,0,1)[...,None]*np.array([.02,.07,.16]); a=noise(S,[5,11,23,47],3); a=(np.argsort(np.argsort(a.ravel()))/a.size).reshape(S,S)
Image.fromarray((np.clip(np.dstack([c,a]),0,1)*255).astype(np.uint8)).save(O+'canvas.webp',quality=90,method=6,exact=True)
# The flags as the game counts them: none, pirates, England, Spain, the Netherlands, France; three beside each other, two rows.
W,H=512,320; K=4; w,h=W*K,H*K; new=lambda c:Image.new('RGB',(w,h),c); white,red,blue=(236,232,222),(168,22,24),(24,42,112); F=[new(white),new((22,21,22))]
f=new(blue); d=ImageDraw.Draw(f)
for s in (1,-1): m=(w/2,h/2); d.line([(m[0]-w*s,m[1]-h),(m[0]+w*s,m[1]+h)],fill=white,width=int(h*.17))
d.rectangle([w/2-h*.165,0,w/2+h*.165,h],fill=white); d.rectangle([0,h/2-h*.165,w,h/2+h*.165],fill=white); d.rectangle([w/2-h*.10,0,w/2+h*.10,h],fill=red); d.rectangle([0,h/2-h*.10,w,h/2+h*.10],fill=red); F.append(f)
f=new((222,176,50)); d=ImageDraw.Draw(f); d.rectangle([0,0,w,h*.28],fill=red); d.rectangle([0,h*.72,w,h],fill=red) # as in the original: red and yellow, with arms near the pole
box=lambda x0,y0,x1,y1,c:d.rectangle([w*.26+h*x0,h*y0,w*.26+h*x1,h*y1],fill=c); box(-.12,.375,.12,.582,red); d.pieslice([w*.26-h*.12,h*.48,w*.26+h*.12,h*.68],0,180,fill=red)
for x in (-.075,0,.075): box(x-.022,.415 if x else .395,x+.022,.60,(222,176,50))
box(-.075,.50,.075,.60,(222,176,50)); box(-.018,.545,.018,.60,red); box(-.10,.335,.10,.362,red); [d.ellipse([w*.26+h*(x-.022),h*.30,w*.26+h*(x+.022),h*.344],fill=red) for x in (-.08,-.027,.027,.08)]
F.append(f); f=new(white); d=ImageDraw.Draw(f); d.rectangle([0,0,w,h/3],fill=(176,30,34)); d.rectangle([0,h*2/3,w,h],fill=(30,58,140)); F.append(f)
f=new((240,237,228)); d=ImageDraw.Draw(f); gold=(196,146,34)
def lily(x,y,s):
    e=lambda cx,cy,rx,ry:d.ellipse([x+(cx-rx)*s,y+(cy-ry)*s,x+(cx+rx)*s,y+(cy+ry)*s],fill=gold); d.polygon([(x,y-s),(x+.26*s,y-.35*s),(x+.12*s,y+.2*s),(x-.12*s,y+.2*s),(x-.26*s,y-.35*s)],fill=gold)
    for q in (1,-1): pts=[(.10,.22),(.22,-.10),(.48,-.42),(.74,-.36),(.80,-.10),(.62,.06),(.60,-.12),(.46,-.10),(.34,.22)]; d.polygon([(x+q*a*s,y+b*s) for a,b in pts],fill=gold); d.polygon([(x+q*a*s,y+b*s) for a,b in [(.06,.3),(.30,.36),(.40,.62),(.20,.56),(.04,.44)]],fill=gold)
    d.rectangle([x-.42*s,y+.18*s,x+.42*s,y+.31*s],fill=gold); d.polygon([(x-.12*s,y+.3*s),(x+.12*s,y+.3*s),(x,y+.9*s)],fill=gold)
for j in range(4):
    for i in range(6): lily(w*(i+.5+(.5 if j%2 else 0))/6.0,h*(j+.5)/4,h*.085)
F.append(f); A=np.zeros((2*H,3*W,3),np.float32); fibre=noise(1024,[8,16,64,256],5)[:H,:W]
for k,f in enumerate(F): a=np.asarray(f.resize((W,H),Image.LANCZOS)).astype(np.float32)/255; A[k//3*H:k//3*H+H,k%3*W:k%3*W+W]=a*(.86+.2*fibre[...,None])
save(A,'flags',92)
