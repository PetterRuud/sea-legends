# The skies of the small pictures of ships and towns, calculated as in the game (game/src/new_sky.gd, game/shaders/sky.gdshader) from its own clouds.
#   uv run --with numpy,pillow,opencv-python-headless python art/ship_skies.py <work folder>
# For each light: the sky behind the ship (render/sky_<name>.png), the round sky that lights it (maps/pano_<name>.png) and the colours of the sea (maps/skies.json).
import json,math,os,re,sys
import numpy as np
from PIL import Image
D=os.path.join(os.path.abspath(sys.argv[1]),''); R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','game',''); os.makedirs(D+'maps',exist_ok=True); os.makedirs(D+'render',exist_ok=True); T=open(R+'src/new_sky.gd').read()
def _table(name):
	s=re.search(r'const %s := \{(.*?)\n\}'%name,T,re.S)[1]; d={}
	for k,v in re.findall(r'(\w+) = (Color8?\([^)]*\)|[-\d.]+)',s):
		d[k]=np.array([float(x) for x in re.findall(r'[\d.]+',v[6 if v.startswith('Color8') else 5:])])/(255 if v.startswith('Color8') else 1) if v.startswith('Color') else float(v)
	return d
TABLES={n:_table(n) for n in ('DAY','LOW_SUN','SUNRISE','TWILIGHT','NIGHT','STORM')}
L=[(float(a),TABLES[b]) for a,b in re.findall(r'\[([\d.]+), ([A-Z_]+)\]',re.search(r'const LOOKS := (.*)',T)[1])]
PATH=[(5,85,-7),(6,90,2.5),(7,98,13),(9,112,38),(13,180,72),(17,248,38),(19,262,13),(20,270,2.5),(21,275,-7)]
HOURS=[6,7,9,13,17,19,20]
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def look(h,storm=0):
	i=max(j for j in range(len(L)-1) if h>=L[j][0]); t=ss(L[i][0],L[i+1][0],h); a,b=L[i][1],L[i+1][1]; now={k:a[k]+(b[k]-a[k])*t for k in a}
	if storm:
		w=dict(TABLES['STORM']); d=now['deck']; d=np.array([.12,.12,.13])+(d+(d@[.2126,.7152,.0722]-d)*.7)*.88
		for k,v in w.items():
			if not isinstance(v,float): w[k]=v*d
		now={k:now[k]+(w[k]-now[k])*storm for k in now}
	return now
def way(c,e): a,b=math.radians(c),math.radians(e); return np.array([math.sin(a)*math.cos(b),math.sin(b),math.cos(a)*math.cos(b)])
def sun_at(h):
	if h<4.7 or h>=21.5: return way(145,24)
	for i in range(len(PATH)-1):
		if h<=PATH[i+1][0] or i==len(PATH)-2:
			t=np.clip((h-PATH[i][0])/(PATH[i+1][0]-PATH[i][0]),0,1); v=way(*PATH[i][1:])*(1-t)+way(*PATH[i+1][1:])*t; return v/np.linalg.norm(v)
def tex(im,u,v):
	h,w=im.shape[:2]; x=u%1*w-.5; y=np.clip(v*h-.5,0,h-1.001); x0=np.floor(x).astype(int); y0=np.floor(y).astype(int); fx=(x-x0)[...,None]; fy=(y-y0)[...,None]; y1=np.minimum(y0+1,h-1)
	return (im[y0,x0%w]*(1-fx)+im[y0,(x0+1)%w]*fx)*(1-fy)+(im[y1,x0%w]*(1-fx)+im[y1,(x0+1)%w]*fx)*fy
