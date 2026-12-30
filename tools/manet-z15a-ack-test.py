"""Run both generated touch_report37 implementations with a wrapped kernel log."""
from pathlib import Path
import subprocess
import tempfile
import sys

from manet_var53c37z15a_log import MSG, receipts


stub = r'''
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#include <sys/ioctl.h>
#define __printflike(a,b) __attribute__((format(__printf__,a,b)))
#define __unused __attribute__((unused))
struct proc;
struct z2_desc { unsigned n; };
static int manet_stage_z2(const struct z2_desc *d) { return -1; }
static int touch_reader=69, me=69, touch_lock, manet_input_trace=1;
static int proc_selfpid(void) { return me; }
static void lck_mtx_lock(int *v) { assert(!*v); *v=1; }
static void lck_mtx_unlock(int *v) { assert(*v); *v=0; }
static void manet_hid37_report(int pid) { assert(pid==touch_reader); }
static bool ml_get_interrupts_enabled(void) { return true; }
static char ring[128*1024], live[4096];
static unsigned written;
void loader_log_line(const char *line) {
    assert(!touch_lock && strlen(live)+strlen(line)<sizeof(live));
    strcat(live,line);
}
static int kprint(const char *format, ...) __printflike(1,2);
static int kprint(const char *format, ...) {
    char line[400];
    va_list args;
    va_start(args,format);
    int n=vsnprintf(line,sizeof(line),format,args);
    va_end(args);
    assert(!touch_lock && n>0 && (unsigned)n<sizeof(line));
    for(int j=0;j<n;j++) ring[written++%sizeof(ring)]=line[j];
    return n;
}
#define printf kprint
'''

test = r'''
#undef printf
static int send_row(unsigned *a) {
    return touch_report37(0,_IOW('H',37,touch_stats37),(caddr_t)a,0,NULL);
}
int main(void) {
    touch_stats37 a={0};
    me=70; assert(send_row(a)==EPERM);
    me=69; manet_input_trace=0; assert(send_row(a)==ENOTTY);
    assert(!written && !live[0]);
    manet_input_trace=1;
    assert(!touch_report37(0,_IOW('H',38,touch_stats37),(caddr_t)a,0,NULL));
    assert(!live[0]);
    for(unsigned i=1;i<=4;i++) {
        a[0]=a[4]=26*i; a[5]=a[7]=i; a[6]=24*i; a[11]=101*i;
        assert(!send_row(a));
        char h[128];
        snprintf(h,sizeof(h),"manet-c30: hid37 raw=%u merged=0 wake=0 passed=%u max=1 late=0 sum=10 peak=5\n",a[0],a[4]);
        loader_log_line(h);
        if(i==3) for(unsigned j=0;j<sizeof(ring);j++) ring[written++%sizeof(ring)]='x';
    }
    puts(live);
    puts("--- kernel message buffer ---");
    for(unsigned i=0;i<sizeof(ring);i++) putchar(ring[(written+i)%sizeof(ring)]);
    for(unsigned i=4;i<16;i++) assert(!send_row(a));
    assert(send_row(a)==EPERM);
}
'''

with tempfile.TemporaryDirectory() as td:
    for tag in (('z15','z15a','z16') if '--z16' in sys.argv else ('z15','z15a')):
        board = Path.home()/f'manet-build/var53c37{tag}-clean/hk/drivers/board'
        c = (board/'input.c').read_text()
        driver = c[c.index('typedef unsigned touch_stats37'):c.index('static const struct cdevsw touch_cdevsw')]
        scenario = test
        if tag == 'z16':
            driver = 'unsigned manet_z16_window=1;\n'+c[c.index('int manet_z16_reader(void);'):c.index('static const struct cdevsw touch_cdevsw')]
            scenario = test.replace('    me=70;',"""    unsigned ready=0;
    assert(!touch_report37(0,_IOR('H',41,unsigned),(caddr_t)&ready,0,NULL) && ready==1);
    me=70;assert(touch_report37(0,_IOR('H',41,unsigned),(caddr_t)&ready,0,NULL)==EPERM);
    me=70;""")
        header = (board/'log.h').read_text()
        log = '\n'.join(line for line in header.splitlines() if not line.startswith('#include'))
        for cc in ('gcc', 'clang-21'):
            exe = Path(td)/cc
            subprocess.run([cc, '-std=gnu11', '-O1', '-Werror', '-fsanitize=address,undefined',
                            '-fno-sanitize-recover=all', '-x', 'c', '-', '-o', exe],
                           input=stub+log+'\n'+driver+scenario, text=True, check=True)
            text = subprocess.check_output([exe], text=True)
            main, tail = text.split(MSG)
            proof = receipts(text)
            assert tail.count('ack37 pid=') == 1 and 'raw=104 ' in tail
            assert proof['verified'] == (tag != 'z15'), proof
            assert len(proof['primary']) == (4 if tag != 'z15' else 0)
            if tag != 'z15':
                assert proof['kernel_raw'] == [104]
                assert [row['peak_us'] for row in proof['primary']] == [101,202,303,404]
            print(cc, tag, 'live:', len(proof['primary']), 'kernel tail: 104, reader and limit checks OK')
