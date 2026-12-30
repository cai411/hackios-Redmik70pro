/* var52r. Serializes this driver's probe only. Not a platform CB/ASID lease. */
#ifndef MANET_GUARD_H
#define MANET_GUARD_H
static unsigned manet_probe_busy;
struct manet_guard {
	uint32_t global_fault, bank_fault;
	unsigned global_reads, bank_reads, passes;
	bool stable;
};
static struct manet_guard manet_guard;

static bool
manet_claim_probe(void)
{
	unsigned idle=0;
	if (!__atomic_compare_exchange_n(&manet_probe_busy,&idle,1,false,
	    __ATOMIC_ACQUIRE,__ATOMIC_RELAXED)) return false;
	manet_guard=(struct manet_guard){0};
	return true;
}

static void
manet_drop_probe(void)
{
	__atomic_store_n(&manet_probe_busy,0,__ATOMIC_RELEASE);
}

/* Sticky until a new private probe. Never acknowledge or clear device faults. */
static uint32_t
manet_poll_fault(volatile const uint32_t *reg, bool bank)
{
	uint32_t value=*reg;
	if (bank) {
		manet_guard.bank_reads++;
		manet_guard.bank_fault|=value;
	} else {
		manet_guard.global_reads++;
		manet_guard.global_fault|=value;
	}
	return manet_guard.bank_fault | manet_guard.global_fault;
}

/* An answer must be explicit and current. Neither reset nor TLBSYNC is a
 * drain acknowledgement. A real backend is intentionally absent in var52r. */
enum manet_drain { MANET_UNAVAILABLE, MANET_PENDING, MANET_COMPLETE, MANET_ABORT };
typedef enum manet_drain (*manet_drain_poll)(void *);
static enum manet_drain
manet_wait_drain(manet_drain_poll poll,void *cookie,unsigned budget)
{
	if (!poll) return MANET_UNAVAILABLE;
	if (!budget || budget>64) return MANET_ABORT;
	for (unsigned i=0;i<budget;i++) {
		if (manet_guard.bank_fault || manet_guard.global_fault) return MANET_ABORT;
		enum manet_drain state=poll(cookie);
		if (manet_guard.bank_fault || manet_guard.global_fault) return MANET_ABORT;
		if (state==MANET_COMPLETE) return state;
		if (state!=MANET_PENDING) return MANET_ABORT;
	}
	return MANET_PENDING;
}
#endif
