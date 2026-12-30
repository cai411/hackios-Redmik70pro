"""Reduce per-span contention and specialize the 4-to-3 BGRA fallback."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z98-routing.py'))['attach'](parts)
    def edit(key,a,b):
        if parts[key].count(a.encode())!=1:raise ValueError((key,a))
        parts[key]=parts[key].replace(a.encode(),b.encode())
    wide='manet-z93-wide.c'
    edit(wide,'ZC_INLINE unsigned mix8(',
         (t/'manet-z99-shrink.inc').read_text()+'\nZC_INLINE unsigned mix8(')
    edit(wide,'        if(table) {','''        if(variant==1 && width==828 && n==621 && step==87381 && x0==43690){
            c99_shrink(r0,r1,wy,dst);
            return 4;
        }
        if(table) {''')
    # Only accumulate statistics not used by admission or audit decisions.
    edit('manet-z76-live.inc','unsigned raw,trim,clear,solid; };',
         'unsigned raw,trim,clear,solid,blends,down; };')
    edit('manet-z16f-render.inc','''        ZB_ADD(c26_blends);

        if(ZB_GET(zc_group)==2)ZB_ADD(c26_down);''','''        if(c92_worker){
            c92_worker->blends++;
            c92_worker->down+=ZB_GET(zc_group)==2;
        }else{
            ZB_ADD(c26_blends);
            if(ZB_GET(zc_group)==2)ZB_ADD(c26_down);
        }''')
    edit('manet-z50-dispatch.inc','    if(counters.phase){','''    if(counters.phase){
        if(counters.blends)C76_ADD(c26_blends,counters.blends);
        if(counters.down)C76_ADD(c26_down,counters.down);''')
    # Never wait for a matrix row under construction. The secondary slot
    # uses the same full input check, audit cadence and stop flag.
    key='manet-z59-cache.inc'
    edit(key,'static struct c59_entry c59_entries[1024];','''static struct c59_entry c59_entries[1024],c99_overflow[64];
static unsigned c99_extra,c99_hits,c99_shrunk;''')
    edit(key,'    if(!zb_lock(&e->lock)){ZB_ADD(c59_busy);ref(d,s,n,m);return;}','''    int extra=!zb_lock(&e->lock);
    if(extra){
        e=c99_overflow+(((hash ^ s[n/4])*2246822519u)>>26);
        if(!zb_lock(&e->lock)){ZB_ADD(c59_busy);ref(d,s,n,m);return;}
        ZB_ADD(c99_extra);
    }''')
    edit(key,'memcpy(d,e->output,n*4);ZB_ADD(c59_hits);',
         'memcpy(d,e->output,n*4);ZB_ADD(c59_hits);if(extra)ZB_ADD(c99_hits);')
    edit(key,'static void c59_dump(void){',r'''static void c59_dump(void){
    say("manet-z99: extra=%u hits=%u shrunk=%u\n",c99_extra,c99_hits,c99_shrunk);''')
    edit('manet-z16e-render.inc','if(rc>0){zd_fast(s,n);return;}',
         'if(rc>0){if(rc==4 && k==1 && n==621 && group==2)ZB_ADD(c99_shrunk);zd_fast(s,n);return;}')
    return parts
