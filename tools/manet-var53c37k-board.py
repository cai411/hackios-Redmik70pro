"""Single full-screen base only. Keep GPU frames and multi-layer fallback intact."""
from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37j-clean'/p).read_bytes()
s=p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('bool            fComposing;',"""bool            fComposing;
    bool activeK,priorK,allowK;
    uint8_t *baseK;
    unsigned pixelsK,compareK;""")
sub('struct RowJob {',Path(__file__).with_name('manet-var53c37k-damage.h').read_text()+"""
struct RowJob {
    const SpanK *spansK;""")
sub('    job.mode34=0;',"""    job.spansK=nullptr;
    job.mode34=0;""")
sub('    if(job.workers34==1){',r"""    if(allowK && job.frame27 && job.window32==32 && filter && !job.over && !fDiff &&
       !fBackBuffer && fComposeBuffer && fComposeBuffer!=fBase && !fFlipCount &&
       fPanelWidth==1440 && fPanelHeight==3200 && fRowBytes==5760 &&
       px0==0 && py0==0 && px1==1440 && py1==3200 && cx0==0 && cy0==0 && cx1==1440 && cy1==3200 &&
       job.pixels && job.stride>=3312 && !(job.stride&3) && !((uintptr_t)fBase&7)){
        uint64_t t=mach_absolute_time();
        SpanK *spans=(SpanK *)(fComposeBuffer+1792*3312);
        pixelsK=snapshotK(fComposeBuffer,job.pixels,job.stride,spans,priorK && baseK==fBase && (job.frame27%120)!=0);
        compareK=(unsigned)micros(mach_absolute_time()-t);
        activeK=true;baseK=fBase;
        job.pixels=fComposeBuffer;job.stride=3312;
        job.spansK=spans+1792;
        if(!pixelsK)return;
        if(pixelsK<144000)job.workers34=1;
    }
    if(job.workers34==1){""")
sub('to = (uint32_t *) ((fBackBuffer ? fBackBuffer : fBase) + (size_t) y * fRowBytes);\n        if(job->frame27',"""if(job->spansK){
            cx0=job->spansK[y].lo;cx1=job->spansK[y].hi;
            if(cx0==cx1)continue;
        }
        to = (uint32_t *) ((fBackBuffer ? fBackBuffer : fBase) + (size_t) y * fRowBytes);
        if(job->frame27""")
sub('if (job->frame27 && line>=1680', 'if (!job->spansK && job->frame27 && line>=1680')
sub('for (uint32_t i = 0, n = (uint32_t) (cx1 - cx0); i < n; i++) {',"""if(job->spansK){
                /* Aligned doubleword stores on the direct device mapping. */
                volatile uint64_t *pairs=(volatile uint64_t *)out;
                for(unsigned i=0;i<(unsigned)(cx1-cx0);i+=2){
                    uint32_t c=column[i],d=column[i+1],w=weights[i],v=weights[i+1];
                    uint32_t a=from[c],b=from[d];
                    uint32_t l=w?blend(a,from[c+1],w):a;
                    uint32_t h=v?blend(b,from[d+1],v):b;
                    pairs[i/2]=l|((uint64_t)h<<32);
                }
                continue;
            }
            for (uint32_t i = 0, n = (uint32_t) (cx1 - cx0); i < n; i++) {""")
sub('    if(job->mode34){',"""    if(job->spansK && job->target==0){
        for(;;){
            unsigned y=__atomic_fetch_add(&job->cursor34,40u,__ATOMIC_RELAXED);
            if(y>=3200)break;
            drawRows(job,(int32_t)y,(int32_t)y+40,blendRow);
        }
        return;
    }
    if(job->mode34){""")
sub('fOver = false;',"""fOver = false;
    priorK=activeK;
    activeK=false;allowK=false;pixelsK=compareK=0;""")
sub('            drawLayer(s, src, dst);',"""            allowK=layer==0 && !fOver && !fBackBuffer && !fFlipCount && !fComposing;
            for(unsigned j=1;allowK && j<SWAP_LAYERS;j++)
                if(surfaces[j] || swapWord(swap,SWAP_SURFACE(j)))allowK=false;
            drawLayer(s, src, dst);
            allowK=false;""")
sub('fSwapsShown++;',r"""fSwapsShown++;
    if(fManetReadback){
        static uint64_t prevK;
        unsigned phase=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
        if(phase && phase<=7){
            unsigned dt=prevK?(unsigned)micros(drawn-prevK):0;
            IOLog("manet-c30: desk37 p=%u n=%u k=%u px=%u cmp=%u base=%u total=%u dt=%u\n",
                phase,fSwapsShown,(unsigned)activeK,pixelsK,compareK,(unsigned)micros(base28),
                (unsigned)micros(drawn-shown),dt);
        }
        prevK=drawn;
    }""")
p.write_text(s)
