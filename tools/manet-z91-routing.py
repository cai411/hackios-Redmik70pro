"""Keep the previous GPU output immutable and index it by live target coordinates."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z90-routing.py'))['attach'](parts)
    def edit(key,a,b):
        k='manet-z'+key+'.inc'
        if parts[k].count(a.encode())!=1:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    parts['manet-z91-rows.inc']=(t/'manet-z91-rows.inc').read_bytes()
    k='manet-z90-upstream.inc'
    s=parts[k].decode()
    parts[k]=(s[:s.index('static void c90_flip(')]+'#include "manet-z91-rows.inc"\n'+s[s.index('static void c90_record('):]).encode()
    edit('90-upstream','    if(c90_swapped)c90_flip();\n','')
    edit('90-upstream','c90_swapped,c90_matched;', 'c90_matched;')
    edit('90-upstream','when,swapped,depth;', 'when,depth;')
    edit('90-upstream','c23_time(),c90_swapped,depth','c23_time(),depth')
    edit('90-upstream','    c90_swapped=c90_follow=c90_phase=0;', '    c90_follow=c90_phase=0;')
    edit('90-upstream','s->linked+=c90_matched;s->chain++;','''s->linked+=c90_matched;s->chain++;
                    c91_stats[c90_phase].remap+=c91_remap;''')
    edit('90-upstream','static void c90_dump(void){','static void c90_dump(void){\n    c91_dump();')
    edit('76-live','    if((!pair && (!slot', '''    if(pair){
        /* A disjoint successor must wait for its normal time slot. */
        if(c91_intersects(v,n))ZB_ADD(c91_stats[p].accepted);
        else{ZB_ADD(c91_stats[p].skip);pair=0;}
    }
    if((!pair && (!slot''')
    return parts
