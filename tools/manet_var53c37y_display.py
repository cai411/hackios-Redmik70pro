"""var53c37y (y1): read-only observation of native CoreAnimation SW A8 sampling.

Injected into backboardd only. Arms on the first touch DOWN read from
/dev/hakios-touch, records a sparse window of CA::OGL::SW::image_sampler<Format::A8>
entries, and dumps on the 4th UP (or a fallback timer). It never changes the
sampled pixels or the software renderer's control flow: the hook records
arguments, walks the saved frame pointers and then tail-calls a trampoline that
replays the original prologue and jumps to target+16.
"""
C = r"""
/* ---- var53c37y y1: native CA software A8 sampler observation ------------------ */
#include <sys/mman.h>
#include <mach/mach.h>
#include <libkern/OSCacheControl.h>
extern kern_return_t vm_protect(vm_map_t, vm_address_t, vm_size_t, boolean_t, vm_prot_t);

enum { Y1_N = 192, Y1_EVERY = 8, Y1_FRAMES = 5 };
struct y1_rec {
    uint64_t at, seen, lr;
    uint64_t sd, info, src, stride, dst;
    uint64_t frames[Y1_FRAMES];
    uint32_t count, a, b, w, h;
    uint32_t pre[4];
    uint32_t srcbits;
    unsigned ready;
};
static struct y1_rec y1_recs[Y1_N];
static unsigned y1_n, y1_seen, y1_armed, y1_ups, y1_stop, y1_dumped;
/* referenced by the static trampoline below */
void *manet_y1_sampler_orig;

__asm__(
".text\n"
".p2align 2\n"
".globl _manet_y1_tramp\n"
"_manet_y1_tramp:\n"
".long 0xd503237f\n"      /* pacibsp (original prologue word 0) */
".long 0xd10303ff\n"      /* sub sp, sp, #0xc0 */
".long 0x6d023bef\n"      /* stp d15, d14, [sp, #0x20] */
".long 0x6d0333ed\n"      /* stp d13, d12, [sp, #0x30] */
"adrp x16, _manet_y1_sampler_orig@PAGE\n"
"ldr x16, [x16, _manet_y1_sampler_orig@PAGEOFF]\n"
"br x16\n"
);
extern void manet_y1_tramp(void);

__attribute__((noinline, used))
static void
manet_y1_sampler(const void *sd, unsigned count, uint32_t *dst, unsigned a, unsigned b)
{
    if (__atomic_load_n(&y1_armed, __ATOMIC_ACQUIRE) &&
        !__atomic_load_n(&y1_stop, __ATOMIC_ACQUIRE)) {
        unsigned seen = __atomic_fetch_add(&y1_seen, 1u, __ATOMIC_RELAXED) + 1u;
        if ((seen % Y1_EVERY) == 1u) {
            unsigned slot = __atomic_fetch_add(&y1_n, 1u, __ATOMIC_RELAXED);
            if (slot < Y1_N) {
                struct y1_rec r;
                memset(&r, 0, sizeof(r));
                r.at = mach_absolute_time();
                r.seen = seen;
                r.count = count;
                r.a = a;
                r.b = b;
                r.sd = (uint64_t)(uintptr_t)sd;
                r.dst = (uint64_t)(uintptr_t)dst;
                r.lr = (uint64_t)(uintptr_t)__builtin_return_address(0);
                uint64_t *fp = (uint64_t *)__builtin_frame_address(0);
                if (fp && ((uintptr_t)fp & 7u) == 0) {
                    uint64_t caller = fp[0];
                    for (int i = 1; i < Y1_FRAMES; i++) {
                        if (((uintptr_t)caller & 7u) || (uintptr_t)caller < 0x100000000ULL)
                            break;
                        uint64_t *cf = (uint64_t *)(uintptr_t)caller;
                        r.frames[i] = cf[1] & 0x0000ffffffffffffULL;
                        caller = cf[0];
                    }
                }
                if (sd) {
                    uint64_t info = *(const uint64_t *)(uintptr_t)sd;
                    if (info) {
                        r.info = info;
                        const uint8_t *ip = (const uint8_t *)(uintptr_t)info;
                        r.src = *(const uint64_t *)ip;
                        r.stride = *(const uint64_t *)(ip + 0x10);
                        r.w = *(const uint32_t *)(ip + 0x20);
                        r.h = *(const uint32_t *)(ip + 0x24);
                        if (r.src)
                            r.srcbits = *(const uint8_t *)(uintptr_t)r.src;
                    }
                }
                if (dst && count) {
                    unsigned npre = count < 4 ? count : 4;
                    memcpy(r.pre, dst, npre * sizeof(uint32_t));
                }
                y1_recs[slot] = r;
                __atomic_store_n(&y1_recs[slot].ready, 1u, __ATOMIC_RELEASE);
            }
            if (slot + 1u >= Y1_N)
                __atomic_store_n(&y1_stop, 1u, __ATOMIC_RELEASE);
        }
    }
    ((void (*)(const void *, unsigned, uint32_t *, unsigned, unsigned))(uintptr_t)manet_y1_tramp)
        (sd, count, dst, a, b);
}

static void
manet_y1_dump(void *unused)
{
    (void)unused;
    if (__atomic_exchange_n(&y1_dumped, 1u, __ATOMIC_ACQ_REL))
        return;
    __atomic_store_n(&y1_stop, 1u, __ATOMIC_RELEASE);
    unsigned total = __atomic_load_n(&y1_n, __ATOMIC_ACQUIRE);
    unsigned n = total < Y1_N ? total : Y1_N;
    unsigned seen = __atomic_load_n(&y1_seen, __ATOMIC_ACQUIRE);
    unsigned ups = __atomic_load_n(&y1_ups, __ATOMIC_ACQUIRE);
    say("manet-y1: summary seen=%u stored=%u alloc=%u full=%u ups=%u at=%llu\n",
        seen, n, total, total >= Y1_N, ups, (unsigned long long)micros(mach_absolute_time()));
    for (unsigned i = 0; i < n; i++) {
        struct y1_rec *r = &y1_recs[i];
        if (!__atomic_load_n(&r->ready, __ATOMIC_ACQUIRE))
            continue;
        say("manet-y1: a8 i=%u seen=%llu at=%llu count=%u w=%u h=%u stride=%llu src=%llx dst=%llx pre=%08x,%08x srcbits=%08x lr=%llx f1=%llx f2=%llx f3=%llx f4=%llx\n",
            i, (unsigned long long)r->seen, (unsigned long long)micros(r->at),
            r->count, r->w, r->h, (unsigned long long)r->stride,
            (unsigned long long)r->src, (unsigned long long)r->dst,
            r->pre[0], r->pre[1], r->srcbits,
            (unsigned long long)r->lr, (unsigned long long)r->frames[1],
            (unsigned long long)r->frames[2], (unsigned long long)r->frames[3],
            (unsigned long long)r->frames[4]);
    }
}

static void
manet_y1_touch(unsigned type, unsigned finger)
{
    (void)finger;
    if (type == HAKIOS_TOUCH_DOWN) {
        if (__atomic_exchange_n(&y1_armed, 1u, __ATOMIC_ACQ_REL) == 0) {
            say("manet-y1: armed at=%llu\n", (unsigned long long)micros(mach_absolute_time()));
            dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW, 18000000000ULL),
                dispatch_get_global_queue(0, 0), NULL, manet_y1_dump);
        }
    } else if (type == HAKIOS_TOUCH_UP) {
        if (__atomic_load_n(&y1_armed, __ATOMIC_ACQUIRE)) {
            unsigned ups = __atomic_add_fetch(&y1_ups, 1u, __ATOMIC_ACQ_REL);
            if (ups >= 4)
                manet_y1_dump(NULL);
        }
    }
}

static void
manet_y1_install(void)
{
    size_t len = 0;
    const void *base = _dyld_get_shared_cache_range(&len);
    uintptr_t slide = (uintptr_t)base - 0x180000000ULL;
    /* image_sampler<Format::A8,unsigned,true,true,true,true>; +4 skips cbz w1. */
    uintptr_t target = 0x1845a0a48ULL + slide;
    uint32_t *w = (uint32_t *)target;
    say("manet-y1: install base=%p len=%llu slide=%llx target=%p w0=%08x w1=%08x\n",
        base, (unsigned long long)len, (unsigned long long)slide, (void *)target, w[0], w[1]);
    if (!base || len < 0x10000000ULL || w[0] != 0x34001a21U || w[1] != 0xd503237fU) {
        say("manet-y1: unexpected cache words, not patched\n");
        return;
    }
    /* The 16-byte patch covers w[1]..w[4] (4 original instructions); the trampoline
       replays all four, so execution resumes at w[5] = target + 20. */
    manet_y1_sampler_orig = (void *)(target + 20);
    uintptr_t page = (uintptr_t)&w[1] & ~0x3fffULL;
    kern_return_t kr = vm_protect(mach_task_self(), (vm_address_t)page, 0x4000, FALSE,
        VM_PROT_READ | VM_PROT_WRITE | VM_PROT_COPY);
    say("manet-y1: protect rc=%d page=%p\n", (int)kr, (void *)page);
    if (kr != KERN_SUCCESS)
        return;
    uint64_t hook = (uint64_t)(uintptr_t)&manet_y1_sampler;
    w[1] = 0x58000050U;      /* ldr x16, #8 */
    w[2] = 0xd61f0200U;      /* br x16 */
    memcpy(&w[3], &hook, sizeof(hook));
    sys_icache_invalidate((void *)&w[1], 16);
    kern_return_t kp = vm_protect(mach_task_self(), (vm_address_t)page, 0x4000, FALSE,
        VM_PROT_READ | VM_PROT_EXECUTE);
    say("manet-y1: installed hook=%llx restore=%d\n", (unsigned long long)hook, (int)kp);
}
"""


