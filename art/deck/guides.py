# Layout guides for bow and stern, drawn from numbers only; nothing of the original's art. 16:9, 576 units wide, 270 rows (the lowest 70 are spare floor)
from PIL import Image,ImageDraw
import math
K=2; S=2000/576*K; Y=S*1.2; W,H=2000*K,1125*K; G=(0,255,0)
WALL,BEAM,TOP,POST,FLOOR,ROPE,SAIL,IRON=(84,58,36),(108,74,44),(158,112,66),(64,44,28),(190,130,74),(120,92,56),(225,215,190),(120,120,125)
def new():
    global im,d; im=Image.new('RGB',(W,H),G); d=ImageDraw.Draw(im)
P=lambda p:[((x+128)*S,y*Y) for x,y in p]
poly=lambda p,c:d.polygon(P(p),fill=c); line=lambda p,c,w:d.line(P(p),fill=c,width=int(w*S),joint='curve')
rect=lambda x0,y0,x1,y1,c:poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],c)
def ell(x,y,rx,ry,c): a,b=P([(x-rx,y-ry),(x+rx,y+ry)]); d.ellipse([*a,*b],fill=c)
def baluster(x,t,b,w,c=BEAM):
    h=b-t; poly([(x-w*.45,t),(x+w*.45,t),(x+w*.3,t+h*.18),(x+w*.35,t+h*.35),(x+w*.7,t+h*.68),(x+w*.5,t+h*.88),(x+w*.8,b),(x-w*.8,b),(x-w*.5,t+h*.88),(x-w*.7,t+h*.68),(x-w*.35,t+h*.35),(x-w*.3,t+h*.18)],c)
def bow():
    new(); m=lambda p:[(320-x,y) for x,y in p]
    for f in (lambda p:p,m):
        line(f([(160,56),(97,85)]),ROPE,1.1); line(f([(97,86),(78,100)]),ROPE,1.1); line(f([(78,99),(22,140)]),ROPE,1.); line(f([(78,102),(29,140)]),ROPE,1.); x,y=f([(78,100)])[0]; ell(x,y,3.2,3,IRON); line(f([(119,88),(136,139)]),ROPE,1.)
        line(f([(158,157),(142,163),(124,172),(104,188)]),(120,70,40),4.5); line(f([(158,164),(140,174),(124,188)]),(105,62,36),4)
    rect(87,83.5,233,86.5,BEAM); poly([(96,86),(118,87.5),(142,86.5),(160,91),(178,86.5),(202,87.5),(224,86),(212,89.5),(202,88),(190,91),(178,89),(160,95),(142,89),(130,91),(118,88),(108,89.5)],SAIL)
    rect(157.5,52,162.5,118,BEAM); poly([(153,117),(167,117),(171,122),(171,139),(149,139),(149,122)],POST); rect(155,138,167,190,BEAM); rect(155,138,157,190,POST)
    rect(-128,186,448,270,FLOOR)
    for y in range(190,270,7): rect(-128,y,448,y+.5,(160,106,58))
    for f in (lambda p:p,m):
        poly(f([(-128,158),(0,149),(47,146),(44,165),(41.5,187),(20,192),(-128,232)]),WALL)
        for q in (.3,.6): line(f([(-128,158+74*q),(20,148+44*q),(43,147+40*q)]),(66,45,28),.7)
        poly(f([(-128,150),(0,141.5),(45,138),(160,138),(160,146.5),(45,146.5),(0,150),(-128,159)]),BEAM); poly(f([(-128,150),(0,141.5),(45,138),(160,138),(160,140.5),(45,140.5),(0,144),(-128,153)]),TOP)
        for x in (66,104,143): x,_=f([(x,0)])[0]; baluster(x,146.5,192,6.2); ell(x,191,9,2.6,BEAM)
    im.resize((2000,1125),3).save('bow_guide.png')
def stern():
    new(); D=lambda x:abs(x-160)
    top=lambda x:129+.00127*max(0,D(x)-55)**2; low=lambda x:152+.00184*max(0,D(x)-22)**2; fl=lambda x:171+.0019*max(0,D(x)-22)**2
    X=list(range(-128,449,4)); poly([(x,min(fl(x),269)) for x in X]+[(448,270),(-128,270)],FLOOR)
    for k in range(1,9): line([(160+(x-160)*(1+k*.0),fl(x)+k*9) for x in X],(160,106,58),.5)
    for x in [160+s*(33+i*17) for s in (-1,1) for i in range(12)]:
        if fl(x)<268: baluster(x,low(x)-2,fl(x)+3,4.2)
    poly([(x,top(x)) for x in X]+[(x,low(x)) for x in X[::-1]],BEAM); poly([(x,top(x)) for x in X]+[(x,top(x)+(low(x)-top(x))*.28) for x in X[::-1]],TOP); line([(x,top(x)+(low(x)-top(x))*.7) for x in X],POST,1.2)
    rect(138,127,182,180,POST); rect(143,133,177,178,WALL); rect(158,133,162,178,POST); rect(135,126,185,131,TOP)
    for s in (-1,1): f=lambda p:[(160+s*(x-160),y) for x,y in p]; line(f([(140,127),(133,115),(126,114),(119,124),(110,125),(104,121)]),BEAM,4.5); line(f([(103,128),(140,128)]),BEAM,2.5)
    def lantern(x,b,h,w):
        t=b-h; rect(x-.8,b-h*.12,x+.8,b,IRON); poly([(x-w*.55,b-h*.12),(x+w*.55,b-h*.12),(x+w*.9,b-h*.68),(x-w*.9,b-h*.68)],(235,205,120))
        for q in (-.9,-.3,.3,.9): line([(x+q*w,b-h*.68),(x+q*w*.6,b-h*.12)],IRON,.9)
        poly([(x-w*1.1,b-h*.67),(x+w*1.1,b-h*.67),(x+w*.6,b-h*.82),(x-w*.6,b-h*.82)],IRON); ell(x,b-h*.9,w*.25,h*.09,IRON); ell(x,b-h*.12,w*.6,1.6,IRON)
    lantern(160,127,55,9); lantern(40,135,36,7); lantern(280,135,36,7)
    im.resize((2000,1125),3).save('stern_guide.png')
bow(); stern()
