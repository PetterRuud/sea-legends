"""Makes the clouds of the new graphics: the whole horizon in four kinds of weather, each lit from eight places of the sun and moon.
A light ray is followed through a layer of cloud for each pixel. Everything in it is made here from noise; nothing is from the game.
usage: uv run --with torch,numpy,opencv-python-headless python sky.py [folder] [width] [kinds ...]
<kind>_shape.webp: how much cloud (r), light from the sky (g), distance (b, 40 km). <kind>_sun_0-2.webp: light from SUNS, one in each colour.
Left to right is the compass from north over east, 0-360 degrees; bottom to top is 0-45 degrees above the horizon."""
import torch,math,numpy as np,sys,cv2,os
D='mps' if torch.backends.mps.is_available() else 'cpu'
def grad_noise(n,f,seed):   # tileable 3d gradient noise, f cells in n points
    g=torch.Generator().manual_seed(seed); v=torch.randn(f,f,f,3,generator=g); v=v/v.norm(dim=-1,keepdim=True); p=torch.arange(n)/n*f; i=p.long(); u=p-i; s=u*u*u*(u*(u*6-15)+10); o=torch.zeros(n,n,n)
    for a in (0,1):
        for b in (0,1):
            for c in (0,1):
                w=(s if a else 1-s)[:,None,None]*(s if b else 1-s)[None,:,None]*(s if c else 1-s)[None,None,:]; q=v[(i+a)%f][:,(i+b)%f][:,:,(i+c)%f]
                o+=w*(q[...,0]*(u-a)[:,None,None]+q[...,1]*(u-b)[None,:,None]+q[...,2]*(u-c)[None,None,:])
    return o
def worley(n,f,seed):
    g=torch.Generator().manual_seed(seed); pt=torch.rand(f,f,f,3,generator=g); p=torch.arange(n)/n*f; i=p.long(); u=p-i; best=torch.full((n,n,n),9.)
    for a in (-1,0,1):
        for b in (-1,0,1):
            for c in (-1,0,1):
                q=pt[(i+a)%f][:,(i+b)%f][:,:,(i+c)%f]; best=torch.minimum(best,(q[...,0]+a-u[:,None,None])**2+(q[...,1]+b-u[None,:,None])**2+(q[...,2]+c-u[None,None,:])**2)
    return 1-best.sqrt().clamp(0,1)
N=96
def norm(x): return (x-x.min())/(x.max()-x.min())
per=norm(sum(grad_noise(N,4*2**k,k+1)*.55**k for k in range(4))); w=[worley(N,f,20+f) for f in (4,8,16,32)]
wf=w[0]*.55+w[1]*.28+w[2]*.17; shape=((per*.75+.25)-(1-wf)*.65)/(1-(1-wf)*.65); shape=norm(shape.clamp(0,1)).to(D); fine=norm(w[1]*.5+w[2]*.3+w[3]*.2).to(D); wide=norm(sum(grad_noise(N,3*2**k,50+k)*.5**k for k in range(3))[:,:,0]).to(D)
def tri(t,p):   # p in tiles
    p=(p%1)*N; i=p.long(); f=p-i; f=f*f*(3-2*f); i%=N; j=(i+1)%N; r=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): r=r+t[(j if a else i)[...,0],(j if b else i)[...,1],(j if c else i)[...,2]]*(f[...,0] if a else 1-f[...,0])*(f[...,1] if b else 1-f[...,1])*(f[...,2] if c else 1-f[...,2])
    return r
def bi(t,p):
    p=(p%1)*N; i=p.long(); f=p-i; f=f*f*(3-2*f); i%=N; j=(i+1)%N
    return t[i[...,0],i[...,1]]*(1-f[...,0])*(1-f[...,1])+t[j[...,0],i[...,1]]*f[...,0]*(1-f[...,1])+t[i[...,0],j[...,1]]*(1-f[...,0])*f[...,1]+t[j[...,0],j[...,1]]*f[...,0]*f[...,1]

