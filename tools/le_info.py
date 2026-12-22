"""Locate and summarise LE/LX modules embedded in a DOS/4GW executable."""
import struct,sys,re,math,collections
d=open(sys.argv[1],'rb').read()
def ent(b):
    c=collections.Counter(b);n=len(b) or 1
    return -sum(v/n*math.log2(v/n) for v in c.values())
for m in re.finditer(rb'MZ|BW',d):
    o=m.start()
    if o+64>len(d):continue
    last,pages=struct.unpack_from('<HH',d,o+2)
    if last<512 and 0<pages<4000:
        lfa=struct.unpack_from('<I',d,o+0x3c)[0]
        print(f"{m.group().decode()} @ {o:#x} image={pages*512-(512-last if last else 0):#x} e_lfanew={lfa:#x} sig={d[o+lfa:o+lfa+4]!r}")
for m in re.finditer(rb'L[EX]\0\0\0\0\0\0',d):
    h=m.start(); f=struct.unpack_from('<44I',d,h)
    print(f"\n{d[h:h+2].decode()} @ {h:#x} cpu/os={f[2]:#x} flags={f[4]:#x} pages={f[5]} EIP=obj{f[6]}:{f[7]:#x} ESP=obj{f[8]}:{f[9]:#x} pagesz={f[10]:#x} lastpg={f[11]:#x}")
    print(f" fixupsize={f[12]:#x} objtab={f[16]:#x} nobj={f[17]} fixpage={f[26]:#x} fixrec={f[27]:#x} datapages={f[32]:#x} debug={f[38]:#x}/{f[39]:#x}")
    if f[17]>32: continue
    for i in range(f[17]):
        v,b,fl,pi,pn,_=struct.unpack_from('<6I',d,h+f[16]+24*i)
        print(f"  obj{i+1} vsize={v:#x} base={b:#x} flags={fl:#x} pageidx={pi} npages={pn}")
print("file entropy",round(ent(d),3),[round(ent(d[i:i+65536]),1) for i in range(0,len(d),65536)])
