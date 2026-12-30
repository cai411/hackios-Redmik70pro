import struct, os
D = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"
def files():
    out=[os.path.join(D,'dyld_shared_cache_arm64e')]
    for n in sorted(os.listdir(D)):
        if n.startswith('dyld_shared_cache_arm64e.'):
            p=os.path.join(D,n)
            if os.path.isfile(p): out.append(p)
    return out
maps=[]
for p in files():
    f=open(p,'rb'); h=f.read(0x40); f.close()
    if h[:7]!=b'dyld_v1': continue
    moff=struct.unpack_from('<I',h,0x10)[0]; mcnt=struct.unpack_from('<I',h,0x14)[0]
    if not moff or not mcnt: continue
    f=open(p,'rb'); f.seek(moff); raw=f.read(mcnt*32); f.close()
    for i in range(mcnt):
        a,s,fo,mp,ip=struct.unpack_from('<QQQII',raw,i*32)
        if s: maps.append((a,s,fo,ip,p))
def loc(va):
    hits=[m for m in maps if m[0]<=va<m[0]+m[1]]
    return hits[-1] if hits else None
def cstr(va, n=160):
    h=loc(va)
    if not h: return '<unmapped>'
    a,s,fo,ip,p=h; off=fo+(va-a)
    f=open(p,'rb'); f.seek(off); b=f.read(n); f.close()
    return b.split(b'\0')[0].decode('utf-8','replace')
for va in (0x1e657db50, 0x1bc173055, 0x1e657dc10):
    print('%#x: %r'%(va, cstr(va)))
print()
slide=0x1ff34000
for name,va in (('pc',0x1dc08a3f0),('f0',0x1dc089ebc),('f1',0x1dc0fe474),('f2',0x1cf319fb4),('f3',0x1cf302b60),('f4',0x1dc0fe44c),('f5',0x2472337f8)):
    u=va-slide
    h=loc(u)
    print('%s %#012x -> %#012x %s'%(name,va,u,(os.path.basename(h[4])+' +%#x'%(h[2]+(u-h[0]))) if h else '<outside cache>'))
