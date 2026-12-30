"""Reorder only complete offscreen base layers, preserving the scan-aware copy."""
from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c33a-clean'/p).read_bytes()
s='extern "C" unsigned manet_cached34(unsigned);\n'+p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('struct RowJob {',Path(__file__).with_name('manet-var53c34-plan.h').read_text()+"""
struct RowJob {
    unsigned mode34,workers34;""")
sub('int32_t rows = job->cy1 - job->cy0;',"""int32_t rows = job->cy1 - job->cy0;
    if(job->mode34){
        ManetSpan34 ranges[3];
        unsigned n=manetPlan34(job->window32,share,job->workers34,ranges);
        for(unsigned i=0;i<n;i++)
            drawRows(job,ranges[i].lo,ranges[i].hi,blendRow);
        return;
    }""")
k='job.over = fOver;\n\tif (fThreads <= 1 || fDiff || fHelpersStarted + 1 < fThreads) {\n\t\tdrawRows(&job, cy0, cy1, fBlendRow);'
sub(k,r"""job.over = fOver;
    job.mode34=0;
    job.workers34=(fThreads<=1 || fDiff || fHelpersStarted+1<fThreads)?1:fThreads;
    if(job.frame27 && job.window32<=28 && filter && !job.over && !fDiff &&
       fPanelWidth==1440 && fPanelHeight==3200 && px0==0 && py0==0 &&
       px1==1440 && py1==3200 && cx0==0 && cy0==0 && cx1==1440 && cy1==3200){
        bool cached=manet_cached34(job.frame27)!=0;
        uint64_t t34=mach_absolute_time();
        if(!cached){
            if(fBackBuffer && fBackBuffer!=fBase)job.mode34=1;
            if(!fBackBuffer && fFlipCount>1 && fPending==FLIP_NONE && !fPendingSurface &&
               fFront<fFlipCount && !fFrontSurface && fScanTarget==0){
                for(unsigned j=0;j<fFlipCount;j++)
                    if(j!=fFront && fBase==fFlipVirt[j] && fBase!=fFlipVirt[fFront])job.mode34=2;
            }
            if(!job.mode34 && !fBackBuffer && fRowBytes>=5760 && fRowBytes<=8192){
                /* Use the existing composition allocation and the normal
                 * copyBackBuffer / fComposing teardown after all layers. */
                if(!fComposeBuffer && !fComposeDescriptor){
                    IOBufferMemoryDescriptor *mem=IOBufferMemoryDescriptor::inTaskWithOptions(
                        kernel_task,kIODirectionInOut,(vm_size_t)fPanelHeight*fRowBytes,64);
                    if(mem && mem->getBytesNoCopy()){
                        fComposeDescriptor=mem;
                        fComposeBuffer=(uint8_t *)mem->getBytesNoCopy();
                        if(fRowBytes>5760)bzero(fComposeBuffer,(size_t)fPanelHeight*fRowBytes);
                    }else if(mem)mem->release();
                }
                if(fComposeBuffer && fComposeBuffer!=fBase){
                    fBackBuffer=fComposeBuffer;
                    fComposing=true;
                    job.mode34=3;
                }
            }
            if(job.mode34)job.target=0;
        }
        IOLog("manet-c30: plan=%u sid=%u group=%u mode=%u cached=%u workers=%u stride=%u setup_us=%llu\n",
            job.frame27,job.sid27,job.window32,job.mode34,(unsigned)cached,job.workers34,
            (unsigned)fRowBytes,(unsigned long long)micros(mach_absolute_time()-t34));
    }
    if(job.workers34==1){
        if(job.mode34)drawShare(&job,0,fBlendRow);
        else drawRows(&job,cy0,cy1,fBlendRow);""")
p.write_text(s)
