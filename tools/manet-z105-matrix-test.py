"""Host-only test of the horizontal overflow cache applied to z104 sources."""
from pathlib import Path
import os
import runpy
import subprocess
import tempfile


def source():
    tools = Path(__file__).resolve().parent
    parts = runpy.run_path(str(tools / 'manet-z104-user.py'))['inputs']()
    parts = runpy.run_path(str(tools / 'manet-z105-matrix.py'))['attach'](parts)
    client = parts['manet-z16f1-client.inc'].decode()
    # Keep the same acquire/release, fetch-add and overlap semantics as the client.
    macros = client[client.index('#define ZB_GET('):client.index('static unsigned zb_active')]
    locks = client[client.index('static bool zb_lock('):client.index('static bool zd_change(')]
    return PRELUDE + macros + locks + parts['manet-z59-cache.inc'].decode() + TEST


PRELUDE = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define say printf
static struct { unsigned polygon; } c50_current;
'''

TEST = r'''
static unsigned calls;
static void reference(uint32_t *d,const uint32_t *s,unsigned long n,const float *m){
    calls++;
    for(unsigned i=0;i<n;i++)d[i]=s[i]+(unsigned)m[19];
}

typedef void (*transform)(uint32_t *,const uint32_t *,unsigned long,const float *,c59_fn);
static void check(transform run,struct c59_entry *table,struct c59_entry *overflow,
                  unsigned *trials,unsigned *audits,unsigned *hits,unsigned *busy,
                  unsigned *bad,unsigned *stop,unsigned *extra,unsigned *reused){
    enum { N=128 };
    uint32_t s[N]={0},d[N]={0};
    float m[20]={0};
    m[19]=3;
    struct c59_entry *main=table+((N*2654435761u)>>24);
    struct c59_entry *row=overflow+((N*2246822519u)>>26);
    assert(!main->n && !row->n && !*extra && !*reused);
    calls=0;
    run(d,s,N,m,reference);
    assert(main->n==N && !row->n && !*extra && calls==1);
    assert(zb_lock(&main->lock));
    for(unsigned i=0;i<19;i++)run(d,s,N,m,reference);
    assert(*trials==20 && *audits==16 && *extra==19 && *reused==2 && *hits==2);
    assert(calls==18 && d[57]==3 && main->lock && !row->lock);

    // Neither the changed pixel nor the coefficient affects the two hashes.
    s[57]=11;run(d,s,N,m,reference);
    assert(d[57]==14 && *reused==2 && calls==19);
    m[19]=8;run(d,s,N,m,reference);
    assert(d[57]==19 && *reused==2 && calls==20);
    memcpy(d,s,sizeof(s));run(d,d,N,m,reference);
    assert(d[57]==19 && *reused==3 && calls==20);

    assert(zb_lock(&row->lock));
    s[57]=15;run(d,s,N,m,reference);
    assert(d[57]==23 && calls==21 && *busy==1 && *trials==23 && *extra==22);
    assert(row->lock && main->lock && row->input[57]==11 && !main->input[57]);
    ZB_SET(row->lock,0);
    s[57]=11;
    for(unsigned i=23;i<64;i++)run(d,s,N,m,reference);
    assert(*trials==64 && *reused==44 && *extra==63 && !*bad && !*stop);
    // ZB_ADD returns the old value. Trial 65 gets audit ticket 64.
    row->output[57]^=1;
    run(d,s,N,m,reference);
    assert(d[57]==19 && *trials==65 && *audits==17 && *bad && *stop);
    assert(*extra==64 && *reused==44 && calls==22 && !row->lock);
    ZB_SET(main->lock,0);
    run(d,s,N,m,reference);
    assert(d[57]==19 && calls==23 && *trials==65 && *extra==64);
}

int main(void){
    check(c94_matrix,c94_entries,c105_overflow94,&c94_trials,&c94_audits,&c94_hits,
          &c94_busy,&c94_bad,&c94_stop,&c105_extra94,&c105_hits94);
    assert(!c95_trials && !c95_bad && !c95_stop);
    check(c95_matrix,c95_entries,c105_overflow95,&c95_trials,&c95_audits,&c95_hits,
          &c95_busy,&c95_bad,&c95_stop,&c105_extra95,&c105_hits95);
    assert(!c59_trials && !c59_hits && !c99_extra && !c99_hits);
    c59_dump();
}
'''


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='manet-matrix-', dir=Path(__file__).resolve().parents[1]) as folder:
        exe = Path(folder) / 'matrix-test.exe'
        obj = Path(folder) / 'matrix-test.o'
        env = dict(os.environ, TMPDIR=folder, TEMP=folder, TMP=folder)
        subprocess.run(['clang', '-std=c11', '-O2', '-c', '-x', 'c', '-', '-o', str(obj)],
                       input=source(), text=True, check=True, env=env)
        subprocess.run(['clang', str(obj), '-o', str(exe)], check=True, env=env)
        lines = subprocess.check_output([str(exe)], text=True, timeout=10).splitlines()
    expected = 'manet-z105m: extra94=64 hits94=44 extra95=64 hits95=44'
    if lines.count(expected) != 1:
        raise RuntimeError(lines)
    print(expected)
    print('PASS horizontal matrix primary, overflow, byte checks, both locks busy, audit failure and isolation')
