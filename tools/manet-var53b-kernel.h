/* Only compiled into the offline var53b build. Single translation unit in
 * board/drivers.c, with the pinned ArmSmmu4K library under its MIT license. */
#include "ArmSmmu4KContext.inc"
#include "ArmSmmu4KProgram.inc"
#include "ArmSmmu4KStreams.inc"
#include "manet-a750-session.h"

/* No boot argument substitutes for platform ownership. A platform adapter
 * must supply coherent HFI, pinned tables, independent TCM backup, fault
 * service, SCM recovery and the actual bank lease before calling this. */
static __attribute__((used,noinline)) void
manet_b53_window(struct b53 *session)
{
    if (!session || manet_pool.count!=17 || manet_pool.visibility!=MANET_PRIVATE ||
        !session->ctx.lower_tables ||
        session->ctx.lower_tables->root_physical!=kvtophys(manet_pool.mem[8]) ||
        session->firmware!=(const uint32_t *)manet_pool.mem[16]) {
        hakios_say("manet-gpu: var53b blocked platform unavailable published=0\n");
        return;
    }
    manet_pool.visibility=MANET_EXPOSED;
    enum b53_result result=b53_run(session);
    hakios_say("manet-gpu: var53b result=%u phase=%u failed=%u value=%#x\n",
        (unsigned)result,(unsigned)session->phase,(unsigned)session->failed,session->value);
    if (result==B53_REFUSED) {
        manet_pool.visibility=MANET_PRIVATE;
        return;
    }
    if (result==B53_HOLD) {
        manet_pool.visibility=MANET_HOLD;
        panic("manet-gpu: var53b unverified teardown, retain clocks and mappings");
    }
    manet_pool.visibility=MANET_REVOKED;
    manet_pool.proofs=MANET_ALL_PROOFS;
}
