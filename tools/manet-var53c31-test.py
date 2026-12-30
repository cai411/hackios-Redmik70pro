from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-cases.h'
s=p.read_text()
k='for(unsigned y=501;y<=598;y++)assert(manet_row30(13,4,y,row30));'
assert s.count(k)==1
p.write_text(s.replace(k,k+"""
            static struct c24_inbox candidate31;
            struct c30_view *v31=&c30_view[1];
            c31_latest=2;
            candidate31.frame=14;candidate31.sid=6;candidate31.band=6;
            memcpy(candidate31.ref,v31->input,sizeof(candidate31.ref));
            candidate31.ref[55][827]^=1;
            assert(!c31_reuse(&candidate31));
            candidate31.ref[55][827]^=1;
            candidate31.band=7;assert(!c31_reuse(&candidate31));candidate31.band=6;
            v31->lock=1;assert(!c31_reuse(&candidate31));v31->lock=0;
            for(unsigned f=14;f<=16;f++){
                candidate31.frame=f;
                assert(c31_reuse(&candidate31) && !c31_reuse(&candidate31));
                assert(manet_row30(f,6,550,row30) && !manet_row30(f-1,6,550,row30));
            }
            candidate31.frame=17;assert(!c31_reuse(&candidate31));
            c31_latest=0;""").replace('c30: 95','c31: 95'))
