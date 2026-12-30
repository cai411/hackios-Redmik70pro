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
    hits=[m for m in maps if m[0]<=va<m[0]+m[1]]
    return hits[-1] if hits else None
def rd(va,n):
    h=loc(va)
    if not h: return None
    a,s,fo,ip,p=h
    f=open(p,'rb'); f.seek(fo+(va-a)); b=f.read(n); f.close(); return b
def cstr(va,n=90):
    b=rd(va,n)
    if not b: return None
    s=b.split(b'\0')[0]
    if len(s)<3: return None
    try: t=s.decode('utf-8')
    except Exception: return None
    if sum(1 for c in t if 32<=ord(c)<127) < len(t)*0.85: return None
    return t
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
def dump(start_va, end_va, label):
    print('--- %s %#x..%#x' % (label, start_va, end_va))
    h=loc(start_va); a,s,fo,ip,p=h
    off=fo+(start_va-a); b=rd(start_va, end_va-start_va)
    pages={}
    for ins in md.disasm(b, start_va):
        m=ins.mnemonic; o=ins.op_str
        if m=='adrp':
            r,imm=o.split(', #')
            pages[r.strip()]=(ins.address & ~0xfff) + int(imm,16)
        elif m=='add' and '#' in o:
            parts=[x.strip() for x in o.split(',')]
            if len(parts)==3 and parts[0]==parts[1] and parts[0] in pages:
                va=pages[parts[0]]+int(parts[2].lstrip('#'),16)
                t=cstr(va)
                if t: print('   %#x  add %s  ; %r' % (ins.address, o, t))
        elif m in ('bl','b') and o.startswith('#'):
            print('   %#x  %s %s' % (ins.address, m, o))
dump(0x1bc1ca380, 0x1bc1ca490, 'SpringBoardFoundation caller')
dump(0x1bc155d80, 0x1bc1563f0, 'BaseBoardUI assert fn')
