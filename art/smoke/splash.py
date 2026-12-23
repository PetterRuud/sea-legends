# python splash.py <name> <height m> <spread> <seed> <amount>: a shot into the sea. Writes work/smoke/<name>_<k>.npy (light from the right, the left, above,
# below, behind and before; how much is covered), 24 pictures of 512 x 640, W x 1.25 W metres, the water line at 1/10 from below.
import os,sys,numpy as np; from scipy.ndimage import gaussian_filter as blur
H=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../work/smoke')
name,height,spread,seed,amount=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5]); rng=np.random.default_rng(seed); g=9.81
W=height*1.15; PX,PY=512,640; T=2*np.sqrt(2*height/g); N=int(260000*amount)
def fingers(n,count,vmax,lean,thick,late,part):
    # strands of water, slow at the foot, fast at the tip
    az=rng.uniform(0,2*np.pi,n); le=np.abs(rng.normal(0,lean,n)) ; v=vmax*rng.beta(3,2.2,n)*(1-.55*np.clip(le/1.2,0,1)); w=rng.dirichlet(np.ones(n)*3.5); k=rng.choice(n,count,p=w)
    u=rng.beta(1.15,1.0,count)**.8; d=np.stack([np.sin(le)*np.cos(az),np.sin(le)*np.sin(az),np.cos(le)],-1)[k]; bend=rng.normal(0,.10,(n,3))[k]*(u[:,None]**2)
    s=v[k]*u; vel=d*s[:,None]+bend*s[:,None]+rng.normal(0,thick,(count,3))*(0.35+u[:,None]); p0=np.stack([np.cos(az)[k],np.sin(az)[k],0*u],-1)*rng.uniform(0,.05*height,count)[:,None]*(.4+lean); t0=late+rng.uniform(0,.10,count)*T*.5
    # the strand is wavy
    f=rng.uniform(4,11,n)[k]; ph=rng.uniform(0,6.3,n)[k]; vel[:,0]+=np.sin(u*f+ph)*.035*vmax*u; vel[:,1]+=np.cos(u*f*1.1+ph)*.035*vmax*u
    return p0,vel,t0,np.full(count,part)
V=np.sqrt(2*g*height)
A=[fingers(34,int(N*.42),V,.10*spread,.013*V,.05*T,0),fingers(40,int(N*.30),V*.72,.34*spread,.016*V,0,0),fingers(70,int(N*.13),V*.5,.85*spread,.03*V,0,1),fingers(20,int(N*.15),V*.85,.20*spread,.06*V,.04*T,2)]
p0,vel,t0,part=(np.concatenate([a[i] for a in A]) for i in range(4)); size=rng.pareto(2.6,len(t0))+.4
def at(t):
    s=np.clip(t-t0,0,None)[:,None]; drag=np.where(part==2,1.6,.25)[:,None]; q=(1-np.exp(-drag*s))/drag; x=p0+vel*q; x[:,2]-=.5*g*np.where(part==2,.4,.92)*s[:,0]**2; return x,s[:,0]>0
frames=[.02+1.03*(k/23)**1.15 for k in range(24)]
for fi,ft in enumerate(frames):
    t=ft*T; x,on=at(t); on&=x[:,2]>-.02; G=72; ext=np.array([[-W/2,W/2],[-W/2,W/2],[0,W]])
    ix=((x-ext[:,0])/(ext[:,1]-ext[:,0])*G).astype(int); ok=on&((ix>=0)&(ix<G)).all(1); m=size*np.where(part==2,.5,1); tone=np.random.default_rng(1).uniform(.62,1.12,len(size)); D=np.zeros((G,G,G)); np.add.at(D,tuple(ix[ok].T),m[ok]); D=blur(D,.8)*260000/N*(.10)/ (G/72)
    L=[]
    for ax,rev in ((0,1),(0,0),(2,1),(2,0),(1,1),(1,0)): # light from the right, left, above, below, behind (+y), before
        E=np.flip(D,ax) if rev else D; E=np.cumsum(E,ax)-E*.5; E=np.flip(E,ax) if rev else E; L.append(.66*np.exp(-E*.17)+.24*np.exp(-E*.012)+.06)
    L=np.stack(L,-1); light=L[tuple(ix[ok].T)]*tone[ok][:,None]; vis=(L[...,5][tuple(ix[ok].T)]/.96)**2.2+.05
    img=np.zeros((3,PY,PX,8)); sh=.014
    for k in range(5):
        y,_=at(t+sh*(k/4-.5)); y=y[ok]; q=part[ok]; px=((y[:,0]/W+.5)*PX+rng.uniform(-.5,.5,len(y))).astype(int); py=(PY*.9-y[:,2]/W*PX+rng.uniform(-.5,.5,len(y))).astype(int); good=(px>=0)&(px<PX)&(py>=0)&(py<PY)&(y[:,2]>-.02)
        for lay in range(3):
            c=good&((q==2) if lay==2 else (q!=2)&((size[ok]>1.1) if lay==1 else (size[ok]<=1.1))); w=(m[ok][c]*[1,1.0,1.2][lay]/5)[:,None]; idx=py[c]*PX+px[c]; vw=w*vis[c][:,None]; val=np.concatenate([light[c]*vw,w,vw],1)
            for ch in range(8): img[lay,...,ch]+=np.bincount(idx,val[:,ch],PX*PY).reshape(PY,PX)
    for lay,sg in enumerate((.6,1.5,7)): img[lay]=blur(img[lay],(sg,sg,0))
    s=img.sum(0)*260000/N; dens=s[...,6]; al=1-np.exp(-dens*.85); out=np.zeros((PY,PX,7),np.float32); out[...,:6]=s[...,:6]/np.maximum(s[...,7],1e-6)[...,None]*al[...,None]; out[...,6]=al
    np.save(f'{H}/{name}_{fi:02d}.npy',out)
