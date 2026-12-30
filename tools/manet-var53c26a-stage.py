from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(file,changes):
    p=d/('manet-var53'+file+'.h')
    s=p.read_text()
    for old,new in changes:
        assert s.count(old)==1,old
        s=s.replace(old,new)
    p.write_text(s)
edit('c22-pair',[
('static struct c22_slot c22[2];','static struct c22_slot c22[2];\nstatic uint64_t cold26,ready26,captured26[2];'),
('    s->capture=c22_now()-t;', '    captured26[j]=t;\n    s->capture=c22_now()-t;')])
edit('c1-ring',[('    c24a_missed=0;', '    ready26=c22_now();\n    c24a_missed=0;')])
edit('c20-worker',[
('    bool ok=c19_submit(4,','    cold26=c22_now();\n    bool ok=c19_submit(4,'),
('    c24_close();\n    hakios_say("manet-gpu: c20 returned',r"""    c24_close();
#ifndef B53_HOST
    hakios_say("manet-gpu: c26 stop reset=%u drain=%u removed=%u held=%u pool=%u\n",
        c19.device.reset,c19.device.drained,c19.device.removed,
        (unsigned)(manet_pool.visibility==MANET_HOLD),manet_pool.count);
#endif
    hakios_say("manet-gpu: c20 returned""")])
edit('c23-batches',[
('    unsigned pos=172',"""    unsigned tag[2]={c22[0].frame,c22[1].frame};
    unsigned pos=172"""),
('            previous=c24.frame;', '            previous=c24.frame;\n            tag[slot]=previous;'),
('                    for(unsigned x=828;x<832;x++)src[at+x]=c22_word(at+x);\n                }',"""                    for(unsigned x=828;x<832;x++)src[at+x]=c22_word(at+x);
                }
                /* Private row trailer only. No changes to the live IOSurface. */
                src[at+828]=tag[j];
                src[at+829]=(b<<16)|(j<<8)|y;"""),
('                if(src[n]!=v',"""                if(i%832==828)v=i<half?tag[j]:c22[j].frame;
                if(i%832==829)v=((i<half?b:0)<<16)|(j<<8)|(i/832);
                if(src[n]!=v"""),
('        if(live){\n            taken++;',r"""        hakios_say("manet-gpu: c26 tags=%u src=%u/%u dst=%u/%u\n",
            b,src[828],src[C22_WORDS+828],out[0][828],out[1][828]);
        if(!b){
            hakios_say("manet-gpu: c26 cold capture=%llu/%llu start=%llu ready=%llu kick=%llu retired=%llu checked=%llu\n",
                (unsigned long long)captured26[0],(unsigned long long)captured26[1],
                (unsigned long long)cold26,(unsigned long long)ready26,(unsigned long long)kick,
                (unsigned long long)retired,(unsigned long long)end);
        }
        if(live){
            taken++;"""),
])

import re
for filename in ('manet-var53c24-inbox.h','manet-var53c23-batches.h'):
    p=d/filename
    p.write_text(re.sub(r'\b(wr|rd|fifo)\b',r'c26_\1',p.read_text()).replace('c26_fifo=%','fifo=%'))

edit('c1-ring',[('        pos=377;',"""        /* The legacy 32-frame run expects the original private row guard. */
        for(unsigned y=0;y<32;y++){
            src[832*y+828]=0xa5cc0000u+4*y;
            src[832*y+829]=0xa5cc0001u+4*y;
        }
        c13_sync(src);
        pos=377;""")])