def observe(s):
    proto = "static dispatch_semaphore_t input_services_made;"
    ctor = "__attribute__((constructor))\nstatic void\nhakios26_init(void)"
    branch = 'if (name != NULL && strcmp(name, "backboardd") == 0) {\n\t\tinput_start();'
    loop = ("\t\t} else {\n\t\t\tpthread_mutex_lock(&touch_lock);\n"
            "\t\t\tsend_touch_locked(screen, &t, read_at);")
    for k in (proto, ctor, branch, loop):
        if s.count(k) != 1:
            raise ValueError("var53c37y marker count %d: %r" % (s.count(k), k))
    s = s.replace(proto, "static void manet_y1_touch(unsigned, unsigned);\n"
                         "static void manet_y1_install(void);\n" + proto)
    s = s.replace(ctor, C + "\n" + ctor)
    s = s.replace(branch, 'if (name != NULL && strcmp(name, "backboardd") == 0) {\n'
                          '\t\tmanet_y1_install();\n\t\tinput_start();')
    s = s.replace(loop, "\t\t} else {\n\t\t\tmanet_y1_touch(t.type, t.finger);\n"
                        "\t\t\tpthread_mutex_lock(&touch_lock);\n"
                        "\t\t\tsend_touch_locked(screen, &t, read_at);")
    return s
