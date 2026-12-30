"""Exercise the actual worker binding and c100_span with concurrent host threads."""
from pathlib import Path
import os
import re
import runpy
import subprocess
import tempfile


def source():
    tools = Path(__file__).resolve().parent
    parts = runpy.run_path(str(tools/'manet-z105-user.py'))['inputs']()
    parts = runpy.run_path(str(tools/'manet-z106-batch.py'))['attach'](parts)
    if (tools/'manet-z106-routing.py').exists():
        current = runpy.run_path(str(tools/'manet-z106-user.py'))['inputs']()
        parts = current

    def expand(name):
        body = parts[name].decode()
        return re.sub(r'^#(?:include|import) "([^"]+)"',lambda m:
                      expand(m[1]) if m[1] in parts and m[1].endswith('.inc') else m[0],
                      body,flags=re.MULTILINE)
    flat = expand('display.c')
    required = ['#define ZB_GET(', 'struct c50_tag {', 'struct c75_run {',
                '#define C76_ADD(', 'struct c101_trace {', 'struct c106_counts {',
                'static int c100_span(', 'struct c106_counts batch106={0};',
                'c106_leave(&batch106,outer106);', 'whole?c100_finish(slot->tag)']
    positions = [flat.index(k) for k in required]
    assert positions == sorted(positions)

    def section(name, start, end):
        body = parts['manet-z'+name+'.inc'].decode()
        i = body.index(start)
        return body[i:body.index(end,i+len(start))]
    return ''.join([
        PRELUDE,
        section('16f1-client','#define ZB_GET(', 'static unsigned zb_active'),
        section('16f1-client','static bool zb_lock(', 'static bool zb_partial('),
        section('50-scope','struct c50_tag {','struct c50_slot {'),
        section('75-actual','struct c75_run {','static struct c75_row c75_rows'),
        section('76-live','typedef unsigned c77_v','#include "manet-z87-panel.inc"'),
        section('88-spans','enum {C88_COPY=', 'struct c88_stat {'),
        section('88-spans','static const uint32_t *c88_saved(', 'static int c88_same('),
        section('100-layer','struct c100_stats {', 'static int c100_open('),
        section('100-layer','static void c100_replay(', '/* Resolved spans'),
        'static void zc_ref15(const uint8_t *block,unsigned long index);\n',
        'static void worker_call(struct c50_tag t,const uint8_t *block,unsigned long index){\n',
        section('50-dispatch','    struct c106_counts batch106={0};','    c103_local=outer_copy;'),
        '}\n',TEST])


PRELUDE = r'''
#include <assert.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define say printf
enum { CA23_HEIGHT=1792, CA23_PITCH=832, STRIDE=828, N=8 };
static uint32_t target[STRIDE*CA23_HEIGHT],source[STRIDE],bg[STRIDE];
static uint32_t c23_src[CA23_PITCH*CA23_HEIGHT],c23_base[CA23_PITCH*CA23_HEIGHT],*c88_old;
static unsigned c23_overlap(const uint32_t *f,const uint32_t *b,unsigned n){
    assert(f && b);return n;
}
static void zf_over(const void *a,const void *b,void *out,unsigned n){
    (void)a;(void)b;(void)out;(void)n;assert(0);
}
'''

