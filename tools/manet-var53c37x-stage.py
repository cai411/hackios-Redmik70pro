"""Keep every output check. Overlap the nontransparent reference with A2D."""
from pathlib import Path
import sys

p = Path(sys.argv[1])/'manet-var53c23-batches.h'
base = Path.home()/'manet-build/var53c37w1-clean/hk/drivers/board'
assert p.read_bytes() == (base/p.name).read_bytes()
s = p.read_text()


def change(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)


# The GPU worker is the only owner of these arrays, and the previous
# submission is retired before either array can be reused.
change('static bool v_job(', """enum { X_SIDE=48 };
static uint32_t x_dot[X_SIDE][X_SIDE], x_over[X_SIDE][X_SIDE];
static unsigned x_jobs, x_waits;
static uint64_t x_wait_ns, x_verify_ns;

static bool v_job(""")
change('    uint32_t hash=2166136261u;\n    for (unsigned i=0;i<V_WORDS;i++) {',
       """    unsigned step=(seq-1)%134;
    unsigned left=5*(step<=67 ? step : 134-step);
    uint32_t hash=2166136261u;
    for (unsigned i=0;i<V_WORDS;i++) {""")
change('        fg[i]=v_dot(seq,i%V_W,i/V_W);',"""        unsigned x=i%V_W-left, y=i/V_W-4;
        fg[i]=(x<X_SIDE && y<X_SIDE) ? x_dot[y][x] : 0;""")
change('    if (!c33_kick(a,ring,from,from+72,0x3800+seq) || !c33_wait(a,from+77,0x3800+seq)) return false;',
       """    if (!c33_kick(a,ring,from,from+72,0x3800+seq)) return false;
    for (unsigned y=0;y<X_SIDE;y++) {
        const uint32_t *bg=slot->bg+(y+4)*V_W+left;
        for (unsigned x=0;x<X_SIDE;x++)
            x_over[y][x]=u_over(x_dot[y][x],bg[x]);
    }
    if (!c33_wait(a,from+77,0x3800+seq)) return false;""")
change('        uint32_t pixel=out[i], dot=v_dot(seq,i%V_W,i/V_W);',
       """        unsigned x=i%V_W-left, y=i/V_W-4;
        bool inside=x<X_SIDE && y<X_SIDE;
        uint32_t pixel=out[i], dot=inside ? x_dot[y][x] : 0;""")
change('        bad+=pixel!=u_over(dot,slot->bg[i]);',
       '        bad+=pixel!=(inside ? x_over[y][x] : slot->bg[i]);')
change('    uint64_t ready=c22_now();\n    __atomic_store_n(&slot->done',
       """    uint64_t ready=c22_now();
    x_verify_ns+=ready-retired;
    x_jobs++;
    __atomic_store_n(&slot->done""")
change('    /* Each service starts a new fence sequence after its predecessor retired. */',
       """    for (unsigned y=0;y<X_SIDE;y++)
        for (unsigned x=0;x<X_SIDE;x++)
            x_dot[y][x]=v_dot(1,x,y+4);
    x_jobs=0;
    x_verify_ns=0;
#ifndef B53_HOST
    extern int hakios_bind_slow_core(unsigned);
    extern void manet_draw_unbind(void);
    int x_cpu=hakios_bind_slow_core(1);
#else
    int x_cpu=-1;
    for (unsigned f=1; f<=134; f++) {
        unsigned left=5*((f-1)<=67 ? (f-1) : 135-f);
        for (unsigned y=0;y<V_H;y++) for (unsigned x=0;x<V_W;x++) {
            uint32_t dot=(x-left<X_SIDE && y-4<X_SIDE) ? x_dot[y-4][x-left] : 0;
            assert(dot==v_dot(f,x,y));
        }
    }
#endif
    /* Each service starts a new fence sequence after its predecessor retired. */""")
change('    __atomic_store_n(&v_enabled,0,__ATOMIC_RELEASE);',r"""    __atomic_store_n(&v_enabled,0,__ATOMIC_RELEASE);
#ifndef B53_HOST
    if (x_cpu>=0) manet_draw_unbind();
#endif
    hakios_say("manet-c30: loadX cpu=%d jobs=%u verify_ns=%llu\n",
        x_cpu,x_jobs,(unsigned long long)x_verify_ns);""")
# Sleep until a real request, or recheck the bounded acquisition and state.
change('assert_wait_timeout((event_t)&v_request,THREAD_UNINT,10,NSEC_PER_MSEC);',
       'assert_wait_timeout((event_t)&v_request,THREAD_UNINT,45,NSEC_PER_MSEC);')
change('static unsigned x_jobs, x_waits;', 'static unsigned x_jobs;')
change('static uint64_t x_wait_ns, x_verify_ns;', 'static uint64_t x_verify_ns;')
p.write_text(s)
