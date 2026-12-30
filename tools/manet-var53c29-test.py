from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-test.h'
s=p.read_text()
k='static void c23_emulate('
assert s.count(k)==1
s=s.replace(k,r"""static void c29_emulate(volatile uint32_t *gx,volatile uint32_t *ptr,uint32_t *ring,unsigned from,unsigned pos,unsigned seq)
{
    assert(gx[0x807]==pos && gx[0x806]==from && !ptr[193]);
    assert(ring[pos-1]==seq && ring[pos-3]==0x61048304);
    if(seq==0x29ff){
        assert(pos==382 && (ring[from]&32767)==8191-from && (ring[0]&32767)==376);
    }else{
        assert(seq>=0x2900 && seq<=0x2908 && pos==from+145);
        for(unsigned j=0;j<2;j++){
            uint32_t *p=ring+from+70*j;
            assert(p[31]==0x6104a000+114688*j && p[34]==46 && p[43]==0x510030 && p[44]==(828|(14<<15)));
            assert(p[45]==0x61082000 && !p[46] && p[47]==26624 && p[49]==414*j*256 && p[50]==(414*j+413)*256);
            assert(p[51]==0 && p[52]==13*256 && p[54]==0 && p[56]==0x1802cf && p[58]==0x702c0001);
            volatile unsigned *src=ptr+2048+2*28672,*dst=ptr+2048+j*28672;
            for(int y=1;y<=23;y++)for(int x=0;x<720;x++){
                int u=((2*(x+720*(int)j)+1)*828-1440)*128/1440;
                int v=((2*(3000+y)+1)*1792-3200)*128/3200-1680*256;
                if(u<0)u=0;
                if(u>827*256)u=827*256;
                assert(v>=0 && v<13*256);
                unsigned value=0;
                for(unsigned c=0;c<32;c+=8){
                    unsigned side[2]={0};
                    for(unsigned i=0;i<2;i++){
                        unsigned n=(v/256)*832+u/256+i;
                        side[i]=(((src[n]>>c)&255)*(256-v%256)+((src[n+832]>>c)&255)*(v%256))/256;
                    }
                    value|=((side[0]*(256-u%256)+side[1]*(u%256))/256)<<c;
                }
                dst[y*736+x]=value;
            }
        }
    }
    ptr[193]=seq;gx[0x806]=ptr[0]=pos;
}
"""+k)
p.write_text(s)
