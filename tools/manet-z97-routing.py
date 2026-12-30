"""z95 with two regions of a recurring texture and bounded synchronous GPU bursts."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z95-routing.py'))['attach'](parts)
    parts['manet-z97-dual.inc']=(t/'manet-z97-dual.inc').read_bytes()
    def edit(a,b):
        if parts[key].count(a.encode())!=1:raise ValueError((key,a))
        parts[key]=parts[key].replace(a.encode(),b.encode())
    key='manet-z82-sample.inc'
    edit('#include "manet-z95-select.inc"','#include "manet-z95-select.inc"\n#include "manet-z97-dual.inc"')
    edit('if(g==ZB_GET(c79_full[mask]))return 0;',
         'if(g==ZB_GET(c79_full[mask]) || (rank && ZB_GET(c97_hold)))return 0;')
    edit('if(rank && row<0)c95.grid++;','''if(rank && row<0){
            c95.grid++;
            if(c97_outside(&l->strip,v.qy))c97.outside++;else c97.phase++;
        }else if(rank)c97.hit[j-1]++;''')
    edit('memcpy(dst,out,n*4);s->uses++;s->px+=n;','''memcpy(dst,out,n*4);s->uses++;s->px+=n;
            if(rank){c97.uses[j-1]++;c97.px[j-1]+=n;}''')
    edit('    if(rank){\n        if(covered)', '''    int second=rank && s->submitted==1 && ZB_GET(c97_hold);
    if(second && (!geometry || !c97_outside(&owner->strip,v.qy) ||
        owner->kind!=k || memcmp(&owner->strip.key,&v.key,sizeof(v.key))))goto end;
    if(rank){
        if(covered)''')
    edit('int reason=za_plan(&strip,&v,n);','''if(second && !c97_source(owner,&v)){
        c97.source++;owner->next=now+1000;ZB_SET(c23_gate,0);goto end;
    }
    int reason=second?c97_plan(&strip,&owner->strip,&v,n):za_plan(&strip,&v,n);
    if(reason && second)c97.reject++;''')
    edit('    if(rank)c95.selected++;','''    if(rank){
        c95.selected++;
        c97.first[s->submitted]=strip.top;
        c97.end[s->submitted]=strip.top+(int)strip.io.height;
        if(second)c97.paired++;
    }''')
    edit('owner->next=now+235000;', '''owner->next=now+235000;
    if(rank && !s->submitted && c97_wide(&strip)){
        ZB_SET(c97_hold,1);owner->next=now+33334;
    }''')
    edit('    c95_dump();','    c95_dump();c97_dump();')
    key='manet-z76-live.inc'
    edit('static uint64_t c76_next;', '''static uint64_t c76_next;
/* The queue gate serializes the last two completions. Stop borrowing
 * when recent synchronous waits already cost 1/8 of a 60 Hz interval.
 * An ineligible polygon renders immediately via the ordinary path. */
struct c97_budget {uint64_t at[2];unsigned wait[2],blocked,peak;};
static struct c97_budget c97_down;
static unsigned c97_cost(const struct c97_budget *b,uint64_t now){
    unsigned total=0;
    for(unsigned i=0;i<2;i++)if(now-b->at[i]<16667)total+=b->wait[i];
    return total;
}
static void c97_paid(struct c97_budget *b,uint64_t now,unsigned elapsed){
    unsigned total=c97_cost(b,now)+elapsed;
    if(total>b->peak)b->peak=total;
    b->at[1]=b->at[0];b->wait[1]=b->wait[0];
    b->at[0]=now;b->wait[0]=elapsed;
}''')
    edit('    if(pair){\n        /* A disjoint', '''    if(pair && p==4 && now<c76_next && c97_cost(&c97_down,now)>=2083){
        c97_down.blocked++;ZB_SET(c23_gate,0);return 0;
    }
    if(pair){
        /* A disjoint''')
    edit('c76_next=c23_time()+16667;', '''c76_next=c23_time()+16667;
        if(t.phase76==4)c97_paid(&c97_down,c76_next-16667,c23_elapsed);''')
    edit('    c89_dump();c90_dump();', r'''    c89_dump();c90_dump();
    say("manet-z97p: blocked=%u peak=%u\n",c97_down.blocked,c97_down.peak);''')
    return parts
