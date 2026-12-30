from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5f-test.h'
s=p.read_text()
assert 'seq<=0x2908' in s
p.write_text(s.replace('seq<=0x2908','seq<=0x2920'))
p=d/'manet-var53b5f-cases.h'
s=p.read_text()
k='assert(v31->hint==((16u<<8)|5u));'
assert s.count(k)==1
p.write_text(s.replace(k,k+"""
            assert(v31->usable==392);
            for(unsigned t32=0;t32<4;t32++){
                assert(!manet_row30(16,6,500+100*t32,row30));
                for(unsigned y32=1;y32<=98;y32++){
                    assert(manet_row30(16,6,500+100*t32+y32,row30));
                    assert((row30[0]&0xffffff00)==(v31->data[y32-1][0]&0xffffff00) && row30[0]!=0);
                }
                assert(!manet_row30(16,6,599+100*t32,row30));
            }
            assert(!manet_row30(16,6,901,row30));""").replace('candidate31.ref[55][827]','candidate31.ref[223][827]'))
