"""Trace delayed callbacks that actually wake a registered swap thread.

Run from the private z16d build tree immediately before kernel assembly.
All output is deferred until the end of the gesture sequence.
"""
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
import sys


def once(body, key, text):
    if body.count(key) != 1:
        raise ValueError(key)
    return body.replace(key, text)


def checked(path, digest):
    b = path.read_bytes()
    if sha256(b).hexdigest() != digest:
        raise ValueError(path)
    return b.decode()


def callback(body):
    # thc_call itself may already be freed at callback time. Snapshot the
    # flavor while the original code still has the call under its group lock.
    s = once(body, 'uint64_t thc_call_pending_timestamp;',
             'uint64_t thc_call_pending_timestamp;\n\tbool manet_absolute_delay;')
    key = 'thc_state.thc_call_pending_timestamp = call->tc_pending_timestamp;'
    s = once(s, key, key + '''
        thc_state.manet_absolute_delay = (call->tc_flags & THREAD_CALL_DELAYED) &&
            thread_call_get_flavor(call) == TCF_ABSOLUTE;''')
    return s + '''
bool manet_zd_deadline(thread_t, uint64_t *);
bool
manet_zd_deadline(thread_t self, uint64_t *out)
{
    if (!manet_callback_delta(self)) return false;
    const struct thread_call_thread_state *st = self->thc_state;
    if (!st->manet_absolute_delay) return false;
    out[0] = st->thc_call_soft_deadline;
    out[1] = st->thc_call_hard_deadline;
    out[2] = st->thc_call_pending_timestamp;
    out[3] = st->thc_call_start;
    return true;
}
'''


TRACER = r'''
extern bool manet_zd_deadline(thread_t, uint64_t *);
extern void loader_log_line(const char *);
enum { MANET_ZD_MAX = 192 };
static struct manet_zd_timer {
    uint64_t id, off, soft, hard, pending, start, wake;
    unsigned valid;
} manet_timers[3][MANET_ZD_MAX];
static unsigned manet_timer_n[3];

static void
manet_zd_record(thread_t self, uint64_t id, uint64_t off, unsigned p)
{
    if (p != 5 && p != 7 && p != 9) return;
    uint64_t d[4];
    if (!manet_zd_deadline(self, d)) return;
    uint64_t stamp = mach_absolute_time();
    /* Only an absolute timer with a deadline in this sleep can qualify.
     * Stale or untimed callbacks and previous sleeps are not attributed. */
    if (!off || d[0] < off || d[1] < d[0] || d[1] == UINT64_MAX ||
        d[2] < d[0] || d[3] < d[2] || stamp < d[3]) return;
    unsigned b = (p - 5) / 2;
    unsigned i = __atomic_fetch_add(&manet_timer_n[b], 1, __ATOMIC_RELAXED);
    if (i >= MANET_ZD_MAX) return;
    struct manet_zd_timer *t = &manet_timers[b][i];
    t->id = id; t->off = off; t->soft = d[0]; t->hard = d[1];
    t->pending = d[2]; t->start = d[3]; t->wake = stamp;
    __atomic_store_n(&t->valid, 1, __ATOMIC_RELEASE);
}

static uint64_t
manet_zd_us(uint64_t ticks)
{
    uint64_t ns = 0;
    absolutetime_to_nanoseconds(ticks, &ns);
    return ns / 1000;
}

/* Only the display.primary thread is exported. Never print from the
 * scheduler, never add these lines to the small kernel message buffer. */
void manet_zd_dump(uint64_t);
void
manet_zd_dump(uint64_t tid)
{
    char line[192];
    for (unsigned b = 0; b < 3; b++) {
        unsigned n = __atomic_load_n(&manet_timer_n[b], __ATOMIC_ACQUIRE);
        unsigned p = 5 + 2 * b, kept = 0, other = 0;
        for (unsigned i = 0; i < n && i < MANET_ZD_MAX; i++) {
            struct manet_zd_timer *t = &manet_timers[b][i];
            if (!__atomic_load_n(&t->valid, __ATOMIC_ACQUIRE)) continue;
            if (t->id != tid) { other++; continue; }
            snprintf(line, sizeof(line),
                "manet-z16d: T %u %u %llu %llu %llu %llu %llu %llu %llu\n",
                p, kept++, tid, manet_zd_us(t->off), manet_zd_us(t->soft),
                manet_zd_us(t->hard), manet_zd_us(t->pending),
                manet_zd_us(t->start), manet_zd_us(t->wake));
            loader_log_line(line);
        }
        snprintf(line, sizeof(line),
            "manet-z16d: timers p=%u tid=%llu kept=%u other=%u lost=%u\n",
            p, tid, kept, other, n - kept - other);
        loader_log_line(line);
    }
}
'''


