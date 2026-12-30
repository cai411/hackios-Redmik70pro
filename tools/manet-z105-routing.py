"""Prefer a repeated, compact, vertically filtered texture to a speculative second band."""
from pathlib import Path
import runpy


def attach(parts):
    t=Path(__file__).parent
    for step in ('z104-routing','z105-matrix','z105-cc'):
        parts=runpy.run_path(str(t/f'manet-{step}.py'))['attach'](parts)
    name='manet-z82-sample.inc'
    src=parts[name]
    def edit(old,new):
        nonlocal src
        if src.count(old.encode())!=1:raise ValueError((name,old))
        src=src.replace(old.encode(),new.encode())

    # A hint is never a hit. Limit extra probes to full-width, unit-scale
    # rows. Geometry, tap checks and per-row reference audits stay unchanged.
    start='static int c78_sample('
    edit(start,'''static uint64_t c105_start;
static unsigned c105_probe,c105_defer,c105_compact,c105_pair,c105_age;
static int c105_hint(unsigned k,unsigned n,const uint8_t *sd){
    return k==2 && n>=96 && n<=256 && z22_word(sd+52)==32768 && z22_word(sd+56)==65536;
}
/* Keep the same fractional Y phase but begin near the first source row.
 * Confirm the observed row still belongs to this plan before submitting. */
static int c105_plan(struct za_strip *p,const struct z22_view *v,unsigned n){
    struct z22_view first=*v;
    first.qy&=255;
    int rc=za_plan(p,&first,n);
    if(rc || za_line(p,v->qy)<0)return 1;
    return 0;
}
'''+start)
    edit('(rank && ZB_GET(c97_hold))','(rank && ZB_GET(c97_hold) && !c105_hint(k,n,sd))')
    edit('    if(second && (!geometry', '''    int compact=second && c105_hint(k,n,sd) && v.key.w==n &&
        v.key.h>=16 && v.key.h<=ZA_ROWS && (v.qy&255);
    if(compact){c105_probe++;second=0;}
    if(second && (!geometry''')
    edit('    if(now<owner->next', '''    if(second && (now<c105_start || now-c105_start<200000)){c105_defer++;goto end;}
    if(now<owner->next''')
    edit('int reason=second?c97_plan', '''int reason=compact?c105_plan(&strip,&v,n):second?c97_plan''')
    edit('        if(second)c97.paired++;','''        if(second)c97.paired++;
        if(second || compact){
            c105_compact=compact;c105_pair=second;c105_age=(unsigned)(now-c105_start);
        }''')
    edit('        ZB_SET(c97_hold,1);','        c105_start=now;ZB_SET(c97_hold,1);')
    edit('    c95_dump();c97_dump();',r'''    c95_dump();c97_dump();
    say("manet-z105: held=%u probes=%u deferred=%u compact=%u pair=%u age=%u\n",
        ZB_GET(c97_hold),c105_probe,c105_defer,c105_compact,c105_pair,c105_age);''')
    parts[name]=src
    return parts
