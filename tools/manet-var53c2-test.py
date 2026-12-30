from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-test.h'
s=p.read_text().replace('24u:78u','24u:70u').replace('assert(ring[51]==0x61049400 && ring[65]==0x7003f);','''assert(ring[55]==0x61050000 && ring[57]==172);
        ptr[1025]=0x75000011;ptr[1026]=0x75000022;''')
p.write_text(s)
