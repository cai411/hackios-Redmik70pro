"""Sample the real SwapEnd thread on existing IRQs. Resolve names after gestures."""
import difflib
from pathlib import Path
import sys

base = Path.home() / 'manet-build/var53c37s-clean'
board = Path(sys.argv[1])
fb = board.parent / 'iokit/MiniIOMobileFramebuffer.cpp'
goodix = board / 'goodix.c'
prof = Path('hk/arch/arm64/kernel/prof.c')
patches = Path('hk/kernel/patches')
for path in (fb, goodix, prof, patches/'series'):
    assert path.read_bytes() == (base/path).read_bytes(), path


def change(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


path = 'osfmk/arm64/sleh.c'
original = (base / 'xnu27-cc' / path).read_text()
s = change(original, 'void sleh_irq(arm_saved_state_t *);',
           'extern void manet_irq_sample(arm_saved_state_t *);\nvoid sleh_irq(arm_saved_state_t *);')
for kind in ('DBG_INTR_TYPE_OTHER', 'type'):
    anchor = f'sleh_interrupt_handler_prologue(state, {kind});'
    s = change(s, anchor, anchor + '\n\tmanet_irq_sample(state);')
name = '0009-manet-irq.patch'
with (patches/name).open('x') as f:
    f.writelines(difflib.unified_diff(original.splitlines(True), s.splitlines(True),
                                     'a/'+path, 'b/'+path))
with (patches/'series').open('a') as f:
    f.write('\n'+name+' '+path+'\n')

s = change(fb.read_text(), 'extern "C" void manet_submit_times(uint64_t *);',
           'extern "C" void manet_track_end(uint64_t, uint64_t);\nextern "C" void manet_submit_times(uint64_t *);')
anchor = 'manet_submit_times(endNow);'
fb.write_text(change(s, anchor, anchor + '\n                manet_track_end(endNow[1], endNow[11]);'))
anchor = 'else if(seq37==3 && ms>=due37)__atomic_store_n(&manet_phase37,0,__ATOMIC_RELEASE);'
goodix.write_text(change(goodix.read_text(), anchor, """else if(seq37==3 && ms>=due37) {
            extern void manet_profile_finish(void);
            if (__atomic_exchange_n(&manet_phase37,0,__ATOMIC_ACQ_REL))
                manet_profile_finish();
        }"""))

with prof.open('a') as f:
    f.write(r"""
extern unsigned manet_phase37;
void manet_irq_sample(arm_saved_state_t *);
void manet_track_end(uint64_t, uint64_t);
void manet_profile_finish(void);

#define MANET_T_MAX 2048
static struct {
    uint64_t at, pc, lr, tid;
    unsigned phase;
} manet_samples[MANET_T_MAX];
static uint64_t manet_end_tid;
static unsigned manet_sample_count;
static uint64_t manet_sources[16];

void
manet_track_end(uint64_t tid, uint64_t source)
{
    unsigned phase = __atomic_load_n(&manet_phase37, __ATOMIC_ACQUIRE);
    if (!phase || phase > 7) return;
    __atomic_store_n(&manet_end_tid, tid, __ATOMIC_RELAXED);
    if (!source) return;
    for (unsigned i = 0; i < 16; i++) {
        uint64_t empty = 0;
        if (__atomic_compare_exchange_n(&manet_sources[i], &empty, source, false,
            __ATOMIC_RELAXED, __ATOMIC_RELAXED) || empty == source) break;
    }
}

void
manet_irq_sample(arm_saved_state_t *state)
{
    unsigned phase = __atomic_load_n(&manet_phase37, __ATOMIC_RELAXED);
    if (phase < 2 || phase > 7 || !PSR64_IS_USER(get_saved_state_cpsr(state))) return;
    uint64_t tid = thread_tid(current_thread());
    if (tid != __atomic_load_n(&manet_end_tid, __ATOMIC_RELAXED)) return;
    unsigned i = __atomic_fetch_add(&manet_sample_count, 1, __ATOMIC_RELAXED);
    if (i >= MANET_T_MAX) return;
    manet_samples[i].at = mach_absolute_time();
    manet_samples[i].tid = tid;
    manet_samples[i].pc = get_saved_state_pc(state) & 0x0000ffffffffffffull;
    manet_samples[i].lr = get_saved_state_lr(state) & 0x0000fffffffffffcull;
    __atomic_store_n(&manet_samples[i].phase, phase, __ATOMIC_RELEASE);
}

static thread_t
manet_lookup_tid(uint64_t tid)
{
    task_t task;
    thread_t th, found = THREAD_NULL;
    lck_mtx_lock(&tasks_threads_lock);
    queue_iterate(&tasks, task, task_t, tasks) {
        task_lock(task);
        queue_iterate(&task->threads, th, thread_t, task_threads) {
            if (thread_tid(th) == tid) {
                thread_reference(th);
                found = th;
                break;
            }
        }
        task_unlock(task);
        if (found) break;
    }
    lck_mtx_unlock(&tasks_threads_lock);
    return found;
}

static void
manet_profile_dump(__unused void *arg, __unused wait_result_t wr)
{
    uint64_t end = __atomic_load_n(&manet_end_tid, __ATOMIC_RELAXED);
    for (unsigned i = 0; i <= 16; i++) {
        uint64_t tid = i ? __atomic_load_n(&manet_sources[i-1], __ATOMIC_RELAXED) : end;
        if (!tid) continue;
        thread_t th = manet_lookup_tid(tid);
        if (!th) {
            printf("manet-c30: ownerT tid=%llu missing=1\n", tid);
            continue;
        }
        task_t task = get_threadtask(th);
        char name[128] = "";
        thread_get_thread_name(th, name);
        void *p = get_bsdtask_info(task);
        printf("manet-c30: ownerT tid=%llu end=%u kernel=%u proc=%.16s name=%.63s\n",
            tid, (unsigned)(tid == end), (unsigned)(task == kernel_task),
            p ? proc_name_address(p) : "none", name);
        if (tid == end && task != kernel_task) {
            struct user64_dyld_all_image_infos infos;
            vm_map_t map = get_task_map_reference(task);
            if (map != VM_MAP_NULL) {
                if (task->all_image_info_addr && vm_map_read_user(map, task->all_image_info_addr,
                    &infos, sizeof(infos)) == KERN_SUCCESS)
                    printf("manet-c30: cacheT base=%llx slide=%llx\n", infos.sharedCacheBaseAddress,
                        infos.sharedCacheSlide);
                vm_map_deallocate(map);
            }
        }
        thread_deallocate(th);
    }
    unsigned n = __atomic_load_n(&manet_sample_count, __ATOMIC_RELAXED);
    unsigned step = (n < MANET_T_MAX ? n : MANET_T_MAX) / 450 + 1;
    printf("manet-c30: countT n=%u step=%u\n", n, step);
    for (unsigned i = 0; i < n && i < MANET_T_MAX; i += step) {
        unsigned phase = __atomic_load_n(&manet_samples[i].phase, __ATOMIC_ACQUIRE);
        if (!phase) continue;
        uint64_t ns = 0;
        absolutetime_to_nanoseconds(manet_samples[i].at, &ns);
        printf("manet-c30: pcT %u %llu %llu %llx %llx\n", phase, manet_samples[i].tid,
            ns/1000, manet_samples[i].pc, manet_samples[i].lr);
        if ((i/step)%24 == 23) delay(2000);
    }
    thread_terminate(current_thread());
}

void
manet_profile_finish(void)
{
    thread_t worker;
    if (kernel_thread_start(manet_profile_dump, NULL, &worker) == KERN_SUCCESS)
        thread_deallocate(worker);
}
""")
