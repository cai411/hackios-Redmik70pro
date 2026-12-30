from hashlib import sha256
from pathlib import Path
tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
old=base/'var53c37z20c-clean/hk/drivers'
assert Path.cwd()==base/'var53c37z20d-clean'
def read(name):
    return (tools/('manet-z20d-'+name)).read_text()
def source(name,sha):
    data=(old/name).read_bytes()
    assert sha256(data).hexdigest()==sha
    return data.decode()
def emit(name,s):
    dst=Path('hk/drivers')/name
    if dst.read_bytes() not in ((old/name).read_bytes(),s.encode()):raise ValueError(dst)
    dst.write_bytes(s.encode())
def change(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)
def between(s,a,b):
    return s[s.index(a):s.index(b,s.index(a))]
fb='iokit/MiniIOMobileFramebuffer.cpp'
batch='board/manet-var53c23-batches.h'
worker='board/manet-var53c20-worker.h'
a=source(fb,'f05fe0b06917a91ee5301cd9b7676254596de05e46caa59a7b3fb6a59f84ce1a')
b=source(batch,'c75645266458aea2ba4370fffd0c94441ddf177a6e00ffeaab8160be4e671970')
w=source(worker,'b5e03f583a22cf90024a6e458b63cb388c6aba23fef575f55b8490129e807844')
# Share existing pixel-centre and equality implementations with the board.
equal=between(a,'static inline uint64_t wordK','/* snapshotK').replace('wordK','d30_word').replace('equalK','d30_equal')
sample=between(b,'static uint32_t u_sample','static bool u_run').replace('u_sample','d30_sample').replace('unsigned v)','unsigned v,unsigned width,unsigned height)').replace('U_SRC_WIDTH','width').replace('U_SRC_HEIGHT','height')
block=read('frame.h')+read('map.inc')+equal+sample+'''
static bool d30_available;
static void d30_clean(uint8_t *row,unsigned begin,unsigned end){
    for(unsigned at=begin&~63u;at<end;at+=64)
        __asm__ volatile("dc cvac, %0"::"r"(row+at):"memory");
}
'''+read('compose.inc')+read('queue.inc')
b=change(b,'    unsigned frame, sid, ok, done;', '    unsigned frame, sid, ok, done, full;')
b=change(b,'    slot->atlas.n=0;', '    slot->atlas.n=0;slot->full=0;')
b=change(b,'static bool v_run(', '#ifndef B53_HOST\n'+block+'#endif\nstatic bool v_run(')
b=change(b,'if (*head >= 7900)', 'if (*head >= 7700)')
b=change(b,'        if (!v_job(a,ring,head,src,dst,seq))', '''#ifndef B53_HOST
        if(v_slots[(seq-1)&1].full){
            if(!d30_job(a,ring,head,src,dst,seq)){safe=false;break;}
        }else
#endif
        if (!v_job(a,ring,head,src,dst,seq))''')
w=change(w,'    bool ok=c19_submit(4,0xff2655b0u);','''#ifndef B53_HOST
    if(c16_warm==2 && c19.device.drained && c19.device.removed)d30_available=d30_map();
    hakios_say("manet-c30: d30 mapped=%u bytes=%u\\n",(unsigned)d30_available,D30_ALLOC_BYTES);
#endif
    bool ok=c19_submit(4,0xff2655b0u);
#ifndef B53_HOST
    if(d30_available){
        if(!ok || !c19_idle() || c19.done!=4 || !c19.device.drained ||
           !c19.device.removed || c19.failed || c19.busy)
            panic("manet-d30: retain mappings until idle");
        d30_unmap();
    }
#endif''')
a=change(a,'struct SpanK {',read('frame.h')+'struct SpanK {')
a=change(a,'\tfComposing = false;\n\tif (scanned != NULL) {','\tfComposing = false;\n'+read('layers.inc')+'\tif(mode30){ /* already presented */ }\n\telse if (scanned != NULL) {')
a=change(a,'    bool warmedZ15b=false;',r'''    if(mode30 || answer30.failed){
        IOLog("manet-c30: d30 f=%u s=%u m=%u l=%u n=%u e=%u px=%u c=%u t=%u g=%u w=%u b=%u v=%u d=%u r=%u bad=%u h=%u err=%u\n",
          fSwapsShown,swapWord(swap,SWAP_SURFACE(0)),mode30,count30,answer30.seq,answer30.fence,
          answer30.pixels,answer30.commands,answer30.stage,answer30.gpu,answer30.latency,answer30.write_us,
          answer30.checks,answer30.maxerr,answer30.samples,answer30.mismatch,answer30.hash,answer30.failed);
    }
    bool warmedZ15b=false;''')
a=change(a,'if ((phase>=2 && phase<=9 && !requestV) || requestV==1)', 'if ((phase>=2 && phase<=9 && !requestV && !mode30) || requestV==1)')
a=change(a,'if (requestV && phaseX>=2 && phaseX<=9)', 'if ((requestV || mode30) && phaseX>=2 && phaseX<=9)')
a=change(a,'    if(z5p==8 || z5p==9){','''    if(!index && z5p>=2 && z5p<=9 && manet_z4_status()){
        // The worker is on slow core 1. Keep the presenter on 0 so the two
        // faster CPUs are available to the render server and SpringBoard.
        want=true;
    }else if(z5p==8 || z5p==9){''')
a=change(a,between(a,'\tfVSyncTime += period;', '\n}'),read('sync.inc'))
# Move thread accounting outside the queue lock. Preserve timestamps and IDs.
a=change(a,'''            IOLockLock(fOwner->fSwapLock);
            fOwner->fBeginL[sidL&31].id=sidL;
            uint64_t nowR[16], prevR[16];
            manet_submit_times(nowR);''','''            uint64_t nowR[16], prevR[16];
            manet_submit_times(nowR);
            IOLockLock(fOwner->fSwapLock);
            fOwner->fBeginL[sidL&31].id=sidL;''')
a=change(a,'''                IOLockLock(fOwner->fSwapLock);
                manet_submit_times(endNow);''','''                manet_submit_times(endNow);
                IOLockLock(fOwner->fSwapLock);''')
emit(fb,a)
emit(batch,b)
emit(worker,w)
