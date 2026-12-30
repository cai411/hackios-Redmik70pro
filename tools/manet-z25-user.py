"""Desktop-first stats and bounded allocation-free span scheduling."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z24-user.py'))
base=prior['base']
stage=tools.parent/'out/z25-parts'
library=stage/'libhakios26.dylib'
library_pin='699024423463fefec678294f760476dd6b17fd9bc15e66453913c0e7c8380a1e'
def inputs():
    parts=prior['inputs']()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    # Same probe and same independent checks, with a synchronous barrier
    # between the presenter and the slow independent Vulkan startup.
    parts['probe25.m']=base['pinned'](tools/'manet-z16f1-probe.m',
        'da1732c66db42ceae19e0cea2e78ebedbcc103264c68e0acc67b2f212c61ea73')
    edit('probe25.m','void z6_probe(Log log)','static void prior_probe(Log log)')
    parts['probe25.m']+=b'\nextern void manet_z25_report(void);\n'+(tools/'manet-z19-metal.inc').read_bytes()
    edit('probe25.m','    prior_probe(log);','    prior_probe(log);\n    manet_z25_report();')
    edit('manet-z16f1-ready.inc','    z6_start(NULL);','    z6_start(NULL);\n}\nvoid manet_z25_report(void){')
    edit('manet-z16f1-ready.inc','    zc_dump();\n    zf_dump();\n    c23_dump();\n    c24_dump();\n    z24_finish();',
         '    c23_dump();\n    c24_dump();\n    z24_finish();\n    zc_dump();\n    zf_dump();')
    ca='manet-z23-client.inc'
    full='manet-z24-client.inc'
    edit(ca,'static uint64_t c24_touch_until;', '''static uint64_t c24_touch_until;
static unsigned c24_epoch,c25_priority,c25_deferred;''')
    edit(full,'static unsigned c24_epoch,c24_serial','static unsigned c24_serial')
    # Both accesses to priority hold c23_gate. Never delay cache hits.
    edit(ca,'    uint64_t now24=c23_time();','''    if(c25_priority && c25_priority==ZB_GET(c24_epoch)){
        ZB_ADD(c25_deferred);goto done;
    }
    uint64_t now24=c23_time();''')
    edit(full,'    c24.n+=added;','''    c24.n+=added;
    if(c24.n>=w && c24.overlap && ZB_GET(c24_sent)<24)c25_priority=epoch;''')
    edit(full,'c24.blocked=1;ZB_ADD(c24_conflict);','c25_priority=0;c24.blocked=1;ZB_ADD(c24_conflict);')
    edit(full,'    c24.blocked=1;ZB_ADD(c24_complete);','    c25_priority=0;c24.blocked=1;ZB_ADD(c24_complete);')
    edit(full,'static void c24_dump(void){','''static void c24_dump(void){
    say("manet-z25: deferred=%u\\n",ZB_GET(c25_deferred));''')
    # The old pair path always rejected group 0 and 3 after copying both rows.
    edit(full,'    if(!ZB_GET(c24_fb) && c23_time()<ZB_GET(c24_touch_until))return;',
        '''    unsigned group=ZB_GET(zc_group);
    if(!ZB_GET(c24_fb) && (!group || group>2 || !c23_window() ||
       c23_time()<ZB_GET(c24_touch_until)))return;''')
    edit(full,'    if(!c24.overlap)c24.overlap=c23_overlap(f->data,b->data,n);',
        '''    if(!c24.overlap){
        for(unsigned i=0;i<n;i++){
            unsigned a=f->data[i]>>24;
            if(a && a!=255 && (b->data[i]>>24)){c24.overlap=1;break;}
        }
    }''')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
