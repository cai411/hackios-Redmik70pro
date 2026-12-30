import mmap, struct, os
from capstone import *
D=r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"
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
def cstr(va,n=80):
    h=loc(va)
    if not h: return None
    a,s,fo,ip,p=h
    f=open(p,'rb'); f.seek(fo+(va-a)); b=f.read(n); f.close()
    try: return b.split(b'\0')[0].decode('utf-8')
    except Exception: return None
for va in (0x1f604e388, 0x1f604e000, 0x1e158dd30):
    print('%#x -> %r'%(va, cstr(va)))
# scan strings around 0x1f604e388 page for context
h=loc(0x1f604e000)
if h:
    a,s,fo,ip,p=h
    f=open(p,'rb'); f.seek(fo); data=f.read(0x2000); f.close()
    import re
    for m in re.finditer(rb'[\x20-\x7e]{6,}', data):
        print('  +%#x %r'%(m.start(), m.group().decode()))
