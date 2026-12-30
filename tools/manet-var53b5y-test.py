from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-cases.h'
s=p.read_text()
assert s.count('        f5_execute(&a,v);')==1
s=s.replace('static uint32_t gx[1024];','static uint32_t gx[4096];')
s=s.replace('        f5_execute(&a,v);','''        assert(y5_reserve());
        f5_execute(&a,v);
        if(!f_inj){
            assert(y5_check());
            uint64_t *tab=(uint64_t *)y5_base;
            unsigned bad_entries[]={1,768,776,1088,1089,1090,1098,1536,1568,1584,2047};
            for(unsigned i=0;i<sizeof(bad_entries)/sizeof(*bad_entries);i++){
                unsigned n=bad_entries[i];
                tab[n]^=128;assert(!y5_check());tab[n]^=128;
            }
            y5_mock[0x4000]^=1;assert(!y5_check());y5_mock[0x4000]^=1;
            y5_mock[0x19000]^=1;assert(!y5_check());y5_mock[0x19000]^=1;
            assert(y5_check() && !y5_build());
        }''')
p.write_text(s)
