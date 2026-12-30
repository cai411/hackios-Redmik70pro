import struct,sys
p=sys.argv[1]; d=open(p,'rb').read()
magic,cpu,sub,ft,ncmds,sizeofcmds,flags,res=struct.unpack_from('<IiiIIIII',d,0)
print("flags %#x ncmds %d sizeofcmds %d file %d" % (flags,ncmds,sizeofcmds,len(d)))
o=32; offs={}
for i in range(ncmds):
    cmd,size=struct.unpack_from('<II',d,o)
    offs.setdefault(cmd,[]).append(o)
    if cmd in (2,0x19,0xb,0x2c,0xe,0x1b,0x32,0x1b):
        pass
    o+=size
for c in sorted(offs):
    print("  %#010x x%d  @%s" % (c,len(offs[c]),offs[c][:3]))