def scheduler(body):
    key = 'struct manet_call_record {'
    s = once(body, key, TRACER + key)
    key = 'uint64_t duration = ctime - thread->last_run_time;'
    return once(s, key, key + '''
            /* Same two-millisecond threshold as callT, independent of the
             * longest wait slot, since multiple timers may fire per swap. */
            if (!aticontext && duration >= 48000)
                manet_zd_record(cthread, tid_s, thread->last_run_time,
                    __atomic_load_n(&manet_phase37, __ATOMIC_RELAXED));''')


def profile(body):
    key = 'static void\nmanet_profile_dump('
    s = once(body, key, '''extern void loader_log_line(const char *);
extern void manet_zd_dump(uint64_t);
extern int vsnprintf(char *, size_t, const char *, va_list);
static void __printflike(1, 2)
manet_zd_owner(const char *fmt, ...)
{
    char line[192];
    va_list args;
    va_start(args, fmt);
    vsnprintf(line, sizeof(line), fmt, args);
    va_end(args);
    loader_log_line(line);
    printf("%s", line);
}

''' + key)
    s = '#include <stdarg.h>\n' + s
    for prefix in ('ownerT tid=%llu end=', 'cacheT base='):
        k = 'printf("manet-c30: ' + prefix
        s = once(s, k, k.replace('printf', 'manet_zd_owner'))
    return once(s, '    manet_dump_calls();', '    manet_dump_calls();\n    manet_zd_dump(end);')


def main(check):
    base = Path.home() / 'manet-build/var53c37z16b-clean'
    here = Path.cwd().resolve()
    if here != (base if check else base.parent / 'var53c37z16d-clean'):
        raise ValueError(here)
    folder = here / 'hk/kernel/patches'
    series = folder / 'series'
    checked(series, '28276c21bb8e530d1341c704289aa41642cdd52874826f0c30d71f18adc8be00')
    patch = folder / '0011-manet-wake.patch'
    prof = here / 'hk/arch/arm64/kernel/prof.c'
    result = profile(checked(prof, '7360a0e5bc011176a5f48a29a2343db50bfa64976c55602f0c3583be9ca8dcc6'))
    chunks, names = [], []
    for name, edit, digest in (
            ('osfmk/kern/thread_call.c', callback, '6dda21170f62104fbbbadcf25ca68811ff12fb9bf5f8c6461da109b4617661e7'),
            ('osfmk/kern/sched_prim.c', scheduler, '8a7f39631c2577a0694a1497f0fcf98a9cb9a8def256dba0aed549350662f6a6')):
        old = checked(base / 'xnu27-cc' / name, digest)
        chunks.extend(unified_diff(old.splitlines(True), edit(old).splitlines(True), 'a/' + name, 'b/' + name))
        names.append(name)
    if not check:
        with patch.open('x') as f:
            f.writelines(chunks)
        with series.open('a') as f:
            f.write(' '.join([patch.name, *names]) + '\n')
        prof.write_text(result)
    print('z16d delayed wake trace', len(chunks), 'diff lines', 'check' if check else 'prepared')


if __name__ == '__main__':
    main(sys.argv[1:] == ['--check'])
