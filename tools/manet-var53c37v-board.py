"""Apply only a validated, same-swap GPU patch to the private scaling snapshot."""
from pathlib import Path
import sys

p = Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes() == (Path.home()/'manet-build/var53c37u-clean'/p).read_bytes()
s = p.read_text()

def change(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old,new)

anchor = 'extern "C" void manet_submit_times(uint64_t *);'
change(anchor,anchor+"""
extern "C" unsigned manet_v_begin(unsigned,unsigned,const uint8_t *,unsigned);
extern "C" const uint32_t *manet_v_take(unsigned,unsigned,unsigned,const uint8_t *);""")
change('bool activeK,priorK,allowK;',"""bool activeK,priorK,allowK;
    unsigned requestV, appliedV, surfaceV;
    uint64_t takeV;""")
change('priorK=activeK;',"""requestV=appliedV=surfaceV=0;
    takeV=0;
    priorK=activeK;""")
change('SpanK *bounds,bool reuse)', 'SpanK *bounds,bool reuse,unsigned frame,unsigned sid,unsigned request,unsigned *applied)')
anchor = '    /* Resolve both vertical neighbours using the original 8-bit sampling. */'
change(anchor,"""    // The saved snapshot includes the dot. The ordinary dirty comparison
    // removes it on the first frame with no accepted result.
    const uint32_t *patch = manet_v_take(request,frame,sid,saved);
    if (patch) {
        bool current = true;
        for (unsigned y=880;y<912;y++)
            if (memcmp(saved+y*3312+286*4,src+(size_t)y*stride+286*4,1024)) current=false;
        if (current) {
            for (unsigned y=880;y<912;y++) {
                memcpy(saved+y*3312+286*4,patch+(y-880)*256,1024);
                bounds[y]={0,1440};
            }
            *applied=request;
        }
    }
""" + anchor)
anchor = 'pixelsK=snapshotK(fComposeBuffer,job.pixels,job.stride,spans,priorK && baseK==fBase && (job.frame27%120)!=0);'
change(anchor,"""requestV=manet_v_begin(job.frame27,job.sid27,job.pixels,job.stride);
        surfaceV=job.sid27;
        pixelsK=snapshotK(fComposeBuffer,job.pixels,job.stride,spans,priorK && baseK==fBase && (job.frame27%120)!=0,
                          job.frame27,job.sid27,requestV,&appliedV);
        if (requestV) takeV=mach_absolute_time();""")
anchor = '    if(fManetReadback){\n        static uint64_t prevK;'
change(anchor,r"""    if (requestV) {
        unsigned checked=0,mismatch=0;
        if (appliedV && activeK && fComposeBuffer && fBase && fRowBytes==5760) {
            // Sample inside the dot, reusing the exact panel coordinate mapping.
            unsigned center=(286+12+231*(appliedV-1)/39)*1440/828;
            __asm__ volatile("dsb sy" ::: "memory");
            for (unsigned y=1594;y<1606;y+=3) {
                unsigned at=(unsigned)sample_at(y,1792,3200);
                const uint32_t *top=(const uint32_t *)(fComposeBuffer+(at>>8)*3312);
                const volatile uint32_t *panel=(const volatile uint32_t *)(fBase+(size_t)y*fRowBytes);
                for (unsigned x=center-6;x<center+6;x+=3) {
                    unsigned u=fColumn[x], v=at&255;
                    uint32_t left=blend(top[u],top[u+828],v);
                    uint32_t right=blend(top[u+1],top[u+829],v);
                    mismatch+=panel[x]!=blend(left,right,fColumnWeight[x]);
                    checked++;
                }
            }
        }
        IOLog("manet-c30: showV n=%u f=%u sid=%u used=%u read=%u bad=%u take=%llu done=%llu\n",
            requestV,fSwapsShown,surfaceV,appliedV,checked,mismatch,
            (unsigned long long)micros(takeV),(unsigned long long)micros(drawn));
    }
""" + anchor)
p.write_text(s)

board = Path(sys.argv[1])
base = Path.home() / 'manet-build/var53c37u-clean'
worker = board/'manet-var53c20-worker.h'
assert worker.read_bytes() == (base/worker).read_bytes()
s = worker.read_text()
k = 'if(armed && visible>=armed && visible-armed>=12)break;'
assert s.count(k) == 1
worker.write_text(s.replace(k, """if(armed && visible>=armed && visible-armed>=12 &&
           __atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE))break;"""))
