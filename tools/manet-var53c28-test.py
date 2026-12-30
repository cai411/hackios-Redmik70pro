from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-test.h'
s=p.read_text()
k='            c23_emulate(gx,ptr,ring,8);'
assert s.count(k)==1
p.write_text(s.replace(k,k+"""
        }else if(!warm_mock){
            for(unsigned m=0;m<3;m++){
                unsigned *p=ring+153+70*m;
                assert(p[14]==(m==2?0x3809c041u:0) && p[16]==0xf03000 && p[18]==p[16]);
                assert(p[31]==0x6104a000 && p[34]==52 && p[44]==0x40040 && p[45]==0x61082000 && !p[46]);
                assert(p[47]==26624 && p[50]==16128 && p[52]==1792 && p[54]==m*128 && p[56]==0xf007f+m*128);
                assert(p[43]==(m==1?0x510030:0x500030) && p[58]==0x702c0001);
                for(unsigned y=0;y<16;y++)for(unsigned x=0;x<128;x++){
                    unsigned value=src13[832*(y/2)+x/2];
                    if(m==2)value+=0x7f102030u;
                    if(m==1){
                        unsigned u=x?2*x-1:0,v=y?2*y-1:0;
                        if(u>252)u=252;
                        if(v>28)v=28;
                        unsigned sum=0;
                        for(unsigned j=0;j<2;j++)for(unsigned i=0;i<2;i++){
                            unsigned w=(i?u%4:4-u%4)*(j?v%4:4-v%4);
                            if(w)sum+=w*(src13[832*(v/4+j)+u/4+i]&65535);
                        }
                        value=0x80200000|(sum/16);
                    }
                    ptr[2048+832*y+128*m+x]=value;
                }
            }
            assert((ring[363]&32767)==13);
"""))
