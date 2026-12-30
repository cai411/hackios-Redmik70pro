"""Flush the verified prefix before a second write to the same location."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z33-user.py'))
base=prior['base']
stage=tools.parent/'out/z34-parts'
library=stage/'libhakios26.dylib'
library_pin='4eb3d06fe4876c4d3bafdfa501df938a5367719e354aec0767df56bc502528d6'
def inputs():
    parts=prior['inputs']()
    def edit(key,value):
        name='manet-z32-client.inc'
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    edit('static void c32_finish(void){','''static unsigned c34_busy,c34_flush,c34_early,c34_small,c34_cut,c34_blocked;
static unsigned c34_existing(unsigned pos,unsigned n){
    unsigned count=0;
    while(n){
        unsigned bit=pos&63,k=n<64-bit?n:64-bit;
        count+=__builtin_popcountll((c32_work.marks[pos>>6]>>bit)&(~(uint64_t)0>>(64-k)));
        n-=k;pos+=k;
    }
    return count;
}
static void c32_finish(void){''')
    edit('    if(!c32_n || c32_block || c23_pending || c32_jobs>=8)return;', '''    if(!c32_n)return;
    ZB_ADD(c34_flush);
    if(c32_block || c32_jobs>=8){ZB_ADD(c34_blocked);return;}
    if(c23_pending){ZB_ADD(c34_busy);return;}''')
    edit('    if(h<2 || c32_n<1024 || c23_time()<ZB_GET(c24_touch_until))return;',
         '    if(h<2 || c32_n<1024 || c23_time()<ZB_GET(c24_touch_until)){ZB_ADD(c34_small);return;}')
    edit('unsigned added=c24_mark(&c32_work,y*828+x,n),off=', 'unsigned added=n-c34_existing(y*828+x,n),off=')
    edit('                c32_block=1;ZB_ADD(c32_conflict);','''                /* No new coverage bits have been set at this point. */
                ZB_ADD(c34_cut);c32_finish();
                c32_block=1;ZB_ADD(c32_conflict);''')
    edit('            memcpy(c32_work.f+off,fg,4*n);','''            c24_mark(&c32_work,y*828+x,n);
            memcpy(c32_work.f+off,fg,4*n);''')
    edit('            if(c32_n==828*1792)c32_finish();','''            if(c32_n==828*1792)c32_finish();
            else if((c32_n>>17)!=((c32_n-n)>>17) && !c32_opaque &&
                    (c32_r-c32_l)*(c32_b-c32_t)!=c32_n){
                ZB_ADD(c34_early);c32_finish();
            }''')
    edit('    c33_dump();',r'''    say("manet-z34: flush=%u busy=%u blocked=%u small=%u cut=%u early=%u\n",
        ZB_GET(c34_flush),ZB_GET(c34_busy),ZB_GET(c34_blocked),ZB_GET(c34_small),ZB_GET(c34_cut),ZB_GET(c34_early));
    c33_dump();''')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

