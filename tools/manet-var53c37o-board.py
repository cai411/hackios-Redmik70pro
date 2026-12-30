"""Four drawers, temporary slow-core affinity after touch release."""
from pathlib import Path
import sys
board=Path(sys.argv[1])
base=Path.home()/'manet-build/var53c37n-clean'
inp=board/'input.c'
fb=board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
cpu=board.parent.parent/'arch/arm64/kernel/psci_smp.c'
for p in (inp,fb,cpu):
    assert p.read_bytes()==(base/p).read_bytes(),p

def once(s,k,v):
    assert s.count(k)==1,k
    return s.replace(k,v)

s=once(inp.read_text(),'uint64_t hakios_touch_last;', 'uint64_t hakios_touch_last, manet_release_o;')
k='touch_post(type, finger, x, y, true);'
inp.write_text(once(s,k,"""if (type==HAKIOS_TOUCH_DOWN || type==HAKIOS_TOUCH_MOVE || type==HAKIOS_TOUCH_UP)
        __atomic_store_n(&manet_release_o,type==HAKIOS_TOUCH_UP ? mach_absolute_time() : 0,__ATOMIC_RELEASE);
    """+k))
cpu.write_text(cpu.read_text()+"""
void manet_draw_unbind(void);
void manet_draw_unbind(void) { thread_bind(PROCESSOR_NULL); }
""")
k='static void\nbindDrawer'
s=once(fb.read_text(),k,r"""extern "C" uint64_t manet_release_o;
extern "C" void manet_draw_unbind(void);
static TUNABLE(uint32_t, gReleaseO, "fb_up_ms", 0);
static void updateDrawerO(unsigned index, bool &pinned)
{
    if (!gReleaseO || gSmallCores || index>1 || hakios_slow_cores()<2) return;
    uint64_t up=__atomic_load_n(&manet_release_o,__ATOMIC_ACQUIRE);
    uint64_t age=0;
    if (up) absolutetime_to_nanoseconds(mach_absolute_time()-up,&age);
    bool want=up && age < (uint64_t)gReleaseO*1000000;
    if (want==pinned) return;
    if (want) {
        if (hakios_bind_slow_core(index)<0) return;
    } else manet_draw_unbind();
    pinned=want;
    if (!index) IOLog("manet-c30: releaseO pin=%u age_us=%llu\n",(unsigned)want,(unsigned long long)(age/1000));
}

"""+k)
assert s.count('bool bound = false;')==2
s=s.replace('bool bound = false;', 'bool bound = false, pinnedO = false;')
for key,idx in [('bindDrawer(0, "the presenter");','0'),('bindDrawer(index + 1, "a helper");','index+1')]:
    k=key+'\n\t\t}'
    s=once(s,k,k+'\n        updateDrawerO('+idx+',pinnedO);')
fb.write_text(s)
