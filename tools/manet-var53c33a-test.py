from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-cases.h'
s=p.read_text()
k='assert(v31->ready32==31);'
assert s.count(k)==1
p.write_text(s.replace(k,k+"""
            static uint32_t gpu33[98][1440];
            memcpy(gpu33,c33_raw[3],sizeof(gpu33));
            assert(c33_same(v31,&candidate31,3,gpu33[0]));
            gpu33[97][1439]^=1;
            assert(!c33_same(v31,&candidate31,3,gpu33[0]));
            gpu33[97][1439]^=1;
            candidate31.ref[223][827]^=1;
            assert(!c33_same(v31,&candidate31,3,gpu33[0]));
            candidate31.ref[223][827]^=1;
            assert(!c33_same(v31,&candidate31,4,gpu33[0]));"""))
