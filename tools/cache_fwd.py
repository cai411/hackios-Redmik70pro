import mmap, struct
p=r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15"
f=open(p,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
text_vm=0x1bc153000; text_off=0x3d53000
def word(va):
    o=text_off+(va-text_vm); return struct.unpack('<I',m[o:o+4])[0]
crash=0x1bc1563f0
for va in range(crash, crash+0x600, 4):
    if word(va)==0xD503237F:
        print('next pacibsp at %#x (+%#x from crash, img +%#x)'%(va, va-crash, va-text_vm)); break
else:
    print('no pacibsp in +0x600')
# also count brk #0 occurrences and RETs beyond
rets=[va for va in range(crash, crash+0xc00, 4) if word(va) in (0xd65f0bff,0xd65f0fff,0xd65f03c0)]
print('returns after crash:', ['%#x(+%#x)'%(r, r-crash) for r in rets][:10])
brks=[va for va in range(crash-0x400, crash+0x200, 4) if (word(va) & 0xffe0001f)==0xd4200000]
print('brk in window:', ['%#x(+%#x) %08x'%(b, b-crash, word(b)) for b in brks][:12])
