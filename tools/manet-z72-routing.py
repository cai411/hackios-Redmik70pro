"""Reserve four live whole-panel jobs separately from cached tiles and spans."""
from pathlib import Path
def attach(parts):
    def edit(name,old,new):
        k='manet-z'+name+'.inc'
        if parts[k].count(old.encode())!=1: raise ValueError((k,old))
        parts[k]=parts[k].replace(old.encode(),new.encode())
    parts['manet-z72-budget.inc']=Path(__file__).with_name('manet-z72-budget.inc').read_bytes()
    k='23-client'
    edit(k,"static int c23_begin(unsigned group,unsigned w,unsigned h){\n    if(!c23_window() || c23_sent>=CA23_LIMIT || c23_failed>=2 || c23_slow>=2)return 0;",
         """#include "manet-z72-budget.inc"
static int c72_begin(unsigned group,unsigned w,unsigned h,unsigned full){
    if(!c23_window() || !c72_allowed(full) ||
       (full && (w!=CA23_WIDTH || h!=CA23_HEIGHT || c23_pending)))return 0;""")
    edit(k,'    c55_prepare(c23_sent++,group);',"""    c72_current=full;
    if(full)c72_full++;
    c55_prepare(c23_sent++,group);""")
    edit(k,'static unsigned c47_sampled,c47_checked;',"""static int c23_begin(unsigned group,unsigned w,unsigned h){
    return c72_begin(group,w,h,0);
}
static unsigned c47_sampled,c47_checked;""")
    edit(k,'if(c23_elapsed>8000)c23_slow++;',"""if(c72_current){
        if(c23_elapsed>16667)c72_slow++;
    }else if(c23_elapsed>8000)c23_slow++;""")
    edit(k,'(!c70_issue(&r) &&','((!c72_current || !c70_issue(&r)) &&')
    edit(k,'    c55_times();','    c55_times();\n    c72_dump();')
    k='41-plane'
    edit(k,'    ZB_ADD(c41_valid);',"""    unsigned full=!token && w==828 && h==1792 && !x && !y0 && !l && !top &&
                  rw==828 && rh==1792 && rp==832;
    if(full)ZB_ADD(c72_rect);
    ZB_ADD(c41_valid);""")
    edit(k,'if(!zb_lock(&c23_gate)){ZB_ADD(c41_busy);return 0;}',
         'if(!zb_lock(&c23_gate)){if(full)ZB_ADD(c72_skip[0]);ZB_ADD(c41_busy);return 0;}')
    edit(k,'reason=11;if(c23_time()<ZB_GET(c24_touch_until) ||\n       c41_jobs>=2 || c41_elapsed>8000)goto skip;',
         """reason=11;
    if(full){
        if(!c72_allowed(1))goto skip;
    }else if(c23_time()<ZB_GET(c24_touch_until) ||
             c72_local>=C72_LOCAL || c72_local_us>8000)goto skip;""")
    # Check both bindings before charging a job or advancing its sequence.
    edit(k,'    reason=14;if(!c23_begin(group-1,rw,rh))goto skip;','    reason=14;if(!c72_allowed(full))goto skip;')
    edit(k,'    if(mixed)ZB_ADD(c41_mixed);',"""    reason=16;if(full && !c41_check(dst,1))goto skip;
    reason=14;if(!c72_begin(group-1,rw,rh,full))goto skip;
    if(full){
        if(mixed)ZB_ADD(c72_mixed);
    }else ZB_ADD(c72_local);
    reason=15;
    if(mixed)ZB_ADD(c41_mixed);""")
    edit(k,'    if(!c41_check(dst,1))goto skip;',"""    if(full){
        ZB_ADD(c72_checked);
        if(c41_elapsed>c72_peak)c72_peak=c41_elapsed;
    }else ZB_SET(c72_local_us,c41_elapsed);
    reason=17;if(!c41_check(dst,1))goto skip;
    c72_on=full;""")
    edit(k,'    c42_drop(reason);ZB_ADD(c41_skip);','    if(full)ZB_ADD(c72_skip[reason]);\n    c42_drop(reason<16?reason:15);ZB_ADD(c41_skip);')
    edit(k,'    if(ZB_GET(c41_jobs)>=2 || ZB_GET(c41_elapsed)>8000)return 0;',"""    int panel=w==828 && h==1792;
    if(panel)ZB_ADD(c72_candidate);
    else if(ZB_GET(c72_local)>=C72_LOCAL || ZB_GET(c72_local_us)>8000)return 0;""")
    for i in range(8):
        for index,fun in enumerate(('c52_drop','c42_drop')):
            old=('return %s(%d);'%(fun,i)).encode()
            key='manet-z41-plane.inc'
            if old not in parts[key]:raise ValueError(old)
            parts[key]=parts[key].replace(old,b'{if(panel)ZB_ADD(c72_pre[%d]);'% (i+8*index)+old+b'}')
    edit(k,'    if(c41_count==828*1792)ZB_ADD(c41_whole);',"""    if(c72_on){
        c72_used+=c41_count;
        if(c41_count==828*1792)c72_whole++;
    }
    if(c41_count==828*1792)ZB_ADD(c41_whole);""")
    edit(k,'if(y==c52_h)ZB_ADD(c41_equal);','if(y==c52_h){ZB_ADD(c41_equal);if(c72_on)c72_equal++;}')
    edit('53-operand','ZB_GET(c41_jobs)>=2 || ZB_GET(c41_elapsed)>8000',
         'ZB_GET(c72_local)>=C72_LOCAL || ZB_GET(c72_local_us)>8000')
    return parts
