"""VS-880 OS update SMFs -> image.  F0 41 00 7C 12 | 00 00 00 PP | 4 nibbles offset | 7-bit packed data | ck F7
The result is a plain image, address 0 = file offset 0. Same bytes as Roland's Zip update.
usage: python -I tools/decode_upd.py <folder> <file prefix> <out.bin>"""
import glob,os,sys
def vlq(b,i):
    v=0
    while True:
        c=b[i];i+=1;v=(v<<7)|(c&127)
        if c<128:return v,i
def unpack7(b):
    o=bytearray()
    for g in range(0,len(b),8):
        s=b[g:g+8];t=s[-1]
        for k,x in enumerate(s[:-1]):o.append(x|(0x80 if t&(0x40>>k) else 0))
    return o
def decode(folder,pre):
    img=bytearray();seen=bytearray();n=0;bad=0;ctrl=[]
    fs=[f for f in os.listdir(folder) if f.lower().startswith(pre.lower()) and f.lower().endswith('.mid')]
    fs.sort(key=lambda p:int(p.rsplit('-',1)[1].split('.')[0]))
    for f in fs:
        b=open(os.path.join(folder,f),'rb').read();i=0
        while True:
            i=b.find(b'\xf0',i)
            if i<0:break
            l,j=vlq(b,i+1);m=b[j:j+l];i=j+l
            if m[:4]!=b'\x41\x00\x7c\x12':continue
            if sum(m[4:-1])&127:bad+=1
            a,body=m[4:8],m[8:-2]
            if a[:3]!=b'\0\0\0':ctrl.append((f,a.hex(),bytes(body)));continue
            at=a[3]*0x10000+(body[0]<<12|body[1]<<8|body[2]<<4|body[3])
            d=unpack7(body[4:]);e=at+len(d)
            if len(img)<e:img.extend(b'\xff'*(e-len(img)));seen.extend(b'\0'*(e-len(seen)))
            img[at:e]=d;seen[at:e]=b'\1'*len(d);n+=1
    return bytes(img),bytes(seen),n,bad,ctrl
if __name__=='__main__':
    img,seen,n,bad,ctrl=decode(sys.argv[1],sys.argv[2]);open(sys.argv[3],'wb').write(img)
    print(sys.argv[3],n,'msgs',hex(len(img)),'bad checksums',bad,'bytes not sent',seen.count(0))
    print('  ',ctrl[1][2],ctrl[2][1:],ctrl[-1])
