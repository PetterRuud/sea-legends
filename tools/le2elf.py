"""Convert the LE module in a DOS/4GW executable to a relocated ELF32 i386 image for analysis.
usage: le2elf.py in.cod out.elf [load offset, e.g. 0x400000]"""
import struct,sys,re,collections
d=open(sys.argv[1],'rb').read()
u=lambda f,o:struct.unpack_from('<'+f,d,o)
for m in re.finditer(rb'LE\0\0\0\0\0\0',d):
    h=m.start()
    if u('H',h+8)[0]==2: break
else: raise SystemExit('no LE module')
# data-page offset is relative to the owning MZ stub, i.e. the one whose e_lfanew lands on the LE
mz=next(m.start() for m in re.finditer(b'MZ',d[:h]) if m.start()+u('I',m.start()+0x3c)[0]==h)
f=u('44I',h); npages,ps,last=f[5],f[10],f[11]; nobj=f[17]; data=mz+f[32]
objs=[u('6I',h+f[16]+24*i) for i in range(nobj)]
shift=int(sys.argv[3],0) if len(sys.argv)>3 else 0
objs=[(v,b+shift,*r) for v,b,*r in objs]
mem=[]
for v,b,fl,pi,pn,_ in objs:
    buf=bytearray(v+ps)
    for k in range(pn):
        pg=pi+k; hi,lo,typ=struct.unpack('>HBB',d[h+f[18]+4*(pg-1):h+f[18]+4*pg])
        num=(hi<<8)|lo
        assert typ==0,(pg,typ)
        n=last if num==npages else ps; o=data+(num-1)*ps
        buf[k*ps:k*ps+n]=d[o:o+n]
    mem.append(buf)
stat=collections.Counter(); bad=0
for i,(v,b,fl,pi,pn,_) in enumerate(objs):
    for k in range(pn):
        pg=pi+k; s,e=u('2I',h+f[26]+4*(pg-1)); p=h+f[27]+s; e=h+f[27]+e
        while p<e:
            src,flg=d[p],d[p+1]; p+=2
            assert flg&3==0 and not flg&4,(hex(p),src,flg)
            if src&0x20: cnt=d[p];p+=1;offs=None
            else: offs=[u('h',p)[0]];p+=2
            if flg&0x40: t,=u('H',p);p+=2
            else: t=d[p];p+=1
            to=0
            if src&15!=2:
                if flg&0x10: to,=u('I',p);p+=4
                else: to,=u('H',p);p+=2
            if src&0x20: offs=u(f'{cnt}h',p);p+=2*cnt
            for so in offs:
                a=k*ps+so; st=src&15; stat[(st,flg)]+=1; tgt=objs[t-1][1]+to
                if st==7: q=struct.pack('<I',tgt)
                elif st==8: q=struct.pack('<I',(tgt-(b+a+4))&0xffffffff)
                elif st==5: q=struct.pack('<H',tgt&0xffff)
                else: bad+=1; print('not applied',hex(b+a),'type',st,'target',hex(tgt)); continue
                if a<0: q=q[-a:]; a=0
                mem[i][a:a+len(q)]=q
        assert p==e
entry=objs[f[6]-1][1]+f[7]
secs=[];out=bytearray(0x1000);ph=b''
names=b'\0.text\0.data\0.bss\0.shstrtab\0'
sh=[b'\0'*40]
for i,(v,b,fl,pi,pn,_) in enumerate(objs):
    fs=min(v,pn*ps); off=len(out); out+=mem[i][:fs]; out+=b'\0'*(-len(out)%4096)
    ex=bool(fl&4)
    ph+=struct.pack('<8I',1,off,b,b,fs,v,5 if ex else 6,0x1000)
    sh.append(struct.pack('<10I',1 if ex else 7,1,6 if ex else 3,b,off,fs,0,0,16,0))
    if v>fs: sh.append(struct.pack('<10I',13,8,3,b+fs,off+fs,v-fs,0,0,16,0))
so=len(out);out+=names;out+=b'\0'*(-len(out)%4)
sh.append(struct.pack('<10I',18,3,0,0,so,len(names),0,0,1,0));shoff=len(out);out+=b''.join(sh)
eh=b'\x7fELF\x01\x01\x01'+b'\0'*9+struct.pack('<HHIIIIIHHHHHH',2,3,1,entry,52,shoff,0,52,32,nobj,40,len(sh),len(sh)-1)
out[:len(eh)]=eh; out[52:52+len(ph)]=ph
open(sys.argv[2],'wb').write(out)
print('entry',hex(entry),'fixups',sum(stat.values()),dict(stat),'unapplied',bad)
