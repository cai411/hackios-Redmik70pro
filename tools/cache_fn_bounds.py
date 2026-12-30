import mmap, struct, os
from capstone import *
D = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"
p=os.path.join(D,'dyld_shared_cache_arm64e.15')
f=open(p,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
text_vm=0x1bc153000; text_off=0x3d53000
crash=0x1bc1563f0
off=text_off+(crash-text_vm)
def word(va):
    o=text_off+(va-text_vm); return struct.unpack('<I',m[o:o+4])[0]
# find prologue
for i in range(4, 0x4000, 4):
    w=word(crash-i)
    if w==0xD503237F:
        print('pacibsp at %#x (img +%#x), delta %#x'%(crash-i, crash-i-text_vm, i)); break
else:
    print('no pacibsp within 0x4000')
# find epilogues after crash
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
o=off; b=m[off:off+0x600]
for ins in md.disasm(b, crash):
    if ins.mnemonic in ('retab','ret','retaa'):
        print('ret at %#x (img +%#x)'%(ins.address, ins.address-text_vm)); break
print()
# show 0x1bc15638..0x1bc1563f4 region raw words
for va in range(crash-0x70, crash+0x20, 4):
    w=word(va)
    print('%#x  %08x'%(va, w))
