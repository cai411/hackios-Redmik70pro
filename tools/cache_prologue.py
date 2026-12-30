import mmap, struct, os
from capstone import *
p=r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15"
f=open(p,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
text_vm=0x1bc153000; text_off=0x3d53000
start=0x1bc155f7c
off=text_off+(start-text_vm)
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
b=m[off:off+0x60]
for ins in md.disasm(b,start):
    print('%#x  %-8s %s'%(ins.address,ins.mnemonic,ins.op_str))
