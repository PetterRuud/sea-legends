"""Parse RES/ANR directories. Header 26 bytes, then 32-byte entries (layout inferred, checked below)."""
import struct,sys,collections,os,glob
ext=collections.Counter();size=collections.Counter();badf=0
for p in sys.argv[1:]:
    d=open(p,'rb').read(); n,=struct.unpack_from('<H',d,0); name=d[2:16].split(b'\0')[0].decode('latin1')
    es=[];o=0x1a+4
    for i in range(n):
        e=d[i*26:(i+1)*26]
        nm=e[2:16] if i==0 else e[0:0]
        es.append(e)
    # each record: name[14] kind u16 count u16 offset u32 size u32 id i16 (28 bytes) starting at 0x1e
    recs=[];o=0x1e
    for i in range(n-1):
        r=struct.unpack_from('<14sHHIIh',d,o); recs.append((r[0].split(b'\0')[0].decode('latin1'),*r[1:])); o+=28
    leaf=[r for r in recs if r[3]]
    end=max((r[3]+r[4] for r in leaf),default=0)
    s=sorted((r[3],r[4]) for r in leaf); over=sum(a+b>c for (a,b),(c,_) in zip(s,s[1:]))
    ok=end==len(d) and not over and all(r[3]>=0 for r in leaf); badf+=not ok
    for r in leaf:
        x=os.path.splitext(r[0])[1] or '(none)'; ext[x]+=1;size[x]+=r[4]
    print(f"{os.path.basename(p):14} n={n:5} leaves={len(leaf):5} end={end} file={len(d)} overlaps={over} {'OK' if ok else '??'}")
print('not fully covered',badf)
for k,v in ext.most_common(45): print(k,v,size[k])
