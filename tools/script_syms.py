"""Recover script-builtin names: `mov edx,handler; mov eax,name; call 0x52d20` in either mov order.
usage: script_syms.py sl.elf > symbols/script_builtins.csv"""
import struct,sys,re
d=open(sys.argv[1],'rb').read(); T,D,RET=0x10000,0xc0000,0x52d20
tx=d[0x1000:0x1000+0xa5b4d]; da=d[0x1000+166*4096:]
calls=0;rows=[]
for m in re.finditer(b'\xe8',tx):
    o=m.start()
    if o+5>len(tx) or T+o+5+struct.unpack_from('<i',tx,o+1)[0]!=RET: continue
    calls+=1; r={}
    w=tx[max(0,o-10):o]
    if len(w)==10 and {w[0],w[5]}=={0xba,0xb8}:
        r[w[0]]=struct.unpack_from('<I',w,1)[0]; r[w[5]]=struct.unpack_from('<I',w,6)[0]
        n=da[r[0xb8]-D:][:64].split(b'\0')[0].decode('latin1'); rows.append((r[0xba],n,T+o))
    else: print('unmatched call',hex(T+o),w.hex(),file=sys.stderr)
print('address,name,registered_at')
for a,n,c in sorted(rows): print(f'{a:#x},{n},{c:#x}')
print('calls',calls,'named',len(rows),'distinct handlers',len({r[0] for r in rows}),'outside code',sum(not T<=r[0]<T+len(tx) for r in rows),file=sys.stderr)
