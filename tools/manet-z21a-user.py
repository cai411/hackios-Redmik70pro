"""Independent z21a client. Same three-plane ABI as the generated kernel."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
stage=tools.parent/'out/z21a-parts'
library=stage/'libhakios26.dylib'
base=runpy.run_path(str(tools/'manet-z21-user.py'))
board=runpy.run_path(str(tools/'manet-z21a-source.py'))
once=base['once']
def inputs():
    parts=base['inputs']()
    parts['manet-z21-planes.h']=board['abi']().encode()
    c=parts['manet-z21-client.inc'].decode()
    stack=(tools/'manet-z21a-client.inc').read_text()
    c=once(c,'static inline unsigned ca21_hash(',stack+'\nstatic inline unsigned ca21_hash(')
    c=once(c,"_IOWR('H',46,struct ca21_live)","_IOWR('H',49,struct ca21_live)")
    c=once(c,'if(live.tag==e->tag','if(!live.third && live.tag==e->tag')
    c=once(c,'t>=ca21_next','t>=ZB_GET(ca21_next)')
    c=once(c,'ca21_next=t+80000;','ZB_SET(ca21_next,t+120000);')
    c=once(c,'const void *b,unsigned key){','const void *b,unsigned key,void *dst,unsigned ticket){')
    c=once(c,'        ca21_count++;','        ca21a_keep(dst,ticket,pair,ca21_ref[i]);\n        ca21_count++;')
    c=once(c,'ca21_collect(a,b,key);','ca21_collect(a,b,key,dst,n);')
    c=once(c,'    if((n&31u)!=7','    if(ca21a_live(a,b,dst,n))return true;\n    if((n&31u)!=7')
    # Two ordinary replies and four reserved chained replies per gesture.
    c=once(c,'unsigned direct=12*group;','unsigned direct=6*(group-1)+2;')
    c=once(c,'        struct ca21_event *e=&ca21_events[i];',
        r'''        struct ca21_event *e=&ca21_events[i];
        if(ca21a_depth[i]==3)say("manet-z16f: CA21A stack %u %u %u %u %u\n",
            e->tag,e->seq,e->used,ca21a_shared[i],ca21a_gap[i]);''')
    # Avoid computing the legacy hash twice on every CA row.
    c=once(c,'const void *b){\n    unsigned s,t;', 'const void *b,unsigned base_key){\n    unsigned s,t;')
    c=once(c,'unsigned h=zb_key(a,b)^','unsigned h=base_key^')
    c=once(c,'unsigned n){\n    if(!ZB_GET(zb_accel)', 'unsigned n,unsigned base_key){\n    if(!ZB_GET(zb_accel)')
    c=once(c,'unsigned key=ca21_hash(a,b);','unsigned key=ca21_hash(a,b,base_key);')
    parts['manet-z21-client.inc']=c.encode()
    legacy=parts['manet-z16f1-client.inc'].decode()
    legacy=once(legacy,'    unsigned key=zb_key(a->data,b->data);\n','')
    legacy=once(legacy,'    if(ca21_blend(a->data,b->data,out->data,n)){',
      '    unsigned key=zb_key(a->data,b->data);\n    if(ca21_blend(a->data,b->data,out->data,n,key)){')
    # Keep receiving the final bank independently of legacy audit status.
    legacy=once(legacy,'static void *ze_service(void *fd){','''static bool ca21a_pending(void){
    return ZB_GET(zb_status)!=5 || (ZB_GET(ca21_state)==3 && !ZB_GET(ca21_bad));
}
static void *ze_service(void *fd){''')
    legacy=legacy.replace('&& ZB_GET(zb_status)!=5','&& ca21a_pending()')
    legacy=once(legacy,'|| ZB_GET(zb_status)==5)return;','|| !ca21a_pending())return;')
    legacy=once(legacy,'    say("manet-z16e: poll=', '''    for(unsigned i=0;i<8 && ZB_GET(ca21_state)==3 && !ZB_GET(ca21_bad);i++){
        ca21_poll();
        if(ZB_GET(ca21_state)==3)usleep(1000);
    }
    say("manet-z16e: poll=''')
    parts['manet-z16f1-client.inc']=legacy.encode()
    return parts
library_pin='18c2f16c99eed818ded17ca7559a764d9ef4015d5966832081df924e328734df'
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    fn=base['prepare']
    fn.__globals__.update(stage=stage,library=library,inputs=inputs)
    if sys.argv[1:]==['--full']:
        fn.__globals__['expected_library']=library_pin
        base['verify'](True)
    elif not sys.argv[1:]:fn()
    else:raise SystemExit('use --full for offline verification')
