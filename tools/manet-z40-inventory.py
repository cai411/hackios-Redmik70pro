"""List rendering symbols from the local 24B119 QuartzCore image."""
import mmap,struct
from manet_sigbus import Cache,DEFAULT_DIR,CACHE
c=Cache(DEFAULT_DIR)
assert c.symbol_uuid.hex()=='b871570af7753d3cba3b356642c77d42'
start,end,name,seg,base=next(v for v in c.segments if v[0]<=0x18459bad4<v[1])
assert name=='QuartzCore' and seg=='__TEXT'
with (DEFAULT_DIR/(CACHE+'.symbols')).open('rb') as file, mmap.mmap(file.fileno(),0,access=mmap.ACCESS_READ) as s:
    assert s[88:104]==c.symbol_uuid
    nl,_,strings,_,offset,count=struct.unpack_from('<6I',s,0x4000)
    first,n=next((i,n) for diff,i,n in struct.iter_unpack('<QII',s[0x4000+offset:0x4000+offset+16*count]) if c.starts[0]+diff==base)
    for idx,_,section,_,addr in struct.iter_unpack('<IBBHQ',s[0x4000+nl+16*first:0x4000+nl+16*(first+n)]):
        if section!=1 or not start<=addr<end:continue
        pos=0x4000+strings+idx
        label=s[pos:pos+420].split(b'\0')[0].decode('utf8','replace')
        if any(k in label.lower() for k in ('texture','render','sampler','blit','composite','raster','image','span','tile','surface','draw','blend','layer')) or 0x184590000<=addr<0x1845b5000:
            print(hex(addr),label)
