"""VS-880 (SH-1) disassembler: recursive descent + pointer/prologue seeds, PC-relative literals resolved.
usage: python -I tools/shdis.py img.bin out.asm out.pkl     (img is mapped at address 0)"""
import sys,struct,pickle,collections
import capstone as C
def run(b):
    md=C.Cs(C.CS_ARCH_SH,C.CS_MODE_SH2|C.CS_MODE_BIG_ENDIAN)
    N=len(b);u32=lambda a:struct.unpack_from('>I',b,a)[0];u16=lambda a:struct.unpack_from('>H',b,a)[0]
    s8=lambda v:v-256 if v&128 else v
    ins={};lit={};calls=collections.defaultdict(set);xref=collections.defaultdict(set);funcs=set();dat=set()
    def one(a):
        w=u16(a)
        r=next(md.disasm(b[a:a+2],a),None)
        return w,(r.mnemonic+' '+r.op_str).strip() if r else None
    def walk(start):
        todo=[start]
        while todo:
            pc=todo.pop();regs={};stop=None
            while 0<=pc<N-1 and pc not in ins and pc not in dat:
                w,t=one(pc)
                if t is None:break
                ins[pc]=t;h=w>>12;nx=stop
                if h==13:                                   # mov.l @(d,pc),rn
                    e=((pc+4)&~3)+(w&255)*4
                    if e+4<=N:
                        v=u32(e);lit[pc]=(e,v,4);xref[v].add(pc);regs[(w>>8)&15]=v;dat.update((e,e+2))
                elif h==9:                                  # mov.w @(d,pc),rn
                    e=pc+4+(w&255)*2
                    if e+2<=N:
                        v=u16(e);v=v-65536 if v&32768 else v;lit[pc]=(e,v&0xffffffff,2);xref[v&0xffffffff].add(pc);regs[(w>>8)&15]=v&0xffffffff;dat.add(e)
                elif (w>>8)==0xC7:                          # mova
                    e=((pc+4)&~3)+(w&255)*4;lit[pc]=(e,e,0);xref[e].add(pc)
                elif w&0xF0FF==0x400B or w&0xF0FF==0x402B:  # jsr/jmp @rn
                    v=regs.get((w>>8)&15)
                    if v is not None and v<N and not v&1:
                        calls[v].add(pc);todo.append(v)
                        if w&0xff==0x0B:funcs.add(v)
                    if w&0xff==0x2B:stop=1
                elif h==11 or h==10:                        # bsr/bra
                    d=w&0xfff;d=d-4096 if d&2048 else d;v=pc+4+d*2
                    if 0<=v<N:
                        calls[v].add(pc);todo.append(v)
                        if h==11:funcs.add(v)
                    if h==10:stop=1
                elif (w>>8) in(0x89,0x8B,0x8D,0x8F):
                    v=pc+4+s8(w&255)*2
                    if 0<=v<N:calls[v].add(pc);todo.append(v)
                elif w in(0x000B,0x002B):stop=1
                pc+=2
                if nx:break
    walk(0x410)
    funcs.add(0x410)
    for i in range(0,0x400,4):
        v=u32(i)
        if 0x400<=v<N and not v&1:funcs.add(v);walk(v)
    # prologue seeds: sts.l pr,@-r15 (4F22) / mov.l rN,@-r15 runs right after rts+slot or a pool
    for rnd in range(3):
        for a in range(0x400,N-4,2):
            if a in ins or a in dat:continue
            w=u16(a)
            if (w&0xFF0F==0x2F06 and u16(a+2) in(0x4F22,0x4F12) or w&0xFF0F==0x2F06 and u16(a+2)&0xFF0F==0x2F06 or w==0x4F22) and (a-2 not in ins or True):
                k=a
                ok=0
                for j in range(12):
                    if k>=N-2:break
                    if one(k)[1] is None:ok=-99
                    k+=2;ok+=1
                if ok>0:funcs.add(a);walk(a)
        for a,(e,v,s) in list(lit.items()):                  # function pointers in literals
            if s==4 and 0x400<=v<N-2 and not v&1 and v not in ins and v not in dat and (v-2 in ins or v-2 in dat):
                w=u16(v)
                if w&0xFF0F==0x2F06 or w in(0x4F22,):funcs.add(v);walk(v)
    return ins,lit,dict(calls),dict(xref),funcs,dat
def cstr(b,a):
    if not 0x400<=a<len(b):return None
    e=b.find(b'\0',a,a+80)
    if e-a<3:return None
    s=b[a:e]
    return s.decode('latin1') if all(32<=c<127 for c in s) else None
if __name__=='__main__':
    b=open(sys.argv[1],'rb').read();r=run(b);ins,lit,calls,xref,funcs,dat=r
    pickle.dump(r,open(sys.argv[3],'wb'))
    with open(sys.argv[2],'w') as f:
        last=None
        for a in sorted(ins):
            if last is not None and a!=last+2:f.write('\n')
            if a in funcs:f.write('\n; ---- sub_%06x  (%d callers)\n'%(a,len(calls.get(a,()))))
            elif a in calls:f.write('loc_%06x:\n'%a)
            s='%06x  %04x  %s'%(a,struct.unpack_from('>H',b,a)[0],ins[a])
            if a in lit:
                e,v,_=lit[a];c=cstr(b,v);s=s.ljust(48)+' ; =%08x%s'%(v,'  "%s"'%c if c else '')
            f.write(s+'\n');last=a
    print(sys.argv[1],'insns',len(ins),'funcs',len(funcs),'code bytes',hex(2*len(ins)),'literals',len(lit))