def draw(w,h,hour,heading,horizon,focal,weather='few',storm=0,shift=0.0,rows=None):
	"""heading in degrees, horizon in lines of the picture, focal in pixels; shift moves the clouds, in degrees"""
	rows=rows or h; q=look(hour,storm); s=sun_at(hour); I={p:np.asarray(Image.open(R+f'data/sky/{weather}_{p}.webp').convert('RGB'))/255. for p in ('shape','sun_0','sun_1','sun_2')}
	if hour<6: a,b,t=7,0,float(ss(4.3,5.2,hour))
	elif hour>20: a,b,t=7,6,1-float(ss(21,21.9,hour))
	else:
		i=max(j for j in range(6) if hour>=HOURS[j]); a,b=i,i+1; t=min(1,(hour-HOURS[i])/(HOURS[i+1]-HOURS[i]))
	y,x=np.mgrid[0:rows,0:w]; sx=(x+.5-w/2)/focal; sy=np.maximum(horizon-y-.5,0)/focal; r=math.radians(heading)
	d=np.stack([math.sin(r)+math.cos(r)*sx,sy,math.cos(r)-math.sin(r)*sx],-1); d/=np.linalg.norm(d,axis=-1,keepdims=True); up=np.arcsin(np.clip(d[...,1],0,1)); u=np.arctan2(d[...,0],d[...,2])/(2*math.pi)
	c=q['top']+(q['low']-q['top'])*np.exp(-up/.6283*q['gradient'])[...,None]; fs=s[[0,2]]/np.linalg.norm(s[[0,2]]); fd=d[...,[0,2]]/np.linalg.norm(d[...,[0,2]],axis=-1,keepdims=True)
	c=c+q['glow']*(((fd@fs)*.5+.5)**3*np.exp(-up*5))[...,None]
	v=1-np.clip(up/(math.pi/4),.002,.998); u2=u+shift/360; sh=tex(I['shape'],u2,v); la=tex(I[f'sun_{a//3}'][...,a%3:a%3+1],u2,v); lb=tex(I[f'sun_{b//3}'][...,b%3:b%3+1],u2,v)
	li=(la+(lb-la)*t)*1.6; haze=1-np.exp(-sh[...,2:3]*40/q['cloud_haze']); lit=li*q['cloud_sun']+sh[...,1:2]*q['cloud_sky']; away=c+(q['low']-c)*.6; o=c*(1-sh[...,:1])+lit*(1-haze)+away*sh[...,:1]*haze
	if q['stars']>0:
		rng=np.random.default_rng(4); n=int(w*rows/5200); yy=rng.integers(1,rows-1,n); xx=rng.integers(1,w-1,n); m=rng.random(n)**3
		S=np.zeros((rows,w)); S[yy,xx]=.35+.65*m
		import cv2; S=cv2.GaussianBlur(S,(0,0),w/2560*1.3)*(w/2560*1.3)**2*6.3; o=o+(S*(1-ss(0,.75,sh[...,0]))*q['stars']*ss(.02,.2,d[...,1]))[...,None]
	return np.clip(o,0,1),q,s
# name: hour, weather, storm, where the camera looks, clouds turned by
SET={'day':(10.5,'few',0,253,-15),'day2':(10.5,'few',0,253,25),'storm':(13,'many',.85,230,10),'storm2':(13,'storm',.85,230,60),'evening':(20.7,'many',.35,95,-120),'dusk':(20.62,'few',0,95,-118),'dusk2':(20.55,'some',0,95,-60),'night':(23,'some',0,275,30),'night2':(23,'few',0,275,0)}
TINT={'storm':(.70,.98,1.14),'storm2':(.70,.98,1.14),'evening':(.45,.95,1.35),'dusk':(.92,.82,1.18),'dusk2':(.92,.82,1.18)} # nearer to the colours of the original
W_,H_=1280,910
out={}
def ball(hour,weather,storm,head,shift):
	rows=[]; w=256
	S=np.zeros((512,2048,3));
	# eight views of 45 degrees next to each other are enough for a light; straight up is filled with the colour of the top
	f=w/2/math.tan(math.radians(22.5));
	for k in range(8):
		o,q,s=draw(w,600,hour,head-90+22.5+45*k,600,f,weather,storm,shift)
		y=np.arange(512); up=(1-(y+.5)/512)*math.pi/2; c=o[np.clip(600-np.tan(np.minimum(up,1.1))*f*1.0,0,599).astype(int)]; fade=ss(.55,.75,up)[:,None,None]; top=q['top']+(q['low']-q['top'])*np.exp(-up/.6283*q['gradient'])[:,None]; S[:,k*w:(k+1)*w]=c*(1-fade)+top[:,None]*fade
	# the view along the camera (+y in Blender) must be at a quarter of the picture
	return np.concatenate([S,np.repeat(S[-1:],512,0)]),q,s
for n,(hour,we,st,head,shift) in SET.items():
	c=np.array(TINT.get(n,(1,1,1))); P,q,s=ball(hour,we,st,head,shift); P=P*c; Image.fromarray((np.clip(P,0,1)*255).astype(np.uint8)).save(D+f'maps/pano_{n}.png')
	fov,HORIZON=42,.585; f=W_/2/math.tan(math.radians(fov/2)); o,_,_=draw(W_,H_,hour,head,H_*HORIZON,f,we,st,shift,rows=int(H_*HORIZON)+2); full=np.concatenate([o,np.repeat(o[-1:],H_-len(o),0)])*c; Image.fromarray((np.clip(full,0,1)*255).astype(np.uint8)).save(D+f'render/sky_{n}.png')
	r=math.radians(math.degrees(math.atan2(s[0],s[2]))-head); e=math.asin(s[1]); out[n]=dict(sun=[math.sin(r)*math.cos(e),math.cos(r)*math.cos(e),math.sin(e)],**{k:list(map(float,q[k]*c)) for k in ('low','top','deep','mid','shallow','far_colour','foam_colour','glint','cloud_sun')})
json.dump(out,open(D+'maps/skies.json','w'))
