"""Run the staged three-band test with a busy ring before the first packet."""
from pathlib import Path
p=Path(__file__).with_name('manet-z109-strip-test.py')
src=p.read_text()
anchor='        assert(!c78_sample(1,reference78,sd,256,out,0xffffffffu) && pending && c23_gate);'
assert src.count(anchor)==1
src=src.replace(anchor,r'''
        unsigned sent=c78_sent,prior=c23_sent,old_ready=c23_ready,oldpoly=c50_current.polygon;
        assert(!c23_pending && !c23_gate && !c108_pending && !c78_stats[4][0].submitted);
        c50_current.polygon=824;
        for(unsigned fault108=0;fault108<8;fault108++){
            c23_gate=1;
            c76_owner=fault108==0?824:0;
            c100_owner=fault108==1?824:0;
            c87_owner=fault108==2?824:0;
            if(fault108==6){c23_gate=0;c23_pending=1;c23_ready=0;}
            assert(!c78_sample(1,reference78,sd,256,out,0xffffffffu) && !pending);
            assert(c108_pending && c108.saved==1 && !c78_lanes->lock && c78_sent==sent);
            if(fault108==0)assert(c108.live==1);
            if(fault108==1)assert(c108.whole==1);
            if(fault108==2)assert(c108.panel==1);
            if(fault108==6)assert(c108.collect==1 && !c23_gate);
            c23_pending=0;c23_ready=old_ready;c23_gate=1;
            assert(!c78_sample(1,reference78,sd,256,out,1) && c108.waiting==1 && c108.saved==1);
            c108_drain();assert(c108.busy==1 && !pending && c23_gate && !c78_lanes->lock);
            c23_gate=0;c76_owner=c100_owner=c87_owner=0;
            c23_pending=1;c23_ready=0;c108_drain();
            assert(c108.unready==1 && !c23_gate && !pending && c108_pending && !c78_lanes->lock);
            c23_pending=0;c23_ready=old_ready;
            if(fault108==0)stamp=c108.then+C108_TTL;
            if(fault108==1)c76_held=0;
            if(fault108==2)c56_phase=3;
            if(fault108==3)c23_sent=CA23_LIMIT-C72_RESERVE;
            if(fault108==4)zc_reject[1]=1;
            if(fault108==5)c23_closed=1;
            if(fault108==6)c78_fault=1;
            if(fault108==7){
                uint8_t *none=NULL;
                memcpy(info,&none,8); /* The producer has already released its descriptor. */
                c78_sent++; /* Mask used the queue first. */
                c108_drain();memcpy(info,&data,8);
                assert(c108.drained==1 && !c108_pending && c108.delay==c108.submit-c108.save);
                assert(c108.other==1 && !c108.direct && c108.retries==3);
                assert(c78_sent==sent+2 && c78_lanes->strip.io.tag==c78_sent && c78_lanes->lock);
                assert(pending && c23_gate && c78_stats[4][0].submitted==1);
                c108_drain();assert(c78_sent==sent+2 && c23_gate);
                break;
            }
            c108_drain();
            assert(!c108_pending && !c23_gate && !c78_lanes->lock && !pending && c78_sent==sent);
            assert(!c78_stats[4][0].submitted && c108.expired==(fault108==0) && c108.canceled==(fault108!=0));
            c23_sent=prior;c76_held=c56_phase=4;zc_reject[1]=0;c23_closed=0;c78_fault=0;
            memset(&c108,0,sizeof(c108));c106_repeat=0;
        }
        c50_current.polygon=oldpoly;
''')
src=src.replace('puts("PASS 3x256 packed texture, exact edges, both taps, source change, fractional shift, flags");',
                'assert(c108.use>=c108.check && c108.check>=c108.submit && c108.submit>0); puts("PASS deferred 3x256, shared ring, retry, expiry, end, phase, budget, fault, producer lifetime, retag, both taps");')
exec(compile(src,str(p),'exec'),dict(__file__=str(p)))
