"""Recover script-builtin names: `mov edx,handler; mov eax,name; call 0x52d20`.
usage: script_syms.py sl.elf > symbols/script_builtins.csv"""
import struct,sys,re
d=open(sys.argv[1],'rb').read(); T,D,RET=0x10000,0xc0000,0x52d20
tx=d[0x1000:0x1000+0xa5b4d]; da=d[0x1000+166*4096:]
calls=0;rows=[]
for m in re.finditer(b'\xe8',tx):
    o=m.start()
    if o+5>len(tx) or T+o+5+struct.unpack_from('<i',tx,o+1)[0]!=RET: continue
    calls+=1; w=tx[max(0,o-64):o]
    # The last `mov edx,<code address>` and `mov eax,<data address>` before the call;
    # the compiler sometimes schedules other instructions in between.
    def last(op,lo,hi):
        for i in range(len(w)-5,-1,-1):
            if w[i]==op and lo<=(v:=struct.unpack_from('<I',w,i+1)[0])<hi: return v
    h,s=last(0xba,T,T+len(tx)),last(0xb8,D,D+len(da))
    if h and s: rows.append((h,da[s-D:][:64].split(b'\0')[0].decode('latin1'),T+o))
    else: print('unmatched call',hex(T+o),w.hex(),file=sys.stderr)
print('address,name,registered_at')
for a,n,c in sorted(rows): print(f'{a:#x},{n},{c:#x}')
print('calls',calls,'named',len(rows),'distinct handlers',len({r[0] for r in rows}),'outside code',sum(not T<=r[0]<T+len(tx) for r in rows),file=sys.stderr)
