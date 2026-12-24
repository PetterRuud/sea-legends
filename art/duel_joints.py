# Sets the joints in game/data/duel/men.json, along which the two of a sword fight are bent between two pictures (game/src/duel_man.gd). It works on the pictures that the port
# has painted from the player's own files, so it can only run where the game has been played; only the places of the joints come into the repository.
#   uv run --with numpy,pillow,scipy,torch python duel_joints.py <folder of the pictures, "fencers/1" in that of the player> <4 the hero, 0 to 3 the opponents> [3,7,12 or none]
# 1. The pictures that are named get joints anew: one that has joints is bent as the game bends it, until it lies on the one without. The nearest three are tried.
# 2. Where the free hand and its fingers are is seen by their colour.
# 3. All joints of the figure are moved a little until every step of its moves, bent both ways, lies on its picture as well as it can.
# The first few of each figure were set by hand. "hard" in men.json names the steps that look wrong between their pictures all the same: they change at once, as in the original.
import torch,json,sys,io,struct,os,numpy as np,torch.nn.functional as T
from PIL import Image
from scipy import ndimage as nd
torch.set_num_threads(4); FOLDER,who=sys.argv[1:3]; ANEW=[int(i) for i in sys.argv[3].split(',')] if len(sys.argv)>3 and sys.argv[3]!='none' else []
PATH=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/data/duel/men.json'); MEN=json.load(open(PATH)); W,H=320,176
DROPPED={('4',75),('4',80),('4',81),('3',40),('3',65),('3',66)}  # the sword is not in the hand
def picture(i):  # colours times alpha at the size of the original, hilt and point, colours at four times its size
    d=open(os.path.join(FOLDER,'%s_%02d.bin'%(who,i)),'rb').read(); l,t,w,h=struct.unpack('<4i',d[:16]); n=struct.unpack('<i',d[32:36])[0]; c=np.asarray(Image.open(io.BytesIO(d[36:36+n])).convert('RGBA')).astype(np.float32)/255
    o=np.zeros((H*4+400,W*4+400,4),np.float32); o[t:t+h,l:l+w]=c; o=o[:H*4,:W*4]; return torch.tensor(o.reshape(H,4,W,4,4).mean((1,3))).permute(2,0,1),np.array(struct.unpack('<4f',d[16:32])),o
MOVES=MEN['moves'][who]; USED=sorted({i for m in MOVES for i in m}|{0}); ALL={i:picture(i) for i in USED}; P={i:v[0] for i,v in ALL.items()}; BLADE={i:v[1] for i,v in ALL.items() if v[1].any()}; ok=[i for i in USED if P[i][3].sum()>1500]
def blur(x,s):
    r=int(3*s+.5); g=torch.exp(-.5*(torch.arange(-r,r+1)/s)**2); g=g/g.sum(); k=x.shape[1]; x=T.conv2d(T.pad(x,(r,r,0,0)),g.view(1,1,1,-1).expand(k,1,1,-1),groups=k); return T.conv2d(T.pad(x,(0,0,r,r),mode='replicate'),g.view(1,1,-1,1).expand(k,1,-1,1),groups=k)
LEVELS=((6.,4,60,2.0),(3.,3,60,1.2),(1.2,2,60,.6)); SOFT=[{i:blur(P[i][None],s)[0] for i in ok} for s,_,_,_ in LEVELS]  # how soft, how far apart the places are, how often, how fast
BONES=[(1,2,13.),(1,0,15.),(3,4,7.),(4,5,6.),(7,8,7.),(8,9,6.),(9,10,5.),(2,11,11.),(11,12,9.),(2,13,11.),(13,14,9.),(3,7,11.)]; IA,IB,TH=(torch.tensor([b[k] for b in BONES]) for k in range(3)); TALL=torch.tensor([1.,1.2]); STIFF=torch.tensor([3.,3.,.6,.6,.6,.6,.6,.6,.6,.6,.6,1.])
def field(M,S,p):  # as place_in in game/shaders/duel_man.gdshader
    a,b,u,v=M[:,IA],M[:,IB],S[:,IA],S[:,IB]; d=b-a; L=(d**2).sum(-1).clamp(min=.25); e=v-u; q=p[None,:,None]-a[:,None]; al=(q*d[:,None]).sum(-1)/L[:,None]; si=(q[...,1]*d[:,None,:,0]-q[...,0]*d[:,None,:,1])/L[:,None].sqrt()
    far=((q-al.clamp(0,1)[...,None]*d[:,None])**2).sum(-1).add(1e-6)/TH**2; w=(far+.05)**-2.2; E=(e**2).sum(-1).clamp(min=.25).sqrt(); n=torch.stack([-e[...,1],e[...,0]],-1)/E[...,None]; return ((u[:,None]+al[...,None]*e[:,None]+si[...,None]*n[:,None])*w[...,None]).sum(2)/w.sum(2,keepdim=True)
