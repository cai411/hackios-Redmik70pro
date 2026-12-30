"""Trace longest off-CPU wait of registered swap threads in a bounded table."""
from pathlib import Path
import difflib
import sys

base = Path.home() / 'manet-build/var53c37r1-clean'
board = Path(sys.argv[1])
fb = board.parent / 'iokit/MiniIOMobileFramebuffer.cpp'
psci = Path('hk/arch/arm64/kernel/psci_smp.c')
patches = Path('hk/kernel/patches')
series = patches / 'series'
for p in (fb, psci, series):
    assert p.read_bytes() == (base / p).read_bytes(), p


def change(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)


# Always install through the kernel assembly series. No allocation, locks or
# printing in thread_unblock. Only the registered thread consumes its slot.
path = 'osfmk/kern/sched_prim.c'
original = (base / 'xnu27-cc' / path).read_text()
anchor = 'boolean_t\nthread_unblock('
s = change(original, anchor, """struct manet_wait_sample {
    uint64_t tid, duration, source, hint, irq, result;
};
static struct manet_wait_sample manet_waits[64];

void manet_collect_wait(uint64_t *out);
void
manet_collect_wait(uint64_t *out)
{
    uint64_t tid = thread_tid(current_thread());
    struct manet_wait_sample *slot = &manet_waits[tid % 64];
    uint64_t empty = 0;
    if (!__atomic_compare_exchange_n(&slot->tid, &empty, tid, false,
        __ATOMIC_RELAXED, __ATOMIC_RELAXED) && empty != tid) {
        return;
    }
    out[0] = __atomic_exchange_n(&slot->duration, 0, __ATOMIC_ACQUIRE);
    if (out[0]) {
        out[1] = slot->source;
        out[2] = slot->hint;
        out[3] = slot->irq;
        out[4] = slot->result;
    }
}

""" + anchor)
anchor = 'timer_start(&thread->runnable_timer, ctime);'
s = change(s, anchor, anchor + """
        uint64_t tid_s = thread_tid(thread);
        struct manet_wait_sample *slot_s = &manet_waits[tid_s % 64];
        if (tid_s && __atomic_load_n(&slot_s->tid, __ATOMIC_RELAXED) == tid_s &&
            ctime > thread->last_run_time) {
            uint64_t duration = ctime - thread->last_run_time;
            if (duration > __atomic_load_n(&slot_s->duration, __ATOMIC_RELAXED)) {
                slot_s->source = aticontext ? 0 : thread_tid(cthread);
                slot_s->hint = thread->block_hint;
                slot_s->irq = aticontext;
                slot_s->result = (unsigned)wresult;
                __atomic_store_n(&slot_s->duration, duration, __ATOMIC_RELEASE);
            }
        }""")
name = '0008-manet-submit.patch'
with (patches / name).open('x') as f:
    f.writelines(difflib.unified_diff(original.splitlines(True), s.splitlines(True),
                                     'a/' + path, 'b/' + path))
with series.open('a') as f:
    f.write('\n' + name + ' ' + path + '\n')

s = change(psci.read_text(), 'void manet_submit_times(uint64_t *out);',
           'extern void manet_collect_wait(uint64_t *);\nvoid manet_submit_times(uint64_t *out);')
s = change(s, 'out[7] = self->sched_pri;', """out[7] = self->sched_pri;
    out[8] = recount_current_thread_times().rtm_user;
    out[9] = cpu_number();
    for (unsigned i = 10; i < 15; i++) out[i] = 0;
    manet_collect_wait(out + 10);
    out[15] = PRECISE_USER_KERNEL_TIME;""")
psci.write_text(s)

s = fb.read_text()
for arr in ('submitR', 'endR', 'nowR', 'prevR', 'endNow', 'endPrev'):
    s = change(s, arr+'[8]', arr+'[16]')
for cur, prev, last, arg in (
    ('nowR','prevR','pri=%llu','(unsigned long long)nowR[7]'),
    ('endNow','endPrev','runnable=%llu cpu=%llu',
     '(unsigned long long)(same ? micros(endNow[3]-endPrev[3]) : 0)')):
    s = change(s, last+r'\n",', last+r' usr=%llu core=%u wait=%llu from=%llu hint=%u irq=%u result=%u precise=%u\n",')
    s = change(s, arg+');',arg+f""",
                    (unsigned long long)(same && {cur}[8]>={prev}[8] ? micros({cur}[8]-{prev}[8]) : 0),
                    (unsigned){cur}[9],(unsigned long long)micros({cur}[10]),
                    (unsigned long long){cur}[11],(unsigned){cur}[12],(unsigned){cur}[13],
                    (unsigned){cur}[14],(unsigned){cur}[15]);""")
fb.write_text(s)
