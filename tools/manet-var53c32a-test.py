from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-cases.h'
s=p.read_text()
k='assert(v31->usable==392);'
assert s.count(k)==1
p.write_text(s.replace(k,k+"""
            assert(v31->ready32==31);
            for(unsigned n32=0;n32<4;n32++){
                v31->ready32=(1u<<n32)-1;
                for(unsigned j32=0;j32<4;j32++)
                    assert(manet_row30(16,6,550+j32*100,row30)==(j32<n32));
            }
            v31->ready32=31;"""))
