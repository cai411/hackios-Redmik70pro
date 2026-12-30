from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5f-test.h'
s=p.read_text()
assert s.count('p[31]==0x610d4000')==1 and s.count('ptr+(180-44)*1024')==1
s=s.replace('p[31]==0x610d4000',"""p[31]==((seq!=0x2900 && !(seq&1))?0x61168000:0x610d4000)""")
p.write_text(s.replace('ptr+(180-44)*1024','ptr+((p[31]==0x61168000?324:180)-44)*1024'))
p=d/'manet-var53b5f-cases.h'
s=p.read_text()
k='table30[1536+212]^=4096;assert(!y5_check());table30[1536+212]^=4096;'
assert s.count(k)==1
p.write_text(s.replace(k,k+"""
            assert(!table30[1536+359] && !table30[1536+504] && !y5_pa(468));
            assert(table30[1536+360]==(y5_pa(324)|0xe43));
            assert(table30[1536+503]==(y5_pa(467)|0xe43));
            table30[1536+360]=table30[1536+212];assert(!y5_check());
            table30[1536+360]=y5_pa(324)|0xe43;assert(y5_check());"""))
