"""Isolate the actual z16b mailbox and atlas code. GPU results are simulated."""
from pathlib import Path
import subprocess
import tempfile

tools = Path(__file__).resolve().parent
source = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "manet-z16b-row.h"
static unsigned z16_state=1;
#include "manet-z16b-worker.inc"

enum { N=384*56, PAD=32 };
static uint32_t f[N+2*PAD], b[N+2*PAD], p[N+2*PAD];
static struct zb_row row;
static struct zb_reply reply;
static uint32_t over(uint32_t top,uint32_t bottom) {
    uint32_t v=0;
    for(unsigned k=0;k<32;k+=8)
        v|=(((top>>k)&255)+(((bottom>>k)&255)*(255-(top>>24))+127)/255)<<k;
    return v;
}
static void reject(struct zb_row x) {
    assert(!manet_zb_send(&x) && !zb_state && !zb_tag);
}
static void trial(unsigned tag,unsigned diff,unsigned guard) {
    row.tag=tag;
    for(unsigned i=0;i<N+2*PAD;i++) {
        f[i]=0x10000000+i; b[i]=0x20000000+i; p[i]=0x30000000+i;
    }
    assert(manet_zb_send(&row) && zb_state==2);
    assert(!manet_zb_send(&row) && !manet_zb_recv(&reply));
    struct zb_row saved=row;
    memset(&row,0,sizeof(row));
    assert(zb_stage(f+PAD,b+PAD) && zb_state==3);
    assert(!zb_stage(f+PAD,b+PAD) && !manet_zb_recv(&reply));
    for(unsigned i=0;i<ZB_N;i++) {
        unsigned j=PAD+(i/16)*384+368+i%16;
        assert(j==PAD+zb_at(i));
        assert(f[j]==saved.top[i] && b[j]==saved.bottom[i]);
        p[j]=over(f[j],b[j]);
    }
    if(diff) p[PAD+zb_at(255)]^=1u<<16;
    zb_readback(100+tag,p+PAD,b+PAD);
    assert(!manet_zb_recv(&reply));
    for(unsigned i=0;i<N+2*PAD;i++) {
        bool extra=i>=PAD && i<PAD+16*384 && (i-PAD)%384>=368;
        if(extra) {
            assert(!p[i] && !b[i]);
        } else {
            assert(f[i]==0x10000000+i && b[i]==0x20000000+i && p[i]==0x30000000+i);
        }
    }
    zb_finish(guard);
    assert(zb_state==4 && !manet_zb_send(&saved));
    assert(manet_zb_recv(&reply) && !zb_state && !manet_zb_recv(&reply));
    assert(reply.seq==100+tag && reply.tag==tag);
    assert(reply.mismatch==(guard?ZB_N+1:diff));
    for(unsigned i=0;i<ZB_N;i++)
        assert(reply.pixels[i]==(saved.ref[i]^((diff&&i==255)?1u<<16:0)));
    assert(!manet_zb_send(&saved) && !zb_state);
    row=saved;
}
int main(void) {
    assert(!manet_zb_recv(&reply) && !zb_stage(f+PAD,b+PAD));
    row.width=ZB_N; row.tag=1;
    reject(row);
    for(unsigned i=0;i<ZB_N;i++) {
        row.top[i]=0x80401000u+(i%128);
        row.bottom[i]=0xff001040u+(i<<16);
        row.ref[i]=over(row.top[i],row.bottom[i]);
    }
    assert(zb_mixed(&row)==ZB_N);
    struct zb_row x=row;
    x.tag=0; reject(x); x.tag=ZB_LIMIT+1; reject(x); x.tag=2; reject(x);
    x=row; x.width--; reject(x); x.width+=2; reject(x);
    x=row; x.top[255]=0x40410000; reject(x);
    x=row; x.bottom[0]=0x80810000; reject(x);
    z16_state=2; reject(row); z16_state=1;
    trial(1,0,0); trial(2,1,0); trial(3,0,1); trial(4,0,0);
    assert(zb_tested==4 && zb_exact==2 && zb_diff==ZB_N+2 && zb_max==1);
    assert(zb_tag==4 && zb_mixed_pixels==4*ZB_N);
    puts("mailbox, immutable copies, atlas isolation, guards, pixel delta and invalid requests OK");
}
'''

with tempfile.TemporaryDirectory(prefix="manet-z16b-worker-") as temp:
    for cc in ("gcc", "clang-21"):
        exe = Path(temp) / cc
        subprocess.run([cc, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                        "-no-pie", "-I", str(tools), "-x", "c", "-", "-o", str(exe)],
                       text=True, input=source, check=True)
        print(cc, flush=True)
        subprocess.run([exe], check=True)
