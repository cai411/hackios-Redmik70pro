"""Spread samples over the gesture run and attribute delayed callbacks."""
import difflib
from pathlib import Path

base = Path.home() / 'manet-build/var53c37t-clean'
prof = Path('hk/arch/arm64/kernel/prof.c')
patches = Path('hk/kernel/patches')
for p in (prof, patches/'series', patches/'0008-manet-submit.patch'):
    assert p.read_bytes() == (base/p).read_bytes(), p

def change(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)

# Compare relative offsets against the same linked image with llvm-nm.
calls = 'osfmk/kern/thread_call.c'
sched = 'osfmk/kern/sched_prim.c'
original = {p:(base/'xnu27-cc'/p).read_text() for p in (calls, sched)}
modified = {}
modified[calls] = original[calls] + """
int32_t manet_callback_delta(thread_t self);
int32_t
manet_callback_delta(thread_t self)
{
    if (!(thread_get_tag_internal(self) & THREAD_TAG_CALLOUT) ||
        !self->thc_state || !self->thc_state->thc_call || !self->thc_state->thc_func) {
        return 0;
    }
    return (int32_t)((uintptr_t)self->thc_state->thc_func - (uintptr_t)thread_call_thread);
}
"""
anchor = 'struct manet_wait_sample {'
s = change(original[sched], anchor, """extern int32_t manet_callback_delta(thread_t);
extern unsigned manet_phase37;
struct manet_call_record {
    uint64_t source, target, duration;
    int32_t delta;
    unsigned ready;
};
static struct manet_call_record manet_calls[1024];
static unsigned manet_call_count;

void manet_dump_calls(void);
void
manet_dump_calls(void)
{
    unsigned n = __atomic_load_n(&manet_call_count, __ATOMIC_RELAXED);
    for (unsigned i = 0; i < n && i < 1024; i++) {
        struct manet_call_record *r = &manet_calls[i];
        if (!__atomic_load_n(&r->ready, __ATOMIC_ACQUIRE)) continue;
        printf("manet-c30: callT i=%u from=%llu to=%llu delta=%d ticks=%llu\\n",
            i, r->source, r->target, r->delta, r->duration);
    }
}

""" + anchor)
anchor = 'slot_s->source = aticontext ? 0 : thread_tid(cthread);'
modified[sched] = change(s, anchor, anchor + """
                unsigned phase = __atomic_load_n(&manet_phase37, __ATOMIC_RELAXED);
                if (!aticontext && duration >= 48000 && phase >= 2 && phase <= 7) {
                    int32_t delta = manet_callback_delta(cthread);
                    if (delta) {
                        unsigned i = __atomic_fetch_add(&manet_call_count, 1, __ATOMIC_RELAXED);
                        if (i < 1024) {
                            struct manet_call_record *r = &manet_calls[i];
                            r->source = slot_s->source;
                            r->target = tid_s;
                            r->duration = duration;
                            r->delta = delta;
                            __atomic_store_n(&r->ready, 1, __ATOMIC_RELEASE);
                        }
                    }
                }""")
name = '0010-manet-call.patch'
with (patches/name).open('x') as f:
    for p in (calls, sched):
        f.writelines(difflib.unified_diff(original[p].splitlines(True), modified[p].splitlines(True),
                                         'a/'+p,'b/'+p))
with (patches/'series').open('a') as f:
    f.write(name+' '+calls+' '+sched+'\n')

s = change(prof.read_text(), 'unsigned i = __atomic_fetch_add(&manet_sample_count, 1, __ATOMIC_RELAXED);',
           """static unsigned ticket;
    unsigned ordinal = __atomic_fetch_add(&ticket, 1, __ATOMIC_RELAXED);
    // Keep one IRQ per group of 16 with a varying offset.
    unsigned pick = ((ordinal >> 4) * 2654435761u) >> 28;
    if ((ordinal & 15u) != pick) return;
    unsigned i = __atomic_fetch_add(&manet_sample_count, 1, __ATOMIC_RELAXED);""")
s = change(s, '    thread_terminate(current_thread());\n}', """    extern void manet_dump_calls(void);
    manet_dump_calls();
    thread_terminate(current_thread());
}""")
prof.write_text(s)
