"""Keep m's interaction policy for the six-CPU layout. Trace rightward release."""
import sys
from pathlib import Path
board = Path(sys.argv[1])
base = Path.home()/'manet-build/var53c37m-clean'
cpu = board/'cpufreq.c'
fb = board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
for p in (cpu,fb):
    assert p.read_bytes() == (base/p).read_bytes(), p

def once(s,a,b):
    assert s.count(a)==1, a
    return s.replace(a,b)

s=once(cpu.read_text(),'&& all==15 && big==12)', '&& ((all==15 && big==12) || (all==63 && big==60)))')
cpu.write_text(s)
s=fb.read_text()
k='IOMobileFramebufferUserClient::vsync(void)\n{'
s=once(s,k,k+"""
    uint64_t sentN=0, countN=0;
    IOReturn resultN=kIOReturnSuccess;""")
k='sendAsyncResult64WithOptions(ref, kIOReturnSuccess, args, 6, kIOUserNotifyOptionCanDrop);'
s=once(s,k,'resultN='+k+"""
        sentN=mach_absolute_time();
        countN=fVSyncCount;""")
k='if (send) {\n\t\tuint64_t late;'
s=once(s,k,k+r"""
        if (__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE)==7) {
            IOLog("manet-c30: sync37 n=%llu due=%llu sent=%llu rc=%u\n",
                (unsigned long long)countN,(unsigned long long)micros(now),
                (unsigned long long)micros(sentN),(unsigned)resultN);
        }""")
fb.write_text(s)
