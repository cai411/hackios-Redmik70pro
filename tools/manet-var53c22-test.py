from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5f-test.h'
s=p.read_text()
a=s.index('            assert((ring[249]')
b=s.index('        }else for(unsigned y=0;y<32;',a)
s=s[:a]+'''            assert((ring[153]&0x7fff)==122 && ((ring[153]>>16)&127)==16);
            assert(ring[326]==0x61048308 && ring[328]==0x2201 && !ptr[194]);
            for(unsigned j=0;j<2;j++){
                for(unsigned k=0;k<8;k++){
                    unsigned *p=ring+276+53*j+6*k;
                    assert(((p[0]>>16)&127)==0x75 && p[1]==1664 && !p[3] && !p[5]);
                    assert(p[2]==0x61082000+6656*(8*j+k) && p[4]==0x6104a000+114688*j+6656*k);
                    for(unsigned i=0;i<1664;i++){
                        unsigned n=1664*k+i,v=src13[13312*j+n];
                        assert(ptr[2048+j*28672+n]==~v);
                        ptr[2048+j*28672+n]=v;
                    }
                }
                if(!j)ptr[194]=ring[328];
            }
'''+s[b:]
p.write_text(s)
p=d/'manet-var53b5f-cases.h'
s=p.read_text().replace('c21_state=0;','memset(c22,0,sizeof(c22));').replace('!c21_state','!c22_state(0)')
s=s.replace('image[31][827]=0;', 'image[15][827]=0;').replace('c21_word(31*832+827)==31*840+827','c22_word(15*832+827)==15*840+827')
k='            manet_c20_present(3,1,1,6);'
assert s.count(k)==1
s=s.replace(k,'''            assert(!c20_first && c22_state(0)==3 && !c22_state(1));
            manet_c21_capture(4,6,px,3360);
            assert(!c22_state(1));
            manet_c21_capture(3,6,px,3360);
            assert(c22_word(31*832+827)==0);
            manet_c20_present(3,1,1,4);
            assert(!c20_first);
'''+k)
p.write_text(s.replace('c21: 95','c22: 95'))
