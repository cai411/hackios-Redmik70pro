import mmap, struct
from capstone import *
p=r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15"
f=open(p,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
text_vm=0x1bc153000; text_off=0x3d53000
def word(va): 
    o=text_off+(va-text_vm); return struct.unpack('<I',m[o:o+4])[0]
lo=0x1bc155f7c; hi=lo+0x900
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
hits=[]
for va in range(lo, hi, 4):
    if word(va) in (0xd65f0bff, 0xd65f0fff):
        hits.append(va)
print('returns:', ['%#x'%h for h in hits])
for h in hits:
    print('--- epilogue ending %#x'%h)
    b=m[text_off+(h-text_vm)-24:text_off+(h-text_vm)+4]
    for ins in md.disasm(b, h-24):
        print('   %#x  %-8s %s'%(ins.address,ins.mnemonic,ins.op_str))
