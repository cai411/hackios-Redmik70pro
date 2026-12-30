from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-test.h'
s=p.read_text()
a=s.index('        assert(seq>=0x2900')
b=s.index('                unsigned value=0;',a)
s=s[:a]+"""        assert(seq>=0x2900 && seq<=0x2908 && pos==from+75);
        {
            uint32_t *p=ring+from;
            assert(p[31]==0x610d4000 && p[34]==90 && p[43]==0x510030 && p[44]==(828|(56<<15)));
            assert(p[45]==0x610a0000 && !p[46] && p[47]==26624 && !p[49] && p[50]==827*256);
            assert(!p[51] && p[52]==55*256 && !p[54] && p[56]==0x63059f && p[58]==0x702c0001);
            volatile unsigned *src=ptr+(132-44)*1024,*dst=ptr+(180-44)*1024;
            for(int y=1;y<=98;y++)for(int x=0;x<1440;x++){
                int u=((2*x+1)*828-1440)*128/1440;
                int v=((2*(500+y)+1)*1792-3200)*128/3200-280*256;
                if(u<0)u=0;
                if(u>827*256)u=827*256;
                assert(v>=0 && v<55*256);
"""+s[b:]
p.write_text(s.replace('dst[y*736+x]=value;','dst[y*1440+x]=value;'))
p=p.parent/'manet-var53b5f-cases.h'
s=p.read_text()
k='assert(c26_wr==9 && c20_run() && last27==12 && skipped27==6);'
assert s.count(k)==1
s=s.replace(k,"""assert(c26_wr==9 && c20_run() && last27==13 && skipped27==6);
            static unsigned row30[1440];
            assert(!manet_row30(12,4,550,row30) && !manet_row30(13,5,550,row30));
            assert(!manet_row30(13,4,500,row30) && !manet_row30(13,4,599,row30));
            for(unsigned y=501;y<=598;y++)assert(manet_row30(13,4,y,row30));
            assert(y5_check());
            uint64_t *table30=(uint64_t *)y5_base;
            assert(!table30[1536+208] && !table30[1536+211] && !table30[1536+356]);
            table30[1536+212]^=4096;assert(!y5_check());table30[1536+212]^=4096;""")
p.write_text(s.replace('c27: 95','c30: 95'))
