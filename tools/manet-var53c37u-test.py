"""Independent floating-point blit model for the platform harness."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / 'manet-var53b5f-test.h'
s = p.read_text()
anchor = 'if(seq==0x29ff){'
assert s.count(anchor) == 1
p.write_text(s.replace(anchor, r"""if(seq>=0x3700 && seq<=0x3702){
        uint32_t *p = ring + from;
        unsigned w = seq == 0x3701 ? 828 : 1440, h = seq == 0x3701 ? 56 : 100;
        assert(pos == from+77 && p[13] == 0x488c0101 && p[14] == 0x3809c041);
        assert(p[70] == p[13] && p[71] == 0 && p[56] == (((h-1)<<16)|(w-1)));
        assert(p[31] == 0x610d4000 && p[34] == 90 && p[43] == 0x510030);
        assert(p[44] == (828|(56<<15)) && p[45] == 0x610a0000 && p[47] == 26624);
        assert(!p[49] && p[50]==827*256 && !p[51] && p[52]==55*256);
        volatile unsigned *src = ptr+(132-44)*1024, *dst = ptr+(180-44)*1024;
        for(unsigned y=0;y<h;y++)for(unsigned x=0;x<w;x++){
            double u = (x+0.5)*828/w-0.5, v = (y+0.5)*56/h-0.5;
            u = u < 0 ? 0 : u > 827 ? 827 : u;
            v = v < 0 ? 0 : v > 55 ? 55 : v;
            unsigned a = (unsigned)u, b = (unsigned)v, i = y*1440+x;
            double fx = u-a, fy = v-b, sample[4] = {0};
            for(unsigned j=0;j<2;j++)for(unsigned k=0;k<2;k++){
                unsigned color = src[(b+(b<55?j:0))*832+a+(a<827?k:0)];
                for(unsigned c=0;c<4;c++)
                    sample[c] += ((color>>(8*c))&255)*(j?fy:1-fy)*(k?fx:1-fx);
            }
            unsigned result = 0;
            for(unsigned c=0;c<4;c++){
                unsigned value = (unsigned)(sample[c]+((dst[i]>>(8*c))&255)*(1-sample[3]/255)+0.5);
                result |= (value>255?255:value)<<(8*c);
            }
            dst[i] = result;
        }
    }else """ + anchor))
