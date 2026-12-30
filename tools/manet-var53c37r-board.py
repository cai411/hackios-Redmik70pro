"""Trace the submitting thread and lend idle small cores during busy releases."""
from pathlib import Path
import sys

board = Path(sys.argv[1])
fb = board.parent / 'iokit/MiniIOMobileFramebuffer.cpp'
gov = board / 'cpufreq.c'
sched = Path('hk/arch/arm64/kernel/psci_smp.c')
base = Path.home() / 'manet-build/var53c37q-clean'
for path in (fb, gov, sched):
    assert path.read_bytes() == (base / path).read_bytes(), path


def change(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


# Current thread only. Do not instrument context switches or expose addresses.
sched.write_text(sched.read_text() + """
#include <kern/thread.h>
#include <kern/recount.h>
#include <machine/machine_routines.h>
void manet_submit_times(uint64_t *out);
void
manet_submit_times(uint64_t *out)
{
    boolean_t enabled = ml_set_interrupts_enabled(FALSE);
    thread_t self = current_thread();
    uint64_t now = mach_absolute_time();
    out[0] = now;
    out[1] = thread_tid(self);
    out[2] = timer_grab(&self->runnable_timer) + (now - self->runnable_timer.tstamp);
    out[3] = recount_current_thread_time_mach();
    out[4] = self->last_run_time;
    out[5] = self->last_made_runnable_time;
    out[6] = current_processor()->last_dispatch;
    out[7] = self->sched_pri;
    ml_set_interrupts_enabled(enabled);
}
""")

s = change(fb.read_text(), 'extern "C" uint64_t manet_release_o;', 'extern "C" void manet_submit_times(uint64_t *);\nextern "C" uint64_t manet_release_o;')
s = change(s, 'uint64_t beginSlotL[SWAP_QUEUE],beginL;',
           'uint64_t submitR[8];\n    uint64_t beginSlotL[SWAP_QUEUE],beginL;')
s = change(s, 'fOwner->fBeginL[sidL&31].at=mach_absolute_time();\n            IOLockUnlock(fOwner->fSwapLock);', r"""uint64_t nowR[8], prevR[8];
            manet_submit_times(nowR);
            fOwner->fBeginL[sidL&31].at=nowR[0];
            memcpy(prevR, fOwner->submitR, sizeof(prevR));
            memcpy(fOwner->submitR, nowR, sizeof(nowR));
            IOLockUnlock(fOwner->fSwapLock);
            unsigned phaseR = __atomic_load_n(&manet_phase37, __ATOMIC_ACQUIRE);
            if (phaseR >= 2 && phaseR <= 7 && prevR[0] && nowR[0] > prevR[0] &&
                micros(nowR[0]-prevR[0]) >= 24000) {
                bool same = nowR[1] == prevR[1] && nowR[2] >= prevR[2] && nowR[3] >= prevR[3];
                IOLog("manet-c30: submitR id=%u tid=%llu same=%u at=%llu gap=%llu runnable=%llu cpu=%llu off=%llu ready=%llu run=%llu pri=%llu\n",
                    sidL,(unsigned long long)nowR[1],(unsigned)same,(unsigned long long)micros(nowR[0]),
                    (unsigned long long)micros(nowR[0]-prevR[0]),
                    (unsigned long long)(same ? micros(nowR[2]-prevR[2]) : 0),
                    (unsigned long long)(same ? micros(nowR[3]-prevR[3]) : 0),
                    (unsigned long long)micros(nowR[4]),(unsigned long long)micros(nowR[5]),
                    (unsigned long long)micros(nowR[6]),(unsigned long long)nowR[7]);
            }""")
if sys.argv[2:] == ['--trace-only']:
    s = change(s, 'uint64_t submitR[8];', 'uint64_t submitR[8], endR[8];')
    anchor = 'fOwner->present(old);'
    s = change(s, anchor, """if (fOwner->fManetReadback) {
                uint64_t endNow[8], endPrev[8];
                IOLockLock(fOwner->fSwapLock);
                manet_submit_times(endNow);
                memcpy(endPrev, fOwner->endR, sizeof(endPrev));
                memcpy(fOwner->endR, endNow, sizeof(endNow));
                IOLockUnlock(fOwner->fSwapLock);
                unsigned phase = __atomic_load_n(&manet_phase37, __ATOMIC_ACQUIRE);
                if (phase >= 2 && phase <= 7 && endPrev[0] && endNow[0] > endPrev[0] &&
                    micros(endNow[0]-endPrev[0]) >= 24000) {
                    bool same = endNow[1] == endPrev[1] && endNow[2] >= endPrev[2] && endNow[3] >= endPrev[3];
                    IOLog("manet-c30: endR id=%u tid=%llu same=%u gap=%llu runnable=%llu cpu=%llu\\n",
                        (unsigned)swapWord(old,SWAP_ID),(unsigned long long)endNow[1],(unsigned)same,
                        (unsigned long long)micros(endNow[0]-endPrev[0]),
                        (unsigned long long)(same ? micros(endNow[2]-endPrev[2]) : 0),
                        (unsigned long long)(same ? micros(endNow[3]-endPrev[3]) : 0));
                }
            }
            """ + anchor)
    fb.write_text(s)
    sys.exit(0)
fb.write_text(s)

s = change(gov.read_text(), 'bool lastL=false;', """bool lastL=false;
    extern uint64_t manet_release_o;
    uint64_t releaseWindow = 0, expandedRelease = 0;
    nanoseconds_to_absolutetime(950 * NSEC_PER_MSEC, &releaseWindow);
    bool expanded = false;""")
s = change(s, 'if(uiL){\n            if(!parked){', r"""uint64_t up = __atomic_load_n(&manet_release_o, __ATOMIC_ACQUIRE);
        bool release = uiL && up && now >= up && now - up < releaseWindow;
        if (release && least >= PARK_BUSY) expandedRelease = up;
        bool expand = release && expandedRelease == up;
        if (expand != expanded) {
            expanded = expand;
            printf("manet-c30: expandR all=%u least=%llu at=%llu\n",
                (unsigned)expand, (unsigned long long)least, (unsigned long long)now);
        }
        if (expand) {
            if (parked) {
                sched_perfcontrol_update_recommended_cores(all);
                parked = false;
                park_stat.unparked++;
            }
            calm = 0;
        } else if(uiL){
            if(!parked){""")
gov.write_text(s)