TEST = r'''
static struct c50_tag tag;
static unsigned arrived;
static void zc_ref15(const uint8_t *block,unsigned long index){
    (void)block;
    assert(c106_local && c106_local->trace==c101_now);
    ZB_ADD(arrived);
    while(ZB_GET(arrived)<N){}
    for(unsigned y=index;y<CA23_HEIGHT;y+=N){
        uint32_t *d=target+y*STRIDE;
        assert(c100_span(tag,d,bg,source,256));
        assert(c100_span(tag,d+256,bg+256,source+256,STRIDE-256));
        assert(!memcmp(d,bg,STRIDE*4));
    }
    assert(c106_local->spans==2*CA23_HEIGHT/N);
    assert(c106_local->blank==STRIDE*CA23_HEIGHT/N);
}
static void *worker(void *arg){
    assert(!c106_local);
    worker_call(tag,NULL,(unsigned)(uintptr_t)arg);
    assert(!c106_local);
    return NULL;
}
int main(void){
    tag=(struct c50_tag){.image=(uintptr_t)target,.task=3,.polygon=17,.phase76=4};
    c101_now=c101_trace;c101_now->poly=17;c101_now->task=3;
    ZB_SET(c100_owner,17);
    for(unsigned i=0;i<STRIDE;i++)bg[i]=0xff000000u+i;
    pthread_t ts[N];
    for(unsigned i=0;i<N;i++)assert(!pthread_create(&ts[i],NULL,worker,(void *)(uintptr_t)i));
    for(unsigned i=0;i<N;i++)assert(!pthread_join(ts[i],NULL));
    assert(c101_now->blank==1483776 && c101_now->covered==1483776 && !c100_abort);
    assert(c106_groups==N && c106_spans==3584 && c106_blank==1483776 && c106_covered==1483776);
    c101_dump();

    memset(c100_rows,0,sizeof(c100_rows));
    struct c101_trace *next=c101_trace+1;
    c101_now=next;next->poly=17;next->task=3;
    assert(c100_span(tag,target,target,source,16));
    assert(next->covered==16 && next->blank==16);
    struct c106_counts a={0},b={0};
    assert(!c106_enter(tag,&a) && c106_local==&a);
    assert(c100_span(tag,target+16,target+16,source,16));
    struct c50_tag other=tag;other.task++;
    assert(c106_enter(other,&b)==&a && !c106_local);
    assert(c100_span(other,target+32,target+32,source,16));
    c106_leave(&b,&a);
    assert(c106_local==&a && next->covered==32 && !b.spans);
    assert(c100_span(other,target+48,target+48,source,16) && next->covered==48);
    assert(c106_enter(tag,&b)==&a && c106_local==&b);
    source[15]=0x80112233;
    assert(c100_span(tag,target+64,target+64,source,16));
    assert(!b.blank && b.covered==16 && next->overlap==16);
    c106_leave(&b,&a);
    assert(c106_local==&a && next->covered==64 && next->blank==48);
    source[15]=0;
    assert(c100_span(tag,target+80,target+80,source,16));
    assert(!c100_span(tag,target+STRIDE,target+STRIDE,target+STRIDE,16));
    assert(c100_abort==R101_ALIAS && a.spans==2 && a.covered==32);
    c106_leave(&a,NULL);
    assert(!c106_local && next->covered==96 && next->blank==80);
    assert(c106_groups==N+2 && c106_spans==3587 && c106_blank==1483808 && c106_covered==1483824);
    assert(!c100.stale && !c100.replay);
    puts("PASS joined counters, full coverage, nested bindings, fallback, changed interior and alias guards");
}
'''

if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    with tempfile.TemporaryDirectory(prefix='manet-batch-',dir=Path(__file__).resolve().parents[1]) as tmp:
        exe = Path(tmp)/'batch-test.exe'
        env = dict(os.environ,TEMP=tmp,TMP=tmp,TMPDIR=tmp)
        obj = exe.with_suffix('.o')
        subprocess.run(['clang','-std=c11','-O2','-Wall','-Werror','-pthread','-c','-x','c','-','-o',str(obj)],
                       input=source(),text=True,check=True,env=env,cwd=tmp)
        subprocess.run(['clang','-pthread',str(obj),'-o',str(exe)],check=True,env=env,cwd=tmp)
        output = subprocess.check_output([str(exe)],text=True,timeout=15)
        assert output.splitlines().count('manet-z106b: groups=8 spans=3584 blank=1483776 covered=1483776')==1
        print(output,end='')
