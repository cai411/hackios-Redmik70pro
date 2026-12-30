"""Four consecutive 56 -> 100 strips. Only the staging copies grow."""
from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c24-inbox.h'
s=p.read_text().replace('ref[56][828]','ref[224][828]')
a=s.index('        unsigned best=0;')
b=s.index('    }else',a)
s=s[:a]+"""        /* Late rows leave time to complete all four fences before use. */
        q->band=27;
        for(unsigned y=0;y<224;y++)
            memcpy(q->ref[y],p+(uint64_t)(26*56+y)*stride,3312);
"""+s[b:]
p.write_text(s)
p=d/'manet-var53c23-batches.h'
s=p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('mask[4]','mask[16]')
sub('input[56]','input[224]')
sub('data[98]','data[392]')
sub('q->band>32','q->band>29')
sub('unsigned row=y%100-1;',"""unsigned row=y%100-1;""")
sub('if(__atomic_load_n(&v->hint,__ATOMIC_ACQUIRE)!=(((uint64_t)frame<<8)|(y/100)))continue;',"""uint64_t key=__atomic_load_n(&v->hint,__ATOMIC_ACQUIRE);
        unsigned tile=y/100-(unsigned)(key&255);
        if((key>>8)!=frame || tile>=4)continue;""")
sub('v->group==y/100','v->group+tile==y/100')
sub('v->mask[row/32]','v->mask[tile*4+row/32]')
sub('to,v->data[row]','to,v->data[tile*98+row]')
sub('c31 hit=%u sid=%u group=%u original=%u valid=%u ns=%llu','c32 hit=%u sid=%u group=%u original=%u valid=%u ns=%llu at=%llu')
sub('if(match)hakios_say','uint64_t hit32=c22_now();\n    if(match)hakios_say')
sub('(unsigned long long)(c22_now()-q->start)','(unsigned long long)(hit32-q->start),(unsigned long long)hit32')
sub('image30[56]','image30[224]')
sub('for(unsigned y=0;y<56;y++)for(unsigned x=0;x<828;x++)image30[y][x]=c29_pattern(x,y);',
    'for(unsigned y=0;y<224;y++)for(unsigned x=0;x<828;x++)image30[y][x]=c29_pattern(x,y%56)^(y/56);')
sub('group>31','group>28')
a=s.index('        uint64_t start=c22_now();',s.index('static bool c29_run'))
b=s.index('        struct c30_view *view=',a)
c=s.index('        memset(view->mask',b)
e=s.index('        if(b)memcpy(view->input',c)
f=s.index('        if(b)hakios_say("manet-gpu: c31 fresh',e)
g=s.index('        if(b){count++;',f)
work=s[a:b].replace('c24.ref[y]','c24.ref[56*tile+y]').replace('0x2900+b','0x2900+index').replace('return false;','goto fail32;')
check=s[c:e].replace('        memset(view->mask,0,sizeof(view->mask));\n','').replace('view->data[row]','view->data[98*tile+row]').replace('view->mask[row/32]','view->mask[4*tile+row/32]')
lock=s[b:c].replace('if(b)c24_release(9);\n            break;', 'if(b)c24_release(9);\n            return false;')
publish=s[e:f].replace('usable=valid','usable=total')
s=s[:a]+lock+"""        memset(view->mask,0,sizeof(view->mask));
        unsigned total=0;
        uint64_t taken=c22_now();
        for(unsigned tile=0;tile<(b?4u:1u);tile++){
        unsigned index=b?1+(b-1)*4+tile:0;
"""+work+check+r"""        total+=valid;
        uint64_t checked=c22_now();
        hakios_say("manet-gpu: c32 tile=%u frame=%u group=%u fence=%#x pos=%u guard=%u bad=%u seam=%u max=%u varied=%u valid=%u stage=%llu gpu=%llu check=%llu\n",
            index,frame,group+tile,0x2900+index,pos,guard,bad,seam,maxerr,varied,valid,
            (unsigned long long)(kick-start),(unsigned long long)(retired-kick),
            (unsigned long long)(checked-retired));
        }
"""+publish+r"""        if(b)hakios_say("manet-gpu: c32 batch=%u frame=%u sid=%u valid=%u capture=%llu queue=%llu age=%llu at=%llu\n",
            b,frame,sid,total,(unsigned long long)(c24.present-c24.start),
            (unsigned long long)(taken-c24.present),(unsigned long long)(end-c24.start),(unsigned long long)end);
        if(b){count++;c24_release(9);}
        continue;
fail32:
        __atomic_store_n(&view->hint,0,__ATOMIC_RELEASE);
        __atomic_store_n(&view->lock,0,__ATOMIC_RELEASE);
        if(b)c24_release(9);
        return false;
"""+s[s.index('    }\n    __atomic_store_n(&adaptive29,0',g):]
sub('c30 done=','c32 done=')
p.write_text(s)
