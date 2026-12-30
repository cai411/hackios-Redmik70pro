"""Reserve early slots for larger draws, and let a validated follow-up
use them regardless of packet parity. Keep the z91 commit checks."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z91-routing.py'))['attach'](parts)
    def edit(key,a,b):
        k='manet-z'+key+'.inc'
        if parts[k].count(a.encode())!=1:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    # A partial input batch only writes src/base. The held gate excludes
    # submitters. Pending GPU work and saved tile ownership still veto.
    edit('90-upstream','c90_last.seq==c23_seq && !c23_pending && !c23_count && !c74_saved;',
         '!c23_pending && !c74_saved && c90_last.seq==c23_seq;')
    edit('76-live','int pair=upstream && (s->jobs&1) && c90_recent(t,p,(unsigned)now)',
         'int pair=upstream && s->jobs && c90_last.depth<3 && c90_recent(t,p,(unsigned)now)')
    edit('76-live','/* Release at most one follow-up layer per pair of normal slots.',
         '/* Borrow at most one future slot. No burst past three layers.')
    edit('76-live','const uint8_t *state,unsigned *scaled){',
         'const uint8_t *state,unsigned *scaled,float *area){')
    edit('76-live','return dx*dy>=','*area=dx*dy;return *area>=')
    edit('76-live','int large=c76_geometry(v,n,state,&t->scale76);',
         'float area=0;int large=c76_geometry(v,n,state,&t->scale76,&area);')
    edit('76-live','    if((!pair && (!slot', '''    /* Leave the first 12 ms of a fresh slot to larger intermediate
     * draws. Never sleep, and never defer an overlapping follow-up. */
    if(!pair && upstream && !t->scale76 && slot==1 && area<24576 &&
       now-at<29000+43000*s->jobs){
        ZB_ADD(c92_stats[p].defer);ZB_SET(c23_gate,0);return 0;
    }
    if((!pair && (!slot''')
    edit('76-live','    c90_start(t,p,(unsigned)now,pair);','''    c90_start(t,p,(unsigned)now,pair);
    if(pair && !(s->jobs&1))c92_stats[p].even++;
    if(c90_follow && c23_count)c92_stats[p].partial++;''')
    edit('76-live','if(len>=(t.scale76?2048:C76_MIN)', '''unsigned compact=c90_follow && c90_matched>=2048 && len<C76_MIN && !t.scale76;
    if(len>=((compact || t.scale76)?2048:C76_MIN)''')
    edit('76-live','        if(ok){s->ok++;','        if(ok){if(compact)c92_stats[t.phase76].compact++;s->ok++;')
    # Aggregate only high-volume diagnostic counters on synchronous workers.
    # Restore the outer context if a worker enters a nested render.
    edit('76-live','#include "manet-z90-upstream.inc"','''#include "manet-z90-upstream.inc"
struct c92_stat { unsigned defer,even,partial,compact; };
static struct c92_stat c92_stats[5];
struct c92_local { struct c76_stats *phase; unsigned raw,trim,clear,solid; };
static _Thread_local struct c92_local *c92_worker;
#define C92_COUNT(field,value) do { unsigned z92_n=(value); if(z92_n){ \\
    if(c92_worker && c92_worker->phase==s)c92_worker->field+=z92_n; \\
    else C76_ADD(s->field,z92_n); }}while(0)''')
    for field,value in [('raw','n'),('trim','n'),('clear','h-l'),('solid','h-l'),('trim','n-(h-l)')]:
        k='manet-z76-live.inc'
        a=f'C76_ADD(s->{field},{value})'.encode()
        assert parts[k].count(a)==(2 if (field,value)==('trim','n') else 1)
        parts[k]=parts[k].replace(a,f'C92_COUNT({field},{value})'.encode())
    edit('50-dispatch','    zc_ref15(block,index);','''    struct c92_local *outer=c92_worker;
    struct c92_local counters={0};
    if(t.phase76>=2 && t.phase76<=4){
        counters.phase=c76_phase+t.phase76;c92_worker=&counters;
    }
    zc_ref15(block,index);
    c92_worker=outer;
    if(counters.phase){
        if(counters.raw)C76_ADD(counters.phase->raw,counters.raw);
        if(counters.trim)C76_ADD(counters.phase->trim,counters.trim);
        if(counters.clear)C76_ADD(counters.phase->clear,counters.clear);
        if(counters.solid)C76_ADD(counters.phase->solid,counters.solid);
    }''')
    edit('76-live','    struct c76_row *row=NULL;', '''    /* Both ends nonzero: no trim. A partial-alpha center over a
     * nonzero background rules out both memcpy cases. */
    if(!live && fg[0] && fg[n-1] && fg[n/2]<0xff000000u && bg[n/2])return 0;
    struct c76_row *row=NULL;''')
    edit('76-live','    c89_dump();c90_dump();',r'''    c89_dump();c90_dump();
    for(unsigned p=2;p<=4;p++){
        struct c92_stat *s=c92_stats+p;
        say("manet-z92: p=%u defer=%u even=%u partial=%u compact=%u\n",
            p*2,s->defer,s->even,s->partial,s->compact);
    }''')
    return parts
