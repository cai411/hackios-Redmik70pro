"""Retain the previous raw interior, alongside c32's corrected staging view."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c23-batches.h'
s=p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('struct c33_task {',"""struct c33_stats {
    unsigned bad,seam,maxerr,varied,valid;
};
struct c33_note {
    uint64_t retired,begin,checked;
    unsigned before,after,saved;
    struct c33_stats stats;
};
/* Only the single consumer updates the two views' pixels, masks and
 * input copies. Presentation may change frame/sid, never those arrays. */
static uint32_t c33_raw[4][98][1440];
static bool c33_same(const struct c30_view *old,const struct c24_inbox *q,
                     unsigned tile,const volatile uint32_t *interior)
{
    return tile<4 && old->group+1==q->band &&
        !memcmp(&old->input[56*tile],&q->ref[56*tile],56*3312) &&
        !memcmp(c33_raw[tile],(const void *)interior,sizeof(c33_raw[tile]));
}
struct c33_task {""")
sub('        bool cached32=b && view->original && view->group==group;',"""        struct c33_note notes[4];
        static struct c33_stats prior[4];""")
a=s.index('        bool identical=cached32')
b=s.index('            for(unsigned x=0;x<828;x++)',a)
s=s[:a]+"""        const struct c30_view *old=&c30_view[(b&1)^1];
        if(b>1 && c33_same(old,&c24,tile,output+1440)){
            memcpy(&view->data[98*tile],&old->data[98*tile],sizeof(c33_raw[tile]));
            memcpy(&view->mask[4*tile],&old->mask[4*tile],4*sizeof(unsigned));
            bad=prior[tile].bad;seam=prior[tile].seam;maxerr=prior[tile].maxerr;
            valid=prior[tile].valid;varied=prior[tile].varied;saved=98;
        }else{
        if(b)memcpy(c33_raw[tile],(const void *)(output+1440),sizeof(c33_raw[tile]));
        for(unsigned y=1;y<=98;y++){
            unsigned at=((2*y+1)*56-100)*128/100,k=at>>8,row=y-1;
"""+s[b:]
sub('        unsigned after=ahead?',"""        }
        prior[tile]=(struct c33_stats){bad,seam,maxerr,varied,valid};
        unsigned after=ahead?""")
a=s.index('        hakios_say("manet-gpu: c33 id=')
b=s.index('        if(b)memcpy(view->input',a)
logs=s[a:b]
s=s[:a]+"""        notes[tile]=(struct c33_note){retired,begin,checked,before,after,saved,prior[tile]};
        }
"""+s[b:]
sub('        uint64_t start=task->start,kick=task->kick;','')
sub('        uint64_t end=c22_now();\n        if(b)hakios_say("manet-gpu: c32 batch=',"""        uint64_t end=c22_now();
        for(unsigned tile=0;tile<(b?4u:1u);tile++){
            const struct c33_note *note=&notes[tile];
            const struct c33_stats *st=&note->stats;
            unsigned index=tasks[tile].index,position=tasks[tile].pos;
            uint64_t start=tasks[tile].start,kick=tasks[tile].kick;
            uint64_t retired=note->retired,begin=note->begin,checked=note->checked;
            unsigned before=note->before,after=note->after,saved=note->saved;
"""+logs.replace('pos,guard,bad,seam,maxerr,varied,valid,','position,0u,st->bad,st->seam,st->maxerr,st->varied,st->valid,')+'        if(b)hakios_say("manet-gpu: c32 batch=')
p.write_text(s)
