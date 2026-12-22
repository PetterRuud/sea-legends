"""Print archive, index, name and SHA-256 of every unpacked entry, plus size, anchor and pixel hash for images, for game/tests/run.gd.
usage: leaf_hashes.py FILES... > expected.tsv"""
import struct,sys,os,hashlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from res_unpack import leaves,unpack
import sprite
sha=lambda b:hashlib.sha256(b).hexdigest()
for p in sys.argv[1:]:
    for i,n,b in leaves(open(p,'rb').read()):
        d=unpack(b); row=[os.path.basename(p).upper(),i+1,n,sha(d)]
        if sprite.is_sprite(d):
            w,h,px,a=sprite.decode(d); row+=[w,h,*(a or(0,0)),sha(px)]
        print(*row,sep='\t')
