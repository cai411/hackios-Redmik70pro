from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-test.h'
s=p.read_text()
a=s.index('            assert((ring[153]&0x7fff)==122')
b=s.index('        }else for(unsigned y=0;y<32;',a)
s=s[:a]+'''            c23_emulate(gx,ptr,ring,2);
'''+s[b:]
k='static void c1_emulate('
assert s.count(k)==1
p.write_text(s.replace(k,'''static void c23_emulate(volatile uint32_t *gx,volatile uint32_t *ptr,uint32_t *ring,unsigned b)
{
    static const unsigned start[]={160,266,324},end[]={266,324,382};
    unsigned pos=start[b],chunks=b?4:8;
    assert(gx[0x807]==end[b] && !ptr[193]);
    if(b<2)assert(gx[0x806]==(b?266:40) && ptr[1]==(b?0x2302:4));
    assert((ring[153]&0x7fff)==6 && ((ring[153]>>16)&127)==16);
    for(unsigned j=0;j<2;j++){
        for(unsigned k=0;k<chunks;k++){
            unsigned *p=ring+pos;
            assert(((p[0]>>16)&127)==0x75 && p[1]==1664 && !p[3] && !p[5]);
            assert(p[2]==0x61082000+6656*(8*j+k) && p[4]==0x6104a000+114688*j+6656*k);
            for(unsigned i=0;i<1664;i++){
                unsigned n=1664*k+i,v=ptr[2048+2*28672+13312*j+n];
                volatile uint32_t *dst=ptr+2048+j*28672+n;
                if(!b)assert(*dst==~v);
                else if(n%832<828)assert(*dst!=v);
                *dst=v;
            }
            pos+=6;
        }
        assert(ring[pos+1]==0x08000031 && ring[pos+2]==(j?0x61048004:0x61048304));
        assert(ring[pos+4]==(b==2 && j?5:0x2301+2*b+j));
        ptr[j?1:193]=ring[pos+4];
        pos+=5;
    }
    assert(pos==end[b]);
    gx[0x806]=ptr[0]=pos;
}
'''+k))
p=p.parent/'manet-var53b5f-cases.h'
p.write_text(p.read_text().replace('c22: 95','c23: 95'))
