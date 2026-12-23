# python wood.py <name> <seed> <pieces> <reach m> <longest m>: wood that flies off where a ball strikes. Writes work/smoke/<name>_<k>.png, 16 pictures of
# 2 * reach metres, 1/20 s apart.
import os,sys,numpy as np; from PIL import Image,ImageDraw
H=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../work/smoke')
name,seed,n,reach,longest=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]); r=np.random.default_rng(seed); S=1536; T=[.03+.05*k for k in range(16)]; g=9.81
az=r.uniform(0,2*np.pi,n); el=r.beta(1.2,1.6,n)*1.25; sp=reach*r.beta(1.6,2,n)*3.2; v=np.stack([np.cos(az)*np.sin(el)*sp,np.sin(az)*np.sin(el)*sp*.9+reach*.55,np.cos(el)*sp],-1)
L=np.clip(r.pareto(1.9,n)*.12+.10,.1,longest); W=L*r.uniform(.05,.16,n)+.02; a0=r.uniform(0,6.3,n); spin=r.normal(0,9,n); tilt=r.uniform(0,6.3,n); ts=r.normal(0,8,n); base=np.array([[96,62,34],[126,86,50],[168,124,78],[70,44,26],[190,150,104]])[r.choice(5,n,p=[.3,.28,.2,.12,.1])]
for k,t in enumerate(T):
    order=np.argsort(v[:,2])
    acc=np.zeros((S,S,4),np.float32)
    for sub in range(3):
        l=Image.new('RGBA',(S,S),(110,74,42,0)); d=ImageDraw.Draw(l); tt=t+(sub-1)*.006
        for i in order:
            x=v[i]*tt*np.exp(-tt*.4); y=x[1]-.5*g*tt*tt; z=1+x[2]/60; c=np.array([x[0],-y])*z/(2*reach)*S+S/2; an=a0[i]+spin[i]*tt; ln=L[i]*z*(.35+.65*abs(np.cos(tilt[i]+ts[i]*tt))); u=np.array([np.cos(an),np.sin(an)]); w=np.array([-u[1],u[0]]); lit=.55+.5*abs(np.sin(tilt[i]+ts[i]*tt))
            q=S/(2*reach); pts=[c+u*ln/2*q*1.0,c+u*ln*.3*q+w*W[i]/2*q,c-u*ln*.42*q+w*W[i]/2*q*.8,c-u*ln/2*q-w*W[i]*.2*q,c-u*ln*.35*q-w*W[i]/2*q,c+u*ln*.36*q-w*W[i]*.4*q]
            col=tuple(int(min(255,b*lit)) for b in base[i]); d.polygon([tuple(p) for p in pts],fill=col+(255,)); hi=tuple(int(min(255,b*lit*1.35)) for b in base[i]); d.line([tuple(pts[1]),tuple(pts[2])],fill=hi+(255,),width=2)
        q=np.asarray(l,np.float32); acc+=np.dstack([q[...,:3]*q[...,3:]/255,q[...,3]])/3
    al=acc[...,3]; o=np.dstack([np.where(al[...,None]>1,acc[...,:3]/np.maximum(al,1)[...,None]*255,(110,74,42)),al]); Image.fromarray(np.clip(o,0,255).astype(np.uint8)).resize((384,384),Image.LANCZOS).save(f'{H}/{name}_{k:02d}.png')
