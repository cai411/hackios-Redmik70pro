import mmap, struct, os, sys
D = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"
def files():
    out=[]
    for n in sorted(os.listdir(D)):
        if n.startswith('dyld_shared_cache_arm64e'):
            p=os.path.join(D,n)
            if os.path.isfile(p) and os.path.getsize(p)>100000: out.append(n)
    return out
def scan(name, targets):
    p=os.path.join(D,name); sz=os.path.getsize(p)
    f=open(p,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
    hits={}
    pos=0; needle=b'\xcf\xfa\xed\xfe'
    while True:
        i=m.find(needle,pos,sz)
        if i<0: break
        pos=i+1
        if i%4: continue
        try:
            magic,cputype,cpusub,filetype,ncmds,sizeofcmds,flags,res=struct.unpack_from('<IiiIIIII',m,i)
        except Exception: continue
        if cputype!=0x0100000C: continue
        off=i+32; text=None; path=None
        ok=True
        for _ in range(min(ncmds,300)):
            if off+8>sz: ok=False; break
            cmd,csz=struct.unpack_from('<II',m,off)
            if csz<8: ok=False; break
            if cmd==0x19:
                seg=m[off+8:off+24].rstrip(b'\0').decode('latin1')
                vmaddr,vmsize,fileoff,filesize=struct.unpack_from('<QQQQ',m,off+24)
                if seg=='__TEXT': text=(vmaddr,vmsize,fileoff)
            elif cmd in (0xD,0x1F):
                no=struct.unpack_from('<I',m,off+8)[0]
                s=off+no; e=m.find(b'\0',s,s+400)
                path=m[s:e].decode('latin1')
            off+=csz
        if not ok or not text: continue
        a,sz2,fo=text
        for t in targets:
            if a<=t<a+sz2:
                hits[t]=(path, t-a, a, sz, fo)
    return hits
targets=[0x1bc1563f0,0x1bc155ebc,0x1bc1ca474,0x1bc1ca44c,0x1af3e5fb4,0x1af3ceb60,0x2272ff7f8]
for name in ('dyld_shared_cache_arm64e.15','dyld_shared_cache_arm64e.11','dyld_shared_cache_arm64e.36'):
    h=scan(name,targets)
    for t,v in h.items():
        print('%s %#x -> %s +%#x (text %#x)'%(name,t,v[0],v[1],v[2]))
