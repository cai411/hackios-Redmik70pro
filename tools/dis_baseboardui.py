import mmap, struct
from capstone import *
p = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15"
text_vm = 0x1bc153000
text_off = 0x3d53000
pc = 0x1bc1563f0
off = text_off + (pc - text_vm)
f = open(p,'rb'); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
start = off - 0x80
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM); md.detail = True
for ins in md.disasm(m[start:off+0x40], text_vm + (start - text_off)):
    mark = '  <== CRASH' if ins.address == pc else ''
    print('%#012x  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mark))
print()
# find the function start: look backwards for stp x29/x30 or pacibsp prologue
pos = off
for i in range(0, 0x4000, 4):
    chunk = m[off - i - 4: off - i]
    w = struct.unpack('<I', chunk)[0]
    if w in (0xD503237F, 0xA9BF7BFD, 0xA9BE7BFD):  # pacibsp, stp x29,x30,[sp,#-16]!
        print('prologue candidate at %#x (word %#x, -%#x from crash)' % (pc - i - 4, w, i + 4))
        break
