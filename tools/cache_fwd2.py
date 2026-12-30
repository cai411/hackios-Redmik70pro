import mmap, struct
p=r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15"
f=open(p,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
text_vm=0x1bc153000; text_off=0x3d53000
def word(va):
    o=text_off+(va-text_vm); return struct.unpack('<I',m[o:o+4])[0]
start=0x1bc155f7c
retabs=[]; pacis=[]
for va in range(start, start+0x4000, 4):
    w=word(va)
    if w in (0xd65f0bff,0xd65f0fff): retabs.append(va)
    if w==0xd503237f: pacis.append(va)
print('pacibsp after start:', ['+%#x'%(p-start) for p in pacis][:8])
print('retaa/retab after start:', ['+%#x'%(r-start) for r in retabs][:8])
if retabs:
    r=retabs[0]; print('first epilogue at +%#x'%(r-start))
    lo=r-0x20
    from capstone import *
    md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
    b=m[text_off+(lo-text_vm):text_off+(r-text_vm)+4]
    for ins in md.disasm(b,lo): print('   %#x  %-8s %s'%(ins.address,ins.mnemonic,ins.op_str))
