"""List (or extract) the ISO9660 tree of a MODE1/2352 raw .bin image."""
import struct,sys,os
f=open(sys.argv[1],'rb'); out=sys.argv[2] if len(sys.argv)>2 else None
def sec(n): f.seek(n*2352+16); return f.read(2048)
def rd(l,s): return b''.join(sec(l+i) for i in range((s+2047)//2048))[:s]
p=sec(16); print('volume',p[40:72],'created',p[813:830],'sectors',struct.unpack_from('<I',p,80)[0], 'bin sectors',os.path.getsize(sys.argv[1])/2352)
def walk(l,s,path):
    b=rd(l,s);i=0
    while i<len(b):
        n=b[i]
        if n==0: i=(i//2048+1)*2048; continue
        e,=struct.unpack_from('<I',b,i+2); z,=struct.unpack_from('<I',b,i+10); fl=b[i+25]; nm=b[i+33:i+33+b[i+32]]
        t=b[i+18:i+24]
        if nm not in(b'\0',b'\1'):
            q=path+'/'+nm.decode('latin1').split(';')[0]
            if fl&2: walk(e,z,q)
            else:
                print(z,q,f'{1900+t[0]}-{t[1]:02}-{t[2]:02}')
                if out:
                    dst=os.path.normpath(out+q)
                    if not dst.startswith(os.path.normpath(out)+os.sep): raise SystemExit('bad path')
                    os.makedirs(os.path.dirname(dst),exist_ok=True); open(dst,'wb').write(rd(e,z))
        i+=n
r=p[156:190]; walk(struct.unpack_from('<I',r,2)[0],struct.unpack_from('<I',r,10)[0],'')
