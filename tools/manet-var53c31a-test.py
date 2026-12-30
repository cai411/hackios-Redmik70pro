from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-cases.h'
s=p.read_text()
k='candidate31.frame=17;assert(!c31_reuse(&candidate31));'
assert s.count(k)==1
p.write_text(s.replace(k,k+'''
            assert(v31->hint==((16u<<8)|5u));
            v31->hint=(17u<<8)|5u;
            assert(!manet_row30(17,6,550,row30) && !v31->lock);
            assert(!manet_row30(16,6,550,row30));
            v31->hint=(16u<<8)|5u;
            v31->lock=C30_BUSY;
            assert(!manet_row30(16,6,550,row30) && v31->lock==C30_BUSY);
            v31->lock=0;
            assert(manet_row30(16,6,550,row30));'''))
