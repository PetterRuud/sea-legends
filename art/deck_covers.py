# Makes game/data/deck/covers.png for "New graphics": where the paintings of the decks hide everything behind them, so that nothing need be drawn there. Small
# pictures of 500x209, one point for 8x8 of the painting: bow, side and stern from left to right, the six states of damage from above. Points at an edge are left out.
# usage, in art: uv run --with numpy,pillow python deck_covers.py        again after every change of the paintings
import re
import numpy as np
from PIL import Image
DATA='../game/data/deck/'; EACH=8; AROUND=8; WIDE,TALL=500,209
# Where guns stand the balusters before them are taken out, see OPENINGS in new_deck.gd.
code=open('../game/src/new_deck.gd').read(); code=code[code.index('const OPENINGS'):code.index('const EDGE')]
holes={kind:[tuple(map(int,r)) for r in re.findall(r'Rect2\((\d+), (\d+), (\d+), (\d+)\)',code[code.index(f'"{kind}"'):].split('\n\t},')[0])] for kind in ('bow','stern')}
out=np.zeros((TALL*6,WIDE*3),np.uint8)
for i,kind in enumerate(('bow','side','stern')):
    for state in range(6):
        solid=np.asarray(Image.open(f'{DATA}{kind}_{state}.webp').convert('RGBA'))[...,3]>=254
        for x,y,w,h in holes.get(kind,[]): solid=solid.copy(); solid[y:y+h,x:x+w]=False
        solid=np.pad(solid,((AROUND,TALL*EACH-solid.shape[0]+AROUND),(AROUND,AROUND)),'edge'); n=np.pad(np.cumsum(np.cumsum(solid,0),1),((1,0),(1,0)))
        ys,xs=np.arange(TALL)*EACH,np.arange(WIDE)*EACH; s=EACH+2*AROUND
        count=n[np.ix_(ys+s,xs+s)]-n[np.ix_(ys,xs+s)]-n[np.ix_(ys+s,xs)]+n[np.ix_(ys,xs)]
        out[state*TALL:(state+1)*TALL,i*WIDE:(i+1)*WIDE]=(count==s*s)*255
        print(kind,state,'%.3f'%(count==s*s).mean())
Image.fromarray(out).save(DATA+'covers.png',optimize=True)
