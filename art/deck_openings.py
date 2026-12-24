# Makes game/data/deck/openings.webp for "New graphics": the rails at the bow and the stern without the balusters that stand in front of a gun, in each
# state of damage, from the paintings of the decks that deck.py makes. Only the pieces that differ are in it; new_deck.gd puts them over the painting.
# usage, in art: uv run --with numpy,pillow python deck_openings.py
import numpy as np
from PIL import Image, ImageDraw
DATA='../game/data/deck/'; MARGIN=16   # around each piece, the same as the painting, so that no edge shows
# The balusters: the middle, half the width of what goes, where the rail above ends and the foot below, half of what a stump may lean to, where clean
# wood may be taken from, how far to the side, and the first state in which it is broken.
OPEN={'bow':[(1348,61,1211,1622,61,(110,146),3),(1613,61,1211,1622,61,(-146,-110),3),(2388,61,1211,1622,61,(110,146),4),(2651,61,1211,1622,61,(-146,-110),5)],
      'stern':[(1419,33,1262,1532,36,(-64,-54),5),(1536,33,1240,1514,36,(-64,-54),5),(2464,33,1240,1514,60,(54,64),3),(2582,33,1262,1532,40,(54,64),3)]}
BEAM={1613:(1700,1),2388:(2301,-1)}   # behind these a rail of the bowsprit runs down to the deck: where all of it is in sight, and to which side
KEEP={('bow',5,2651):(0,4000),('stern',5,1419):(1428,4000),('stern',3,2464):(0,2440)}   # broken wood that lies in front of the baluster and stays: from where to where
smooth=lambda v,s:np.stack([np.convolve(np.pad(c,3*s,'edge'),np.exp(-np.linspace(-3,3,6*s+1)**2/2)/np.exp(-np.linspace(-3,3,6*s+1)**2/2).sum(),'valid') for c in v.T],1)
def read(view,state): i=np.asarray(Image.open(f'{DATA}{view}_{state}.webp').convert('RGBA')).astype(np.float32); return np.dstack([i[...,:3]*i[...,3:]/255,i[...,3]])   # premultiplied
def line(i,x,half,start,step):
    """The edge of the wood, seen from the middle of the gaps beside a baluster: a curve through what is found, without what does not lie on it."""
    xs=np.array([*range(x-half-32,x-half-2),*range(x+half+3,x+half+33)]); ys=[]
    for q in xs:
        y=start
        while i[y,q,3]>127: y+=step
        ys.append(y-step*(i[y,q,3]/255))
    ys=np.array(ys); ok=np.ones(len(xs),bool)
    for _ in range(9): f=np.polyfit(xs[ok]-x,ys[ok],1 if half>50 else 2); d=np.abs(np.polyval(f,xs-x)-ys); ok=d<=max(np.sort(d)[len(d)//2],1.5)
    return lambda q:np.polyval(f,np.asarray(q,float)-x)
def at(i,x,y):
    """The painting at whole x and any y."""
    a=np.floor(y).astype(int); t=(y-a)[...,None]; return i[a,x]*(1-t)+i[a+1,x]*t
def fill(i,line_,x,half,y0,y1,shifts):
    """Clean wood from beside the baluster, along the edge of the wood, fitted to what is left and right of it."""
    xs=np.arange(x-half,x+half+1); ys=np.arange(y0,y1); X,Y=np.meshgrid(xs,ys); best=None
    for d in range(*shifts):
        s=at(i,X+d,Y+line_(X+d)-line_(X)); l=(i[y0:y1,x-half-3:x-half].mean(1)-s[:,:3].mean(1)); r=(i[y0:y1,x+half+1:x+half+4].mean(1)-s[:,-3:].mean(1)); e=np.abs(l).mean()+np.abs(r).mean()
        if best is None or e<best[0]: best=(e,s,l,r)
    _,s,l,r=best; l[:,3]=r[:,3]=0; t=((xs-xs[0])/(xs[-1]-xs[0]))[None,:,None]
    fit=lambda e:smooth(e,3)[:,None]
    soft=np.clip((half-np.abs(xs-x))/8,0,1)[None,:,None]; return np.clip(s+(fit(l)*(1-t)+fit(r)*t)*(s[...,3:]/255),0,255)*soft+i[y0:y1,x-half:x+half+1]*(1-soft)
def whole(i,x,half,top,foot,shifts):
    """The opening in the deck without damage."""
    o=i.copy(); low=line(i,x,half,foot-20,-1); high=line(i,x,half,top-14,1); xs=np.arange(x-half,x+half+1); y0=int(min(low(xs)))-4
    o[int(max(high(xs)))-3:y0,xs[0]:xs[-1]+1]=0
    f=fill(i,low,x,half,y0,foot,shifts); w=np.clip((foot-np.arange(y0,foot))/8,0,1)[:,None,None]; o[y0:foot,xs[0]:xs[-1]+1]=f*w+i[y0:foot,xs[0]:xs[-1]+1]*(1-w)
    for q in xs:   # the lower edge of the rail above, from the nearest place beside
        s=x-half-4-(q-xs[0])%24 if q<x else x+half+4+(xs[-1]-q)%24; a=int(high(q))-8; n=np.arange(a,a+16); o[a+16:y0-40,q]=0; o[n,q]=at(i,np.full(16,s),n+float(high(s)-high(q)))
    if x in BEAM:   # the part of the rail that the baluster hid, moved along it
        c,side=BEAM[x]; edge=lambda q:next(y for y in range(1300,1540) if i[y,q,3]>127); k=(edge(c+24)-edge(c-24))/48; X=np.arange(x-half,x+half+1)
        for q in X[::-side]:
            if (q-x-side*half)*side>0: continue
            d=side*30
            while o[1300:1530,q+d,3].max()<200: d+=side*4
            y=np.arange(1320,int(low(q))); s=at(o,np.full(len(y),q+d),np.clip(y+k*d,0,int(low(q+d))-2)); s[y+k*d>low(q+d)-3]=0; o[y,q]=s
    return o,low,high
def opened(i,zero,o,low,high,x,half,top,foot,lean,joined,keep):
    """And in one with damage: the wood above stays as it is; a stump goes with all that hangs on it."""
    xs=np.arange(x-half,x+half+1); r=i.copy(); y0=int(min(low(xs)))-4; a=int(min(high(xs)))-8
    if joined:
        d=np.abs(i[a:y0,xs[0]:xs[-1]+1]-zero[a:y0,xs[0]:xs[-1]+1]).max(2)<=24; d[14+int(max(high(xs))-min(high(xs))):]=True
        r[a:y0,xs[0]:xs[-1]+1]=np.where(d[...,None],o[a:y0,xs[0]:xs[-1]+1],i[a:y0,xs[0]:xs[-1]+1])
    else:
        b=(x-lean-20,top-60,x+lean+21,y0+2); m=Image.fromarray((i[b[1]:b[3],b[0]:b[2],3]>0).astype(np.uint8)*255); m=m.copy(); ImageDraw.floodfill(m,(x-b[0],y0-6-b[1]),128)
        g=np.asarray(m)==128; g[:,:20]=g[:,-20:]=False; ys=np.where(g.any(1))[0]; t=b[1]+ys[0]
        for y,q in zip(*np.where(g)): r[b[1]+y,b[0]+q]=o[b[1]+y,b[0]+q] if abs(b[0]+q-x)<=half else 0
        if x in BEAM: r[t-3:y0,xs[0]:xs[-1]+1]=o[t-3:y0,xs[0]:xs[-1]+1]
    s=o[y0:foot,xs[0]:xs[-1]+1]; mine=i[y0:foot,xs[0]:xs[-1]+1]
    if keep: d=np.abs(mine-zero[y0:foot,xs[0]:xs[-1]+1]).max(2); d=np.asarray(Image.fromarray((d>20).astype(np.uint8)*255).resize(d.shape[::-1]))/255.; d=smooth(smooth(d,2).T,2).T[...,None]; d=np.clip(d*2-.5,0,1)*((xs>=keep[0])&(xs<=keep[1]))[None,:,None]; s=s*(1-d)+mine*d
    r[y0:foot,xs[0]:xs[-1]+1]=s; return r
if __name__=='__main__':
    pieces=[]; placed=[]
    for view,all_ in OPEN.items():
        zero=read(view,0); decks=[read(view,k) for k in range(6)]
        for x,half,top,foot,lean,shifts,broken in all_:
            o,low,high=whole(zero,x,half,top,foot,shifts); side=max(half,lean)+MARGIN; y0,y1=top-20-MARGIN,foot+MARGIN; known=[]
            for k in range(6):
                r=o if k==0 else opened(decks[k],zero,o,low,high,x,half,top,foot,lean,k<broken,KEEP.get((view,k,x))); p=r[y0:y1,x-side:x+side+1]
                same=next((n for n,q in known if np.abs(q-p).mean()<1 and np.abs(q-p).max()<48),None)
                if same is None: same=len(pieces); pieces.append(p); known.append((same,p))
                placed.append((view,x,k,same,x-side,y0))
    # in rows, the higher ones first
    order=sorted(range(len(pieces)),key=lambda n:-pieces[n].shape[0]); W=2048; x=y=h=0; where={}
    for n in order:
        a,b=pieces[n].shape[:2]
        if x+b>W: x=0; y+=h; h=0
        where[n]=(x,y); x+=b; h=max(h,a)
    sheet=np.zeros((y+h,W,4),np.float32)
    for n,(a,b) in where.items(): p=pieces[n]; sheet[b:b+p.shape[0],a:a+p.shape[1]]=p
    c=np.where(sheet[...,3:]>0,sheet[...,:3]*255/np.maximum(sheet[...,3:],1),0); Image.fromarray(np.dstack([c,sheet[...,3:]]).clip(0,255).round().astype(np.uint8)).save(DATA+'openings.webp',quality=90,method=6,exact=False)
    print(sheet.shape,'for OPENINGS in new_deck.gd: the middle of the baluster, then for each state x and y in the sheet; size and place of each piece')
    for view,all_ in OPEN.items():
        for x,half,top,foot,lean,*_ in all_: s=[where[n] for v,q,k,n,*_ in placed if v==view and q==x]; print(view,x,'rect',(x-max(half,lean)-MARGIN,top-20-MARGIN,2*(max(half,lean)+MARGIN)+1,foot-top+20+2*MARGIN),'in',s)
