from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5f-test.h'
s=p.read_text()
k='        for(unsigned y=0;y<32;y++){\n            unsigned *p=ring+153+7*y;'
assert s.count(k)==1
p.write_text(s.replace(k,'''        if(warm_mock==3){
            assert((ring[249]&0x7fff)==127 && ((ring[249]>>16)&127)==16);
            for(unsigned j=0;j<16;j++){
                unsigned *p=ring+153+6*j;
                assert(((p[0]>>16)&127)==0x75 && p[1]==1664 && !p[3] && !p[5]);
                assert(p[2]==0x61082000+j*6656 && p[4]==0x6104a000+j*6656);
                for(unsigned i=0;i<1664;i++){
                    unsigned n=1664*j+i;
                    assert(ptr[2048+n]==~src13[n]);
                    ptr[2048+n]=src13[n];
                }
            }
        }else '''+k.lstrip()))
p=d/'manet-var53b5f-cases.h'
s=p.read_text()
k='            manet_c20_present(2,1,1,4);'
assert s.count(k)==1
p.write_text(s.replace(k,'''            static unsigned image[32][840];
            c21_state=0;
            for(unsigned i=0;i<32;i++)for(unsigned j=0;j<840;j++)image[i][j]=i*840+j;
            const unsigned char *px=(const unsigned char *)image;
            manet_c21_capture(2,4,px,3308);
            assert(!c21_state);
            manet_c21_capture(2,4,px,3360);
            image[31][827]=0;
            manet_c21_capture(3,6,px,3360);
            assert(c21_word(31*832+827)==31*840+827);
            manet_c20_present(1,1,1,4);
            manet_c20_present(2,1,1,6);
            assert(!c20_first);
'''+k).replace('c20: 95','c21: 95'))
