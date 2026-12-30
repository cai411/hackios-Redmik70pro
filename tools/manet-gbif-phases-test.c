/* var52x: offline trace verifier only. No register access. A completed
 * model trace never grants a hardware lease or authorizes a page release. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "manet-a750-guard.h"

enum phase { INITIAL, CLIENT, ARBITER, CLEAR, DONE };
struct row { unsigned epoch, reset, fault, halt, ack; };
struct trace {
    struct row rows[8];
    unsigned epoch, index;
    enum phase phase;
};

static enum manet_drain observe(void *cookie)
{
    struct trace *t=cookie;
    if (!t->epoch || t->index>=8 || t->phase==DONE) return MANET_ABORT;
    struct row v=t->rows[t->index++];
    if (t->epoch!=v.epoch || v.reset!=1 || v.fault || ((v.halt|v.ack)&~3u))
        return MANET_ABORT;
    switch (t->phase) {
    case INITIAL:
        if (v.halt || v.ack) return MANET_ABORT;
        t->phase=CLIENT;
        break;
    case CLIENT:
        if (v.halt!=1 || (v.ack&2)) return MANET_ABORT;
        if (v.ack&1) t->phase=ARBITER;
        break;
    case ARBITER:
        if (v.halt!=2) return MANET_ABORT;
        if (v.ack&2) t->phase=CLEAR;
        break;
    case CLEAR:
        if (v.halt) return MANET_ABORT;
        if (!v.ack) {
            t->phase=DONE;
            return MANET_COMPLETE;
        }
        break;
    default: return MANET_ABORT;
    }
    return MANET_PENDING;
}

int main(void)
{
    const struct trace ok={.epoch=1,.rows={
        {1,1,0,0,0},{1,1,0,1,0},{1,1,0,1,1},{1,1,0,2,1},
        {1,1,0,2,2},{1,1,0,0,2},{1,1,0,0,0}}};
    assert(manet_claim_probe());
    struct trace t=ok;
    assert(manet_wait_drain(observe,&t,7)==MANET_COMPLETE && t.phase==DONE);
    assert(manet_wait_drain(observe,&t,1)==MANET_ABORT);
    for (unsigned n=1;n<7;n++) {
        t=ok;
        assert(manet_wait_drain(observe,&t,n)==MANET_PENDING);
    }
    for (unsigned i=0;i<7;i++) {
        for (unsigned j=0;j<5;j++) {
            t=ok;
            switch(j) {
            case 0: t.rows[i].epoch++; break;
            case 1: t.rows[i].reset=0; break;
            case 2: t.rows[i].fault=1; break;
            case 3: t.rows[i].halt^=8; break;
            case 4: t.rows[i].ack^=4; break;
            }
            assert(manet_wait_drain(observe,&t,7)==MANET_ABORT && t.index==i+1);
        }
    }
    t=ok; t.rows[0].halt=8; t.rows[0].ack=3;
    assert(manet_wait_drain(observe,&t,7)==MANET_ABORT && t.index==1);
    t=ok; t.rows[0].ack=3;
    assert(manet_wait_drain(observe,&t,7)==MANET_ABORT);
    t=ok; t.rows[2].ack=3;
    assert(manet_wait_drain(observe,&t,7)==MANET_ABORT);
    t=ok; t.rows[2].ack=0;
    assert(manet_wait_drain(observe,&t,7)==MANET_ABORT);
    t=ok; t.rows[4].ack=0;
    assert(manet_wait_drain(observe,&t,7)==MANET_ABORT);
    t=ok; t.rows[6].ack=2;
    assert(manet_wait_drain(observe,&t,7)==MANET_PENDING);
    uint32_t fault=1;
    assert(manet_poll_fault(&fault,false));
    t=ok;
    assert(manet_wait_drain(observe,&t,7)==MANET_ABORT && !t.index);
    manet_drop_probe();
    puts("50 GBIF client/arbiter model cases passed; no hardware drain inferred");
}