def at(img,p): return T.grid_sample(img,(p/torch.tensor([W/2.,H/2.])-1)[:,:,None],align_corners=False,padding_mode='border')[...,0]
BOX={}
for i in ok: ys,xs=torch.nonzero(P[i][3]>.3,as_tuple=True); BOX[i]=(max(int(xs.min())-8,0),max(int(ys.min())-8,0),min(int(xs.max())+9,W),min(int(ys.max())+2,H))
def grid(i,st): x0,y0,x1,y1=BOX[i]; y,x=torch.meshgrid(torch.arange(y0+.5*st,y1,st),torch.arange(x0+.5*st,x1,st),indexing='ij'); return torch.stack([x,y],-1).reshape(-1,2)
def lens(J): return ((J[:,IA]-J[:,IB])**2).sum(-1).add(1).sqrt()
def off(lv,a,b,S,M):  # how badly the picture a lies on b, and b on a
    s,st,_,_=LEVELS[lv]; e=0
    for f,t,F,G in ((a,b,S,M),(b,a,M,S)): g=grid(t,st); q=at(SOFT[lv][f][None],field(G[None],F[None],g*TALL)/TALL); c=SOFT[lv][t][:,g[:,1].long().clamp(0,H-1),g[:,0].long().clamp(0,W-1)][None]; e=e+((q-c)**2).sum(1).add(1e-4).sqrt().mean()*.5
    return e,((lens(M[None])/lens(S[None])).log()**2*STIFF).sum()
def middle(i): ys,xs=torch.nonzero(P[i][3]>.5,as_tuple=True); return torch.stack([xs.float().mean(),ys.float().mean()])
def solve(t,f,S):
    J0=S+middle(t)-middle(f); J=J0.clone().requires_grad_(True); hold=torch.tensor(BLADE[t][:2],dtype=torch.float32) if t in BLADE and (who,t) not in DROPPED else None
    for lv,(_,_,n,lr) in enumerate(LEVELS):
        o=torch.optim.Adam([J],lr=lr)
        for k in range(n):
            for q in o.param_groups: q['lr']=lr*(1-.8*k/n)
            o.zero_grad(); e,r=off(lv,f,t,S*TALL,J*TALL); L=e+r*.02+(((J-J0)*TALL)**2).sum(-1).mean()*2e-5
            if hold is not None: L=L+(((J[5]-hold)*TALL)**2).sum().add(1).sqrt()*.0025
            L.backward(); o.step()
    with torch.no_grad(): return J.detach(),float(off(2,f,t,S*TALL,J*TALL)[0])
def hand(i,J):  # wrist and finger ends of the free one
    o=ALL[i][2]; r,g,b=o[...,0],o[...,1],o[...,2]; m=(o[...,3]>.6)&(r>.42)&(r>g*1.22)&(g>b)&(r-b>.14)&(g>r*.42)&(b>r*.22); m=nd.binary_opening(nd.binary_closing(m.reshape(H,4,W,4).mean((1,3))>.5)); y,x=np.mgrid[:H,:W]; m&=(x-J[0][0])**2+((y-J[0][1])*1.2)**2>=121; L,n=nd.label(m); A=np.array([1,1.2]); best=None
    for k in range(1,n+1):
        q=np.argwhere(L==k)[:,::-1]+.5; d=np.linalg.norm((q-J[9])*A,axis=1)
        if len(q)<12 or d.min()>11 or np.linalg.norm((q-J[5])*A,axis=1).min()<4 and np.linalg.norm((J[5]-J[9])*A)>8: continue
        if best is None or d.min()<best[0]: best=d.min(),q
    if best is None: return None
    q=best[1]; e=np.linalg.norm((q-J[8])*A,axis=1); w=q[e<=np.percentile(e,12)].mean(0); d=np.linalg.norm((q-w)*A,axis=1); return None if d.max()>30 else torch.tensor(np.stack([w,q[d>=np.percentile(d,93)].mean(0)]),dtype=torch.float32)