# compass direction and height of the sun, sunrise to sunset, and of the moon. sky.gdshader and new_sky.gd know the same ones.
SUNS=[(90,3),(98,14),(112,38),(180,72),(248,38),(262,14),(270,3),(145,38)]
#            cover, how uneven that is, base and top in km, how solid, and how much of the layer is cloud at most
KINDS=dict(few=(.46,1.5,1.,3.1,9.,.62),some=(.62,1.5,1.,3.1,9.,.62),many=(.80,1.5,1.,3.2,9.,.62),storm=(.95,.9,.6,2.5,5.,.93))
UP=45.
class Layer:
    def __init__(s,cover,uneven,lo,hi,ext,full): s.cover,s.uneven,s.lo,s.hi,s.ext,s.full=cover,uneven,lo,hi,ext,full
    def density(s,p,detail=True):
        h=(p[...,2]-s.lo)/(s.hi-s.lo); c=bi(wide,p[...,:2]/26+torch.tensor([.9,.1],device=D)); c=((c-.5)*s.uneven+s.cover).clamp(0,1); top=.25+.75*c
        g=(h/.07).clamp(0,1)*(1-((h/top-.35)/.65).clamp(0,1)**1.6); f=tri(shape,p/torch.tensor([5.2,5.2,4.2],device=D)); d=(f*g-(1-c*s.full)).clamp(min=0)/s.full
        if detail: d=(d-(1-tri(fine,p/1.15))*.20*(1-d.clamp(0,1))).clamp(min=0)
        return d.clamp(0,1)*(h>0)*(h<1)
    def march(s,az,el,steps=110):   # -> alpha, ambient, distance, light of each sun
        d=torch.stack([torch.cos(el)*torch.sin(az),torch.cos(el)*torch.cos(az),torch.sin(el)],-1); up=torch.sin(el).clamp(min=.012); R=6371.; t=lambda h:-R*up+torch.sqrt((R*up)**2+2*R*h+h*h)
        t0,t1=t(s.lo),torch.minimum(t(s.hi),t(s.lo)+16); dt=(t1-t0)/steps; T=torch.ones_like(az); A,Z=torch.zeros_like(az),torch.zeros_like(az); L=[torch.zeros_like(az) for _ in SUNS]; suns=[]
        for a,e in SUNS:
            a,e=math.radians(a),math.radians(max(e,6)); v=torch.tensor([math.cos(e)*math.sin(a),math.cos(e)*math.cos(a),math.sin(e)],device=D,dtype=torch.float32); mu=(d*v).sum(-1); hg=lambda g:(1-g*g)/(1+g*g-2*g*mu)**1.5; suns.append((v,.62+.18*hg(.55)+.1*hg(-.2)))
        for k in range(steps):
            q=t0+dt*(k+.5); p=d*q[...,None]; p=torch.cat([p[...,:2],(p[...,2:]+q[...,None]**2/(2*R))],-1); r=s.density(p); m=(r>.002)&(T>.004)
            if not m.any(): continue
            pm,rm=p[m],r[m]; h=((pm[...,2]-s.lo)/(s.hi-s.lo)).clamp(0,1); a=1-torch.exp(-r*s.ext*dt.clamp(max=.25)); w=(T*a)[m]
            for i,(v,ph) in enumerate(suns):
                o=0
                for j,l in enumerate((.05,.13,.27,.5,.95)): o=o+s.density(pm+v*l,j<2)*(.09,.11,.18,.3,.5)[j]
                L[i][m]+=w*(torch.exp(-o*s.ext*.62)*.8+torch.exp(-o*s.ext*.14)*.36)*(1-.55*torch.exp(-rm*s.ext*.55))*ph[m]
            A[m]+=w*(.35+.65*h); Z[m]+=w*q[m]; T=T*(1-a)
        return torch.stack([1-T,A,Z/(1-T).clamp(min=1e-3)]+L,-1).cpu()
def paint(im,rad):   # the look of a painting: each pixel takes the calmest of eight sectors around it. All layers follow the same one.
    t=torch.from_numpy(im.astype(np.float32)).permute(2,0,1).to(D)[None]; n=t.shape[1]; y,x=torch.meshgrid(torch.arange(-rad,rad+1.),torch.arange(-rad,rad+1.),indexing='ij'); g=torch.exp(-(x*x+y*y)/(2*(rad*.55)**2)); a=torch.atan2(y,x); num=0; den=0
    p=torch.nn.functional.pad(torch.nn.functional.pad(t,(rad,rad,0,0),mode='circular'),(0,0,rad,rad),mode='replicate')
    for k in range(8):
        w=g*torch.clamp(torch.cos(a-k*math.pi/4),min=0)**4; w[rad,rad]=g[rad,rad]; w=(w/w.sum()).to(D)[None,None].repeat(n,1,1,1); c=torch.nn.functional.conv2d
        m=c(p,w,groups=n); v=(c(p*p,w,groups=n)-m*m).clamp(min=0)[:,[0,1,3,5,7,9]].sum(1,keepdim=True); q=1/(1+(v*72)**4); num=num+m*q; den=den+q
    return (num/den)[0].permute(1,2,0).cpu().numpy()
def make(kind,width,folder):
    H=width//8; az=torch.arange(width)/width*2*math.pi; el=torch.linspace(math.radians(UP),0,H); l=Layer(*KINDS[kind]); out=[]
    for y in range(0,H,32):
        e,a=torch.meshgrid(el[y:y+32],az,indexing='ij'); out.append(l.march(a.to(D),e.to(D)))
    im=torch.cat(out).numpy(); im[...,2]=np.minimum(im[...,2]/40,1); im[...,3:]/=1.6; im=paint(im,3 if width>3000 else 2); os.makedirs(folder,exist_ok=True)
    save=lambda n,q:cv2.imwrite(f'{folder}/{kind}_{n}.webp',(np.clip(np.dstack(q[::-1]),0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,101])  # above 100: without loss. The colours are three different things, and WebP blurs colours otherwise
    save('shape',[im[...,0],im[...,1],im[...,2]]); s=[im[...,3+i] for i in range(8)]+[im[...,0]*0]
    for i in range(3): save(f'sun_{i}',s[3*i:3*i+3])
    print(kind,im.reshape(-1,im.shape[2]).max(0).round(2),flush=True)
if __name__=='__main__':
    a=sys.argv[1:]
    for k in a[2:] or KINDS: make(k,int(a[1]) if len(a)>1 else 4608,a[0] if a else os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/data/sky'))
