"""z20e builds the pinned z20d code in its own directory with scheduler changes."""
from pathlib import Path
tools=Path(__file__).resolve().parent
source_d=(tools/'manet-z20d-board.py').read_text()
assert source_d.count('emit(fb,a)')==1
exec(source_d[:source_d.index('emit(fb,a)')].replace('z20d-clean','z20e-clean'))
def extra(name):
    return (tools/('manet-z20e-'+name)).read_text()
# Use the scheduler's interactive preference. Keep the GPU worker on E1.
a=change(a,between(a,'    if(!index && z5p>=2','        if (!index && want)'), '    if(z5p==8 || z5p==9){\n')
a=change(a,'unsigned manet_d30(const struct d30_input *,',
    'unsigned manet_d31_live(void);\nunsigned manet_d30(const struct d30_input *,')
a=change(a,'if(!scanned && fGraphics && readyZ4 && phaseX>=2 && phaseX<=9 && gFilter &&',
    'if(!scanned && fGraphics && ((readyZ4 && phaseX>=2 && phaseX<=9) || manet_d31_live()) && gFilter &&')
# Use a short single record to keep the first swipe in the circular log.
a=change(a,between(a,'    if(mode30 || answer30.failed){','    bool warmedZ15b=false;'),'')
a=change(a,'        if(phase && phase<=9){\n            unsigned dt=prevK?',r'''        if(mode30 || answer30.failed){
            IOLog("manet-c30: D31 %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %llu %llu %llu\n",
                phase,fSwapsShown,swapWord(swap,SWAP_SURFACE(0)),mode30,count30,
                answer30.seq,answer30.fence,pixelsK,answer30.commands,answer30.stage,
                answer30.gpu,answer30.latency,answer30.write_us,answer30.checks,answer30.maxerr,
                answer30.samples,answer30.mismatch,answer30.hash,answer30.failed,
                (unsigned)micros(drawn-shown),prevK?(unsigned)micros(drawn-prevK):0,
                (unsigned)(prevK && submittedK>prevK?micros(submittedK-prevK):0),
                (unsigned)micros(pickedK-submittedK),(unsigned long long)micros(beginL),
                (unsigned long long)micros(submittedK),(unsigned long long)micros(drawn));
        }else if(phase && phase<=9){
            unsigned dt=prevK?''')
# Keep the full target current on a regular changed swap. No artificial swap.
b=change(b,'    if(d30.pixels){\n        if(d30.left)', '''    if(d30.pixels && frame%120==0){
        d30.top=d30.left=0;d30.right=D30_X;d30.bottom=D30_Y;
        d30.pixels=D30_X*D30_Y;
        for(unsigned y=0;y<D30_H;y++)d30.damage[y]=(struct d30_span){0,D30_X};
    }
    if(d30.pixels){
        if(d30.left)''')
b=change(b,'            if(reuse){\n                while(l+3', '''            if(reuse){
                if(y+2<r.h){
                    const uint8_t *ahead=row+2*layers[i].stride;
                    for(unsigned j=0;j<3312;j+=256){
                        __builtin_prefetch(ahead+j,0,0);
                        __builtin_prefetch(dst+2*D30_P*4+j,0,2);
                    }
                }
                while(l+3''')
b=change(b,'unsigned manet_d30(const struct d30_input *layers,',extra('live.inc')+
         'static unsigned d31_present(bool live,const struct d30_input *layers,')
b=change(b,'!report || !manet_z4_status() || !d30_available','!report || (!live && !manet_z4_status()) || !d30_available')
b=change(b,'    if(phase<2 || phase>9)return 0;', '    if(!live && (phase<2 || phase>9))return 0;')
b=change(b,'    if(!prior || __atomic_load_n(&v_slots[(prior-1)&1].done,__ATOMIC_ACQUIRE)!=prior)return 0;',
         '    if(!live && (!prior || __atomic_load_n(&v_slots[(prior-1)&1].done,__ATOMIC_ACQUIRE)!=prior))return 0;')
b=change(b,'    unsigned seq=manet_v_begin(frame,layers[0].sid,',
         '    unsigned seq=live?d31_begin(frame,layers[0].sid,begin,end):manet_v_begin(frame,layers[0].sid,')
b=change(b,'    struct v_slot *slot=&v_slots[(seq-1)&1];\n    uint64_t start=c22_now();',
         '    struct v_slot *slot=&(live?d31_slots:v_slots)[(seq-1)&1];\n    uint64_t start=c22_now();')
b=change(b,'    slot->full=1;\n    manet_z16_publish(seq);','''    slot->full=1;
    if(live){
        __atomic_store_n(&d31_request,seq,__ATOMIC_RELEASE);
        thread_wakeup(&d31_request);
    }else manet_z16_publish(seq);''')
b=change(b,'    struct v_slot *slot=&v_slots[index];\n    if(!slot->full',
    '    struct v_slot *slot=&(seq>V_FRAMES?d31_slots:v_slots)[index];\n    if(!slot->full')
b=change(b,'    bool audit=zb_stage(', '    bool audit=seq<=V_FRAMES && zb_stage(')
b=change(b,'    volatile uint32_t *texture=src+index*24576,*out=dst[index];',
         '    volatile uint32_t *texture=audit?src+index*24576:NULL,*out=audit?dst[index]:NULL;')
b=change(b,'#endif\nstatic bool v_run(',extra('service.inc')+'#endif\nstatic bool v_run(')
# Recreate the checked mapping from the same private wired memory. No new
# memory is allocated after the fourth ticket has returned and detached.
b=change(b,' || d30_mem || !y5_check()', ' || !y5_check()')
b=change(b,'    if(kmem_alloc(kernel_map,&d30_mem,','    if(!d30_mem && (kmem_alloc(kernel_map,&d30_mem,')
b=change(b,' || (d30_mem&16383))return false;', ' || (d30_mem&16383)))return false;\n    memset((void *)d30_mem,0,D30_TABLE_BYTES);')
w=change(w,'    if(ok){z11_worker();z18_worker();}',r'''    if(ok){z11_worker();z18_worker();}
    if(d30_available && z20_result==8 && c19.done==8 && c16_warm==7 &&
       !c19.busy && !c19.failed && c19_idle() && c19.device.drained && c19.device.removed &&
       c22_now()<cold26+61000000000ULL && d30_map()){
        bool run31=c19_submit(9,0xff317091u);
        if(!run31 || c19.done!=9 || !c19_idle() || !c19.device.drained ||
           !c19.device.removed || c19.busy || c19.failed)
            panic("manet-d31: retain mappings until idle");
        d30_unmap();
        hakios_say("manet-c30: live31 reset=1 drain=1 detached=1\n");
    }''')
ring='board/manet-var53c1-ring.h'
rr=source(ring,'06d279faded594c998f65a2c2fffaa9892b436e56ff5ddbe5734e0841fe48903')
rr=change(rr,'    pos+=5;\n    for(unsigned f=0;f<32;f++){','''    pos+=5;
#ifndef B53_HOST
    if(c16_warm==8 && z11_branch && (pos!=382 || !d31_loop(a,ring)))return false;
#endif
    for(unsigned f=0;f<32;f++){''')
touch='board/goodix.c'
tt=source(touch,'e116f0e786c3ec66c34aaa88eee9bb966e2451711c2eb316d0edb37fed6d0f04')
tt=change(tt,'manet_axis_loop(seconds >= 60 && seconds <= 300 ?','manet_axis_loop(seconds==345 ? 325000 : seconds >= 60 && seconds <= 300 ?')
emit(fb,a)
emit(batch,b)
emit(worker,w)
emit(ring,rr)
emit(touch,tt)
