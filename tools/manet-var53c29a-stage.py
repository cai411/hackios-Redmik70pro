from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c24-inbox.h'
s=p.read_text().replace('unsigned state,drops,frame,sid,phase,active;', 'unsigned state,drops,frame,sid,phase,active,band;')
s=s.replace('static unsigned last27,','static unsigned adaptive29;\nstatic unsigned last27,')
k='    for(unsigned y=0;y<14;y++)grid26(q->ref[y],p,stride,y);'
assert s.count(k)==1
s=s.replace(k,"""    q->band=120;
#ifndef B53_HOST
    if(__atomic_load_n(&adaptive29,__ATOMIC_ACQUIRE)){
        unsigned best=0;
        for(unsigned band=126;band>=5;band-=1){
            const uint32_t *r=(const uint32_t *)(p+(uint64_t)(14*band+6)*stride);
            unsigned score=0;
            for(unsigned x=16;x<828;x+=32)score+=r[x]!=r[x-16];
            if(score>best){best=score;q->band=band;}
            if(best==26)break;
        }
        for(unsigned y=0;y<14;y++)memcpy(q->ref[y],p+(uint64_t)(14*q->band+y)*stride,3312);
    }else
#endif
    for(unsigned y=0;y<14;y++)grid26(q->ref[y],p,stride,y);""")
p.write_text(s)
p=d/'manet-var53c23-batches.h'
s=p.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
edit('unsigned frame,sid,valid;','unsigned frame,sid,valid,band;')
edit('y<3001 || y>3023','y<126 || y>3173 || !(y%25) || y%25==24')
edit('o->sid==sid &&','o->sid==sid && o->band==y/25 &&')
s=s.replace('y-3001','y%25-1')
edit('    for(unsigned b=0;b<=C29_N;b++){',"""    __atomic_store_n(&adaptive29,1,__ATOMIC_RELEASE);
    for(unsigned b=0;b<=C29_N;b++){""")
edit('unsigned before=bad;', 'unsigned before=bad,rowmax=0;')
edit('if(e>maxerr)maxerr=e;', 'if(e>maxerr)maxerr=e;\n                    if(e>rowmax)rowmax=e;')
edit('            if(before==bad)valid|=1u<<(y-1);',"""                if(b)c29_out[b-1].line[y-1][x]=cpu;
            }
            if(before==bad || (b && rowmax<=2))valid|=1u<<(y-1);""")
edit('            }\n                if(b)c29_out[b-1].line[y-1][x]=cpu;', '                if(b)c29_out[b-1].line[y-1][x]=cpu;')
edit('o->valid=valid;o->sid=sid;', 'o->valid=valid;o->sid=sid;o->band=c24.band;')
edit('        if(b)c24_release(9);',r"""        if(b){
            hakios_say("manet-gpu: c29a frame=%u band=%u corrected=%u\n",frame,c24.band,bad);
            c24_release(9);
        }""")
edit('    /* Consume only initialized', '    __atomic_store_n(&adaptive29,0,__ATOMIC_RELEASE);\n    /* Consume only initialized')
p.write_text(s)
