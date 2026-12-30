import struct, os, mmap
D = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"
def mm(name):
    f = open(os.path.join(D, name), 'rb'); return mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ), f
m15,_f1 = mm('dyld_shared_cache_arm64e.15')
m79,_f2 = mm('dyld_shared_cache_arm64e.79.dyldlinkedit')
imgoff = 0x3d53000
target = 0x2f7c
magic, cputype, cpusub, filetype, ncmds, sizeofcmds, flags, res = struct.unpack_from('<IiiIIIII', m15, imgoff)
off = imgoff + 32
found = []
for _ in range(ncmds):
    cmd, sz = struct.unpack_from('<II', m15, off)
    if cmd == 0x80000033:
        dataoff, datasize = struct.unpack_from('<II', m15, off+8); found.append(('exports_trie', dataoff, datasize))
    elif cmd == 0x80000022:
        eo, es = struct.unpack_from('<II', m15, off+40); found.append(('dyld_info_export', eo, es))
    off += sz
print(found)
kind, toff, tsize = found[-1]
src = m79 if toff + tsize > 0 and tsize < 0x100000 else m15
# prefer whichever file actually contains a plausible trie
cands = [(m15, toff), (m79, toff)]
syms = []
def parse(m, base, size):
    out = []
    def uleb(o):
        v = 0; sh = 0
        while True:
            b = m[o]; o += 1
            v |= (b & 0x7f) << sh
            if not b & 0x80: return v, o
            sh += 7
    def rec(o, pre):
        while True:
            if o >= base + size: return
            term = m[o]; o += 1
            if term == 0: return
            if term & 0x80: return
            n, o = uleb(o)
            if n == 0: return
            name = pre + m[o:o+n].decode('latin1'); o += n
            v, o2 = uleb(o)
            if not (v & 0x08):
                if v & 0x04: v, o2 = uleb(o2)
                out.append((v, name))
            nchild, o3 = uleb(o2)
            if nchild:
                rec(o3, name)
            o = o3
    rec(base, '')
    return out
for m, o in cands:
    try:
        s = parse(m, o, tsize)
    except Exception as e:
        s = []
    print('candidate off %#x -> %d syms' % (o, len(s)))
    if len(s) > len(syms): syms, bestm = s, m
syms.sort()
best = None
for a, n in syms:
    if a <= target: best = (a, n)
    else: break
print('nearest <= %#x: %s' % (target, best))
for a, n in syms:
    if best and best[0] <= a < best[0] + 0x600:
        print('  %#x %s' % (a, n))
