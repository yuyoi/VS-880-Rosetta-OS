"""RSP2 (VS-880 recording compressor DSP) disassembler. The code decodes as an SSP1601 / Z89C00 type core.
Open point: instruction form 0x25xx is unknown. Program addresses are for the 3.205B image.
usage: python -I tools/rsp2dis.py v3205b.bin <program 0-3> out.asm"""
import sys,struct,collections
PROG={0:(0xed54a,0xf0b84,0xf0f78),1:(0xeb7e6,0xf0782,0xf0b7c),2:(0xe9940,0xf037c,0xf077a),3:(0xef33e,0xef644,0xef9bc)}
R=['-','X','Y','A','ST','STACK','PC','P','ext0','ext1','ext2','ext3','ext4','ext5','ext6','ext7']
ALU={1:'sub',3:'cmp',4:'add',5:'and',6:'or',7:'eor'}
CC={0:'always',5:'z',7:'n'}
def cond(w):
    c=(w>>4)&15;f=(w>>8)&1
    return '' if c==0 else ('%s=%d'%(CC.get(c,'cc%x'%c),f))
def ri(w):                       # rN with modifier; bit 8 = RAM bank, bits 0-1 reg, 2-3 mode
    n=(w&3)+(4 if w&0x100 else 0);m=(w>>2)&3
    return ('(r%d%s)'%(n,['','+!','-','+'][m]))
def dis(w,nx):
    """-> (size, text, branch target)"""
    o=w>>9;d=(w>>4)&15;s=w&15
    if w==0:return 1,'nop',None
    if w==0x0065:return 1,'ret',None
    if o==0 :return (1,'ld %s,%s'%(R[d],R[s]),None) if w<0x100 else (1,'??',None)
    if o==1:return 1,'ld %s,%s'%(R[d],ri(w)),None
    if o==2:return 1,'ld %s,%s'%(ri(w),R[d]),None
    if o==3:return 1,'ld A,[%03x]'%(w&0x1ff),None
    if o==4:return 2,'ld %s,#%04x'%(R[d],nx),None
    if o==5:return 1,'ld %s,(%s)'%(R[d],ri(w)),None
    if o==6:return 2,'ld %s,#%04x'%(ri(w),nx),None
    if o==7:return 1,'ld [%03x],A'%(w&0x1ff),None
    if o==9:return 1,'ld %s,r%d'%(R[d],(w&3)+(4 if w&0x100 else 0)),None
    if o==10:return 1,'ld r%d,%s'%((w&3)+(4 if w&0x100 else 0),R[d]),None
    if 0x0c<=o<=0x0f:return 1,'ld r%d,#%02x'%((w>>8)&7,w&255),None
    if o==0x24:return 2,'call %s %04x'%(cond(w),nx),nx
    if o==0x25:return 1,'ld %s,(A)'%R[d],None
    if o==0x26:return 2,'bra %s %04x'%(cond(w),nx),nx
    if o==0x48:return 1,'mod %s %s'%(cond(w),['?0','?1','sra','sll','inc','dec','neg','abs'][w&7]),None
    if o==0x4a:return 1,'modf %02x'%(w&255),None
    if o in(0x1b,0x4b,0x5b):
        rj='(r%d%s)'%(4+((w>>4)&3),['','+!','-','+'][(w>>6)&3]);return 1,'%s %s,%s'%({0x1b:'mpys',0x4b:'mpya',0x5b:'mld'}[o],rj,ri(w&0xff)),None
    a=ALU.get(o>>4)
    if a:
        k=o&15
        if k==0:return 1,'%s A,%s'%(a,R[s]),None
        if k==1:return 1,'%s A,%s'%(a,ri(w)),None
        if k==3:return 1,'%s A,[%03x]'%(a,w&0x1ff),None
        if k==4:return 2,'%s A,#%04x'%(a,nx),None
        if k==5:return 1,'%s A,(%s)'%(a,ri(w)),None
        if k==9:return 1,'%s A,r%d'%(a,(w&3)+(4 if w&0x100 else 0)),None
        if k in(12,):return 1,'%s A,#%02x'%(a,w&255),None
    return 1,'??',None
def load(b,p):
    m,c,v=PROG[p];M={}
    for i in range(0xd80):M[i]=struct.unpack_from('>H',b,m+2*i)[0]
    for i in range((v-c)//2):M[0x1d80+i]=struct.unpack_from('>H',b,c+2*i)[0]
    vec=struct.unpack_from('>4H',b,v);return M,vec
def walk(M,ent):
    seen={};todo=list(ent);bad=[]
    while todo:
        pc=todo.pop()
        while pc not in seen:
            if pc not in M:bad.append(pc);break
            n,t,tg=dis(M[pc],M.get(pc+1,0));seen[pc]=(n,t)
            if tg is not None:todo.append(tg)
            if t=='ret' or (t.startswith('bra ') and not cond(M[pc])) or 'ld PC' in t:break
            pc+=n
    return seen,bad
if __name__=='__main__':
    b=open(sys.argv[1],'rb').read();M,vec=load(b,int(sys.argv[2]));seen,bad=walk(M,vec)
    unk=[p for p,(n,t) in seen.items() if '??' in t or '?0' in t or '?1' in t]
    # overlap test: does any 2-word instruction swallow another's start?
    ov=[p for p,(n,t) in seen.items() if n==2 and p+1 in seen]
    print('prog',sys.argv[2],'vectors',['%04x'%x for x in vec],'instr reached',len(seen),'words',sum(n for n,_ in seen.values()),'unknown',len(unk),[('%04x'%p,'%04x'%M[p]) for p in unk[:12]],'overlaps',len(ov),'jumps outside',['%04x'%x for x in bad][:8])
    with open(sys.argv[3],'w') as f:
        last=None
        for p in sorted(seen):
            n,t=seen[p]
            if last is not None and p!=last:f.write('\n')
            f.write('%04x  %04x %s  %s\n'%(p,M[p],'%04x'%M[p+1] if n==2 and p+1 in M else '    ',t));last=p+n
