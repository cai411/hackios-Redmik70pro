import mmap, struct, os
from capstone import *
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
    for a,s,fo,ip,p in maps:
        if a<=va<a+s: return (a,s,fo,ip,p)
    return None
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
for va in (0x1c01257f0,0x1c01093a0,0x1c0001100,0x1c0108e90,0x1c0109320,0x1c0109330):
    h=loc(va)
    if not h: print('%#x unmapped'%va); continue
    a,s,fo,ip,p=h
    f=open(p,'rb'); f.seek(fo); b=f.read(32); f.close()
    print('%#x -> %s +%#x prot %d'%(va,os.path.basename(p),fo,ip))
    for ins in md.disasm(b,va):
        print('    %#x  %-7s %s'%(ins.address,ins.mnemonic,ins.op_str))
