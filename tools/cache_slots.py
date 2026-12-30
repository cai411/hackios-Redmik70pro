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
for slot in (0x18fe29778, 0x18040c8f8, 0x1e01724d8, 0x19df41778):
    h=loc(slot)
    if not h:
        print('%#x unmapped'%slot); continue
    a,s,fo,ip,p=h; off=fo+(slot-a)
    f=open(p,'rb'); f.seek(off); b=f.read(8); f.close()
    v=struct.unpack('<Q',b)[0]
    print('%#x -> %s +%#x prot %d  raw %#018x  (bit62=%d bit63=%d low24=%#x)'%(slot,os.path.basename(p),off,ip,v,(v>>62)&1,(v>>63)&1,v&0xffffff))
