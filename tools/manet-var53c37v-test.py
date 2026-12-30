from pathlib import Path
import sys

p=Path(sys.argv[1])/'manet-var53b5f-test.h'
s=p.read_text()
k='if(seq>=0x3700 && seq<=0x3702){'
assert s.count(k)==1
p.write_text(s.replace(k,"""if(seq>=0x3801 && seq<=0x3828){
        unsigned slot=(seq-0x3801)&1;
        const uint32_t *p=ring+from;
        assert(pos==from+77 && p[14]==0x3809c041 && p[70]==0x488c0101 && p[71]==0);
        assert(p[31]==(slot?0x61168000:0x610d4000) && p[34]==16);
        assert(p[44]==(256|(32<<15)) && p[45]==0x610a0000+65536*slot && p[47]==8192);
        assert(p[50]==255*256 && p[52]==31*256 && p[56]==0x1f00ff);
        volatile unsigned *src=ptr+(132-44)*1024+slot*16384;
        volatile unsigned *dst=ptr+((slot?324:180)-44)*1024;
        for(unsigned i=0;i<8192;i++){
            unsigned fg=src[i],bg=dst[i],pixel=0;
            for(unsigned c=0;c<32;c+=8){
                unsigned value=((fg>>c)&255)+(((bg>>c)&255)*(255-(fg>>24))+127)/255;
                pixel|=(value>255?255:value)<<c;
            }
            dst[i]=pixel;
        }
    }else """+k))
