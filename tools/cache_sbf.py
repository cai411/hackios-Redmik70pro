import mmap, struct, os
from capstone import *
D=r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"
def files():
    out=[os.path.join(D,'dyld_shared_cache_arm64e')]
    for n in sorted(os.listdir(D)):
        if n.startswith('dyld_shared_cache_arm64e.'):
            q=os.path.join(D,n)
            if os.path.isfile(q): out.append(q)
    return out
maps=[]
for q in files():
    f=open(q,'rb'); h=f.read(0x40); f.close()
    if h[:7]!=b'dyld_v1': continue
    moff=struct.unpack_from('<I',h,0x10)[0]; mcnt=struct.unpack_from('<I',h,0x14)[0]
    if not moff or not mcnt: continue
    f=open(q,'rb'); f.seek(moff); raw=f.read(mcnt*32); f.close()
    for i in range(mcnt):
        a,s,fo,mp,ip=struct.unpack_from('<QQQII',raw,i*32)
        if s: maps.append((a,s,fo,ip,q))
def loc(va):
    hits=[m for m in maps if m[0]<=va<m[0]+m[1]]
    return hits[-1] if hits else None
def rd(va,n):
    h=loc(va)
    if not h: return None
    a,s,fo,ip,q=h
    f=open(q,'rb'); f.seek(fo+(va-a)); b=f.read(n); f.close(); return b
def cstr(va,n=110):
    b=rd(va,n)
    if not b: return None
    s=b.split(b'\0')[0]
    if len(s)<3: return None
    try: t=s.decode('utf-8')
    except Exception: return None
    if sum(1 for c in t if 32<=ord(c)<127) < len(t)*0.9: return None
    return t
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
lo,hi=0x1bc242e80,0x1bc242f60
b=rd(lo,hi-lo); pages={}
print('--- SpringBoardFoundation +0xb1e80')
for ins in md.disasm(b,lo):
    o=ins.op_str; mn=ins.mnemonic
    if mn=='adrp':
        r,imm=o.split(', #'); pages[r.strip()]=(ins.address & ~0xfff)+int(imm,16)
    elif mn=='add' and '#' in o:
        parts=[x.strip() for x in o.split(',')]
        if len(parts)==3 and parts[0]==parts[1] and parts[0] in pages:
            va=pages[parts[0]]+int(parts[2].lstrip('#'),16)
            t=cstr(va)
            if t: print('  %#x  add %-24s ; %r'%(ins.address,o,t))
    elif mn in ('bl','b') and o.startswith('#'):
        print('  %#x  %s %s'%(ins.address,mn,o))
    elif mn=='ldr' and ']' in o:
        parts=[x.strip() for x in o.split(',')]
        if len(parts)>=2 and parts[1].startswith('[') and parts[1][1:] in pages:
            va=pages[parts[1][1:]]+int(parts[2].rstrip(']').lstrip('#'),16) if len(parts)>2 else None
            print('  %#x  ldr %-24s ; slot %#x'%(ins.address,o,va) if va else '  %#x  ldr %s'%(ins.address,o))
