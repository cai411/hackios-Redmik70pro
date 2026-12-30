import mmap, struct
from capstone import *
p=r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15"
f=open(p,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
text_vm=0x1bc153000; text_off=0x3d53000
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
for lo,hi in ((0x1bc156a40,0x1bc156a8c),(0x1bc156ae0,0x1bc156b2c)):
    b=m[text_off+(lo-text_vm):text_off+(hi-text_vm)]
    print('--- %#x..%#x'%(lo,hi))
    for ins in md.disasm(b,lo):
        print('   %#x  %-8s %s'%(ins.address,ins.mnemonic,ins.op_str))
