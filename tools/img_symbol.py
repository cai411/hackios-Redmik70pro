import struct, os, sys, mmap
p = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15"
imgoff = 0x3d53000
target = 0x2f7c   # function start offset in image (0x1bc155f7c - 0x1bc153000)
f = open(p,'rb'); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
magic, cputype, cpusub, filetype, ncmds, sizeofcmds, flags, res = struct.unpack_from('<IiiIIIII', m, imgoff)
segs = {}
trie = None
off = imgoff + 32
for _ in range(ncmds):
    cmd, sz = struct.unpack_from('<II', m, off)
    if cmd == 0x19:
        segname = m[off+8:off+24].rstrip(b'\0').decode('latin1')
        vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<QQQQ', m, off+24)
        segs[segname] = (vmaddr, vmsize, imgoff + fileoff, filesize)
    elif cmd == 0x80000033:
        dataoff, datasize = struct.unpack_from('<II', m, off+8)
        trie = (imgoff + dataoff, datasize)
    elif cmd == 0x80000022:
        export_off, export_size = struct.unpack_from('<II', m, off+40)
        trie = (imgoff + export_off, export_size)
    off += sz
print('text seg', ['%s %#x+%#x' % (k, v[0], v[1]) for k, v in segs.items()][:6])
print('trie', trie)
syms = []
def walk(start, size, prefix):
    base = start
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
            if term & 0x80: continue
            n, o = uleb(o)
            if n == 0: return
            name = pre + m[o:o+n].decode('latin1'); o += n
            v, o2 = uleb(o)
            if v & 0x08:            # re-export
                pass
            else:
                if v & 0x04:
                    v, o2 = uleb(o2)
                syms.append((v, name))
            nchild, o3 = uleb(o2)
            if nchild:
                rec(o3, name)
            o = o3
    rec(base, prefix)
walk(trie[0], trie[1], '')
syms.sort()
best = None
for a, n in syms:
    if a <= target: best = (a, n)
    else: break
print('exports=%d  nearest <= %#x: %s' % (len(syms), target, best))
for a, n in syms:
    if best and best[0] <= a <= best[0] + 0x400:
        print('   %#x %s' % (a, n))
