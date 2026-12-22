"""Print archive, index, name and SHA-256 of every unpacked entry, for game/tests/run.gd.
usage: leaf_hashes.py FILES... > expected.tsv"""
import struct,sys,os,hashlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from res_unpack import leaves,unpack
for p in sys.argv[1:]:
    d=open(p,'rb').read()
    for i,n,b in leaves(d):
        flag=d[2+28*(i+1)+13]
        h='unsupported' if flag and b[:2]!=b'\5\0' else hashlib.sha256(unpack(b)).hexdigest()
        print(os.path.basename(p).upper(),i+1,n,h,sep='\t')