known={i:torch.tensor(j,dtype=torch.float32).view(15,2) for i,j in enumerate(MEN['joints'].get(who,[])) if j and i in ok and i not in ANEW}; assert known,'the joints of a few pictures have to be there'
small=lambda i,by: at(SOFT[1][i][None],(torch.stack(torch.meshgrid(torch.arange(2.,W,4),torch.arange(2.,H,4),indexing='xy'),-1).reshape(-1,2)+by)[None])
while len(known)<len(ok):
    best=[]
    for t in ok:
        if t not in known: best+=[(float((small(f,middle(f)-middle(t))-small(t,torch.zeros(2))).abs().sum()/(P[f][3].sum()+P[t][3].sum())),t,f) for f in known]
    t=min(best)[1]; tried=[(solve(t,f,known[f]),f) for _,_,f in sorted(b for b in best if b[1]==t)[:3]]; (J,e),f=min(tried,key=lambda q:q[0][1]); known[t]=J; print(t,'from',f,'%.3f'%e,flush=True)
seen={i:hand(i,known[i].numpy().astype(float)) for i in ok}; J0=torch.stack([known[i] for i in ok]); ix={i:n for n,i in enumerate(ok)}
for i,h in seen.items():
    if h is not None: J0[ix[i],9:11]=h
J=J0.clone().requires_grad_(True); steps=list({tuple(sorted(s)) for m in MOVES for s in zip([0]+m,m+[0]) if s[0]!=s[1] and s[0] in ix and s[1] in ix}); o=torch.optim.Adam([J],lr=.5); g=np.random.default_rng(0); ROUNDS=40
for r in range(ROUNDS):
    for q in o.param_groups: q['lr']=.5*(1-.8*r/ROUNDS)
    order=g.permutation(len(steps))
    for k in range(0,len(steps),12):
        o.zero_grad(); L=((J-J0)**2).sum()*1.5e-5
        for a,b in (steps[n] for n in order[k:k+12]): e,s=off(1 if r<ROUNDS*.6 else 2,a,b,J[ix[a]]*TALL,J[ix[b]]*TALL); L=L+e+s*.006
        for i in ok:
            if i in BLADE and (who,i) not in DROPPED: L=L+(((J[ix[i],5]-torch.tensor(BLADE[i][:2]))*TALL)**2).sum().add(1).sqrt()*.0004
            if seen[i] is not None: L=L+(((J[ix[i],9:11]-seen[i])*TALL)**2).sum(-1).add(1).sqrt().sum()*.0004
        L.backward(); o.step()
with torch.no_grad(): print('worst steps:',sorted(((round(float(off(2,a,b,J[ix[a]]*TALL,J[ix[b]]*TALL)[0]),3),a,b) for a,b in steps),reverse=True)[:20])
out=[]
for i in range(len(MEN['joints'].get(who,[])) or max(USED)+1):
    q=J[ix[i]].detach().numpy().astype(float) if i in ix else None
    if q is not None and i in BLADE: q[6]=BLADE[i][2:]
    out.append([] if q is None else [int(v) if v==int(v) else v for v in (round(float(x)*2)/2 for x in q.ravel())])
MEN['joints'][who]=out; c=lambda x:json.dumps(x,separators=(',',':'))
open(PATH,'w').write('{\n"moves": {\n'+',\n'.join('"%s": %s'%(k,c(v)) for k,v in MEN['moves'].items())+'\n},\n"joints": {\n'+',\n'.join('"%s": [\n%s\n]'%(k,',\n'.join(c(q) for q in v)) for k,v in MEN['joints'].items())+'\n},\n"hard": %s,\n"blades": %s\n}\n'%(c(MEN['hard']),c(MEN['blades'])))
