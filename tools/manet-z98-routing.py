"""Controlled comparison: keep both z97 strips and restore z95 pair admission."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z97-routing.py'))['attach'](parts)
    def edit(a,b):
        if parts[key].count(a.encode())!=1:raise ValueError((key,a))
        parts[key]=parts[key].replace(a.encode(),b.encode())
    key='manet-z76-live.inc'
    edit('''    if(pair && p==4 && now<c76_next && c97_cost(&c97_down,now)>=2083){
        c97_down.blocked++;ZB_SET(c23_gate,0);return 0;
    }
''','')
    edit('''Stop borrowing
 * when recent synchronous waits already cost 1/8 of a 60 Hz interval.
 * An ineligible polygon renders immediately via the ordinary path.''',
         'Measure burst cost only.')
    key='manet-z82-sample.inc'
    edit('static int c78_sample(','''/* Per-slot counters share the existing lock. They never affect selection. */
struct c98_trace {unsigned checked,failed,stale,patched,disabled;};
static struct c98_trace c98[2];
static int c78_sample(''')
    edit('if(!c78_same(l,&v,(unsigned)row)){changed=1;continue;}',
         'if(!c78_same(l,&v,(unsigned)row)){if(rank)c98[j-1].stale++;changed=1;continue;}')
    edit('if(l->validated[row]&0x80000000u)goto end;',
         '''if(l->validated[row]&0x80000000u){if(rank)c98[j-1].disabled++;goto end;}
                if(rank)c98[j-1].checked++;''')
    edit('c79_fixed[slot][row]=fixes;', 'if(rank)c98[j-1].patched++;\n                        c79_fixed[slot][row]=fixes;')
    edit('else{s->diff++;','else{if(rank)c98[j-1].failed++;s->diff++;')
    edit('    c95_dump();c97_dump();',r'''    c95_dump();c97_dump();
    for(unsigned i=0;i<2;i++){
        const struct c98_trace *s=c98+i;
        say("manet-z98: slot=%u checked=%u failed=%u stale=%u patched=%u disabled=%u\n",
            i,s->checked,s->failed,s->stale,s->patched,s->disabled);
    }''')
    return parts
