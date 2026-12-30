"""Prioritise exact 828 wide intermediates and verified ordered background reuse."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z89-routing.py'))['attach'](parts)
    def edit(key,a,b):
        k='manet-z'+key+'.inc'
        if parts[k].count(a.encode())!=1:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    parts['manet-z90-upstream.inc']=(t/'manet-z90-upstream.inc').read_bytes()
    edit('23-client','static unsigned c47_sampled,c47_checked;', '''static unsigned c47_sampled,c47_checked;
static unsigned c90_rotate;''')
    edit('23-client','        if(sampled && y && y+1<r->height && ((y+r->seq)&31))continue;', '''        if(sampled && y && y+1<r->height && ((y+r->seq)&31))continue;
        if(c90_rotate && !c23_pending && !c72_current && r->width==816 && r->pitch==816 &&
           y && y+1<r->height && ((y+c90_rotate-1)&7))continue;''')
    edit('76-live','#include "manet-z89-source.inc"','#include "manet-z89-source.inc"\n#include "manet-z90-upstream.inc"')
    edit('76-live','    ZB_ADD(s->large);','''    ZB_ADD(s->large);
    int upstream=c90_target(t);
    if(upstream)ZB_ADD(c90_stat[p].targets);''')
    edit('76-live','    if(t->scale76 && !t->desktop && ZB_GET(c77_ready[p])>=8 &&','    if(!upstream && t->scale76 && !t->desktop && ZB_GET(c77_ready[p])>=8 &&')
    edit('76-live','    if(!slot || (slot==1 && !t->scale76 && !large_target) || now<c76_next || now<ZB_GET(c24_touch_until) || !c23_collect() || !c72_allowed(0) ||', '''    /* Release at most one follow-up layer per pair of normal slots.
     * Keep both phase and global job limits. No borrowing across touches. */
    int pair=upstream && (s->jobs&1) && c90_recent(t,p,(unsigned)now) &&
             c77_slot(s->jobs-1,now>=at?now-at:0) && s->peak<=3000;
    if((!pair && (!slot || now<c76_next || (slot==1 && !upstream && !t->scale76 && !large_target))) ||
       now<ZB_GET(c24_touch_until) || !c23_collect() || !c72_allowed(0) ||''')
    edit('76-live','    if(large_target)ZB_ADD(c89_stats[p].priority);', '''    c90_start(t,p,(unsigned)now,pair);
    if(large_target)ZB_ADD(c89_stats[p].priority);''')
    edit('76-live','        c89_save(&t,d,r.n,C89_GPU);','''        if(c90_phase)c90_record(y,r,t.polygon);
        c89_save(&t,d,r.n,C89_GPU);''')
    edit('76-live','    memcpy(c23_src+pos,fg+l,4*(h-l));memcpy(c23_base+pos,bg+l,4*(h-l));','''    if(c90_phase)c90_pack(y,x+l,pos,fg+l,bg+l,h-l);
    else {memcpy(c23_src+pos,fg+l,4*(h-l));memcpy(c23_base+pos,bg+l,4*(h-l));}''')
    edit('76-live','    unsigned used=s->used;', '    unsigned used=s->used,mixed=s->mixed;')
    edit('76-live','        c23_issue(NULL);ok=c23_accept();','''        unsigned before=c47_checked;
        if(c90_phase){
            struct c90_stat *u=c90_stat+c90_phase;
            u->jobs++;u->area+=h*C76_W;u->tail+=h*C76_W-len;
            /* First two and every eighth packet are checked in full.
             * Always check both ends. Rotate across interior rows. */
            if(u->jobs>2 && u->jobs%8 && h>=12 && !c23_failed && !c23_bad)
                c90_rotate=1+((u->jobs-3-(u->jobs/8))&7);
            else u->full++;
        }
        c23_issue(NULL);ok=c23_accept();
        c90_rotate=0;
        if(c90_phase)c90_stat[c90_phase].check+=c47_checked-before;''')
    edit('76-live','    unsigned wrote=s->used!=used;', '''    c90_close(t,s->used-used,s->mixed-mixed,ok);
    unsigned wrote=s->used!=used;''')
    edit('76-live','    c89_dump();','    c89_dump();c90_dump();')
    # Use the same sparse page grid at both ends. Never suppress a real draw.
    edit('89-source','n<=828 && k>=a &&','n<=828 && !(k&0x7000) && k>=a &&')
    return parts
