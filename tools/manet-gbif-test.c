/* var52u host-only trace model. No MMIO. A GBIF edge alone is not proof
 * that all ports drained, or permission to release any memory. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "manet-a750-guard.h"

struct sample {
    unsigned epoch, reset, halt, ack, fault;
};
struct trace {
    unsigned epoch, next, n;
    struct sample row[8];
};

static enum manet_drain step(void *arg)
{
    struct trace *t=arg;
    if (!t->epoch || t->next>=t->n || t->next>=8) return MANET_ABORT;
    unsigned i=t->next++;
    struct sample s=t->row[i];
    if (s.epoch!=t->epoch || s.reset!=1 || s.fault) return MANET_ABORT;
    /* Require quiet baseline and matching halt readback. Do not accept a
     * preexisting ack or mutations to bits outside the candidate mask. */
    if (!i) return (s.halt || s.ack) ? MANET_ABORT : MANET_PENDING;
    if (s.halt!=2 || (s.ack&~2u)) return MANET_ABORT;
    return s.ack==2 ? MANET_COMPLETE : MANET_PENDING;
}

int main(void)
{
    const struct trace good={7,0,4,{{7,1,0,0,0},{7,1,2,0,0},
                                  {7,1,2,0,0},{7,1,2,2,0}}};
    assert(manet_claim_probe());
    struct trace t=good;
    assert(manet_wait_drain(step,&t,4)==MANET_COMPLETE && t.next==4);
    t=good;
    assert(manet_wait_drain(step,&t,3)==MANET_PENDING && t.next==3);
    t=good; t.row[0].ack=2;
    assert(manet_wait_drain(step,&t,4)==MANET_ABORT);
    /* var52u: bit 1 already high in ACK without a matching request.
     * A level-only poll would succeed even before issuing any request. */
    t=good; t.row[0].halt=8; t.row[0].ack=3;
    assert(!(t.row[0].halt&2) && (t.row[0].ack&2));
    assert(manet_wait_drain(step,&t,4)==MANET_ABORT && t.next==1);
    t=good; t.row[3].ack=0;
    assert(manet_wait_drain(step,&t,4)==MANET_PENDING);
    for (unsigned i=0;i<4;i++) {
        for (unsigned j=0;j<5;j++) {
            t=good;
            switch (j) {
            case 0: t.row[i].epoch--; break;
            case 1: t.row[i].reset=0; break;
            case 2: t.row[i].fault=1; break;
            case 3: t.row[i].halt^=2; break;
            case 4: t.row[i].ack|=1; break;
            }
            assert(manet_wait_drain(step,&t,4)==MANET_ABORT && t.next==i+1);
        }
    }
    uint32_t fault=1;
    assert(manet_poll_fault(&fault,true));
    t=good;
    assert(manet_wait_drain(step,&t,4)==MANET_ABORT && !t.next);
    manet_drop_probe();
    puts("GBIF CPU model: 26 cases passed including var52u baseline. No hardware drain established.");
}
