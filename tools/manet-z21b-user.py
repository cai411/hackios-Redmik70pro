"""Stage a z21a-compatible CA client with thread-local reduction and drag timings."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
root=tools.parent
stage=root/'out/z21b-parts'
library=stage/'libhakios26.dylib'
prior=runpy.run_path(str(tools/'manet-z21a-user.py'))
base=prior['base']
once=base['once']
library_pin='5e2caa59b3fd041daed5af2e18c349b16f2a7c8a85ddae6b0ba9c78ad9bf528a'

def many(src,key,replacement,n):
    if src.count(key)!=n:raise ValueError((key,src.count(key)))
    return src.replace(key,replacement)

def inputs():
    parts=prior['inputs']()
    for key in ('manet-z21b-stats.h','manet-z21b-fixed.inc'):
        parts[key]=(tools/key).read_bytes()
    c=parts['manet-z16f1-client.inc'].decode()
    c=once(c,'#define z16b_over zf_over','#include "manet-z21-over.h"\n#define z16b_over zf_over')
    c=once(c,'static unsigned ca21_served;', '''static unsigned zc_group;
#include "manet-z21b-stats.h"
static unsigned ca21_served;''')
    c=once(c,'static bool zd_change(', '#include "manet-z21b-fixed.inc"\nstatic bool zd_change(')
    c=once(c,'    unsigned n=ZB_ADD(zb_attempts);','''    ZP_SCOPE(ZB_GET(zc_group),ZP_STRIDE,6);
    unsigned n=ZB_ADD(zb_attempts);''')
    c=once(c,'''        z16b_over(a->data,b->data,out->data,ZB_N);
        ZB_ADD(zb_fast);''','''        zp_fixed_blend(a->data,b->data,out->data,n);
        ZB_ADD(zp_worker()->fixed);''')
    c=once(c,'zb_attempts,zb_fast,zb_hits','zb_attempts,zb_hits')
    c=once(c,'ZB_GET(zb_fast)','zp_fixed()')
    c=once(c,'    ZB_SET(zb_active,1);','    if(ZB_GET(zb_accel))zp_select();\n    ZB_SET(zb_active,1);')
    parts['manet-z16f1-client.inc']=c.encode()
    # Keep the sampler implementations and reference calls unchanged.
    s=(tools/'manet-z16e-render.inc').read_text()
    s=once(s,'static unsigned zc_group,zc_reject','static unsigned zc_reject')
    s=once(s,'static struct zd_stats zd_rows','''_Static_assert(ZP_D==(ZD_KINDS-1+ZD_MODES)*ZD_LENGTHS,"sampler bins");
static struct zd_stats zd_rows''')
    s=once(s,'    unsigned count=ZB_GET(s->calls);','''    struct zp_count sum=zp_sum(g,i*ZD_LENGTHS+b);
            unsigned count=sum.calls;''')
    s=once(s,'uint64_t fast=ZB_GET(s->fast);','uint64_t fast=sum.fast;')
    s=once(s,'ZB_GET(s->skipped)','sum.skipped')
    s=once(s,'zd_fast(struct zd_stats *s','zd_fast(struct zp_count *s')
    s=once(s,'zd_fallback(struct zd_stats *s','zd_fallback(struct zp_count *s')
    seq='unsigned ticket=ZB_ADD(s->calls),checked=ZB_GET(s->verify);'
    for a,key in (('mode','k'),('ZD_MODES+4','5')):
        s=once(s,f'[{a}][len];\n    '+seq,f'''[{a}][len];
    ZP_SCOPE(group,({a})*ZD_LENGTHS+len,{key});
    unsigned ticket=profile.ticket,checked=ZB_GET(s->verify);''')
    s=once(s,'zd_fallback(s,g,k,','zd_fallback(profile.count,g,k,')
    s=many(s,'zd_fast(s,','zd_fast(profile.count,',2)
    left,right=s.split('static void zc_draw5(')
    right=many(right,'ZD_INC(s->skipped,n);','ZD_INC(profile.count->skipped,n);',2)
    parts['manet-z16e-render.inc']=(left+'static void zc_draw5('+right).encode()
    s=parts['manet-z16f-render.inc'].decode()
    s=once(s,'#include "manet-z21-over.h"\n','')
    for a,key in (('k','7+k'),('3','10')):
        seq='unsigned seq=ZB_ADD(s->calls),checked=ZB_GET(s->verify);'
        indent='    ' if a=='k' else '        '
        s=once(s,f'[{a}][zf_bucket(n)];\n'+indent+'struct zd_stats *s=&b->row;\n'+indent+seq,
            f'''[{a}][zf_bucket(n)];
{indent}struct zd_stats *s=&b->row;
{indent}ZP_SCOPE(g,ZP_D+4*{a}+zf_bucket(n),{key});
{indent}unsigned seq=profile.ticket,checked=ZB_GET(s->verify);''')
    s=many(s,'zd_fast(s,','zd_fast(profile.count,',3)
    left,right=s.split('static void zf_draw(')
    right=many(right,'ZF_INC(s->skipped,1);','ZF_INC(profile.count->skipped,1);',2)
    s=left+'static void zf_draw('+right
    s=once(s,'if(!ZB_GET(s->calls))continue;','struct zp_count sum=zp_sum(g,ZP_D+4*k+j);\n        if(!sum.calls)continue;')
    s=once(s,'uint64_t fast=ZB_GET(s->fast);','uint64_t fast=sum.fast;')
    s=once(s,'ZB_GET(s->calls),','sum.calls,')
    # A failed reference trial increments the original skipped field.
    s=once(s,'ZB_GET(s->skipped),','sum.skipped+ZB_GET(s->skipped),')
    parts['manet-z16f-render.inc']=s.encode()
    parts['manet-z16f1-ready.inc']=once(parts['manet-z16f1-ready.inc'],b'    ca21_dump();',
        b'    ca21_dump();\n    zp_dump(ZB_GET(zp_armed),zp_packed);')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
