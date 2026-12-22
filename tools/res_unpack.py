"""Unpack resource leaves. Packed leaf = u16 method, u32 raw size, u32 packed size, stream.
Method 5 is PKWARE DCL 'implode'; method 4 is run-length coding plus copies from earlier output.
usage: res_unpack.py FILE.RES outdir   |   res_unpack.py --check FILES..."""
import struct,sys,os,collections
def tab(rep):
    L=[]
    for b in rep: L+=[b&15]*((b>>4)+1)
    cnt=[0]*14
    for l in L: cnt[l]+=1
    offs=[0]*15
    for i in range(1,14): offs[i+1]=offs[i]+cnt[i]
    sym=[0]*len(L)
    for s,l in enumerate(L):
        if l: sym[offs[l]]=s; offs[l]+=1
    return cnt,sym
LIT=tab([11,124,8,7,28,7,188,13,76,4,10,8,12,10,12,10,8,23,8,9,7,6,7,8,7,6,55,8,23,24,12,11,7,9,11,12,6,7,22,5,7,24,6,11,9,6,7,22,7,11,38,7,9,8,25,11,8,11,9,12,8,12,5,38,5,38,5,11,7,5,6,21,6,10,53,8,7,24,10,27,44,253,253,253,252,252,252,13,12,45,12,45,12,61,12,45,44,173])
LEN=tab([2,35,36,53,38,23]); DST=tab([2,20,53,230,247,151,248])
BASE=[3,2,4,5,6,7,8,9,10,12,16,24,40,72,136,264]; EXT=[0]*8+[1,2,3,4,5,6,7,8]
def explode(s):
    lit,db=s[0],s[1]
    if lit>1 or not 4<=db<=6: raise ValueError('header')
    acc=int.from_bytes(s[2:],'little'); 
    pos=0; buf=s[2:]; n=len(buf)*8; out=bytearray()
    def bits(k):
        nonlocal pos
        if pos+k>n: raise ValueError('eof')
        v=(int.from_bytes(buf[pos>>3:(pos>>3)+4],'little')>>(pos&7))&((1<<k)-1); pos+=k; return v
    def dec(t):
        cnt,sym=t; code=first=idx=0
        for l in range(1,14):
            code|=bits(1)^1; c=cnt[l]
            if code<first+c: return sym[idx+code-first]
            idx+=c; first=(first+c)<<1; code<<=1
        raise ValueError('code')
    while True:
        if bits(1):
            y=dec(LEN); ln=BASE[y]+bits(EXT[y])
            if ln==519: break
            k=2 if ln==2 else db; dist=(dec(DST)<<k)+bits(k)+1
            if dist>len(out): raise ValueError('dist')
            for _ in range(ln): out.append(out[-dist])
        else: out.append(dec(LIT) if lit else bits(8))
    return bytes(out)
def leaves(d):
    for i in range(struct.unpack_from('<H',d)[0]-1):
        r=struct.unpack_from('<14sHHIIh',d,0x1e+28*i)
        if r[3]: yield i,r[0].split(b'\0')[0].decode('latin1'),d[r[3]:r[3]+r[4]]
def expand4(s):
    o=0;out=bytearray()
    while o<len(s):
        c=s[o];o+=1;n=c&31
        if c&32: n=n<<8|s[o];o+=1
        k=c>>6
        if k==0:
            a=s[o]|s[o+1]<<8;o+=2
            if a>=len(out): raise ValueError('offset')
            for i in range(n): out.append(out[a+i])
        elif k==2: out+=s[o:o+n];o+=n
        elif k==3: out+=s[o:o+1]*n;o+=1
        else: raise ValueError('op')
    return bytes(out)
def packed(b): return len(b)>12 and b[:2] in(b'\4\0',b'\5\0') and struct.unpack_from('<I',b,6)[0]+10==len(b)
def unpack(b):
    if not packed(b): return b
    o=(explode if b[0]==5 else expand4)(b[10:]); want,=struct.unpack_from('<I',b,2)
    if len(o)!=want: raise ValueError(f'size {len(o)} != {want}')
    return o
if __name__=='__main__':
    if sys.argv[1]=='--check':
        st=collections.Counter()
        for p in sys.argv[2:]:
            for i,n,b in leaves(open(p,'rb').read()):
                if not packed(b): st['stored']+=1; continue
                try: unpack(b); st['packed ok']+=1
                except ValueError as e: st['FAIL '+str(e)]+=1
        print(dict(st))
    else:
        os.makedirs(sys.argv[2],exist_ok=True)
        for i,n,b in leaves(open(sys.argv[1],'rb').read()):
            safe=''.join(c if c.isalnum() or c in '._-' else '_' for c in n)
            open(os.path.join(sys.argv[2],f'{i:04d}_{safe}'),'wb').write(unpack(b))
