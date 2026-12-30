/* var52q: early boot, one owner. No device publication in this build.
 * A future publisher must mark EXPOSED before its first attempted write.
 * No recovery transition is inferred from a disabled bank or a timeout. */
enum manet_visibility { MANET_EMPTY, MANET_PRIVATE, MANET_EXPOSED, MANET_REVOKED, MANET_HOLD };
enum {
	MANET_BLOCKED=1, MANET_DRAINED=2, MANET_DISABLED=4, MANET_TLB_DONE=8,
	MANET_RESTORED=16, MANET_OWNED=32, MANET_RESET=64, MANET_ALL_PROOFS=127
};
struct manet_resources {
	vm_offset_t mem[17];
	unsigned count;
	enum manet_visibility visibility;
	unsigned proofs;
};
static struct manet_resources manet_pool;
#ifdef MANET_GUARD_TEST
#include "manet-a750-guard.h"
static bool
manet_flush_private(const struct manet_resources *pool)
{
	if (pool->count!=17 || pool->visibility!=MANET_PRIVATE) return false;
	unsigned pages=0;
	/* Eight buffers, then leaves, intermediate tables and root last.
	 * Skip CPU-only tracking storage, the TCM copy and allocation tails. */
	for (unsigned i=0;i<14;i++) {
		unsigned slot=i<8 ? i : 21-i;
		if (!pool->mem[slot] || (pool->mem[slot]&4095)) return false;
		FlushPoC_DcacheRegion(pool->mem[slot],manet_units[slot]*4096u);
		pages+=manet_units[slot];
	}
#ifndef MANET_MAP_HOST
	__asm__ volatile("dsb sy" ::: "memory");
#endif
	hakios_say("manet-gpu: cache regions=14 pages4=%u root_last=1\n",pages);
	return pages==144;
}
#endif

static bool
manet_releasable(enum manet_visibility state, unsigned proofs)
{
	return (state==MANET_PRIVATE && !proofs) ||
	    (state==MANET_REVOKED && proofs==MANET_ALL_PROOFS);
}

static unsigned
manet_release_pool(struct manet_resources *pool)
{
	if (pool->visibility==MANET_EMPTY && !pool->count) return 0;
	if (pool->count>17 || !manet_releasable(pool->visibility,pool->proofs)) {
		pool->visibility=MANET_HOLD;
		return 0;
	}
	unsigned released=pool->count;
	while (pool->count) {
		unsigned i=--pool->count;
		kmem_free(kernel_map,pool->mem[i],round_page(manet_units[i]*4096u));
		pool->mem[i]=0;
	}
	pool->proofs=0;
	pool->visibility=MANET_EMPTY;
	return released;
}

/* Non-cryptographic change detector over all owned pages including padding.
 * Verify the original PA list independently. Never log addresses or hashes. */
static bool
manet_check_pages(const struct manet_resources *pool,const uint64_t *phys,uint64_t *digest)
{
	if (pool->count!=17 || pool->visibility!=MANET_PRIVATE) return false;
	unsigned n=0;
	uint64_t h=14695981039346656037ULL;
	for (unsigned i=0;i<17;i++) {
		vm_size_t size=round_page(manet_units[i]*4096u);
		for (vm_size_t j=0;j<size;j+=PAGE_SIZE) {
			if (n>=48 || kvtophys(pool->mem[i]+j)!=phys[n++]) return false;
			volatile const uint64_t *p=(volatile const uint64_t *)(pool->mem[i]+j);
			for (unsigned k=0;k<PAGE_SIZE/8;k++) h=(h^p[k])*1099511628211ULL;
		}
	}
	*digest=h;
	return n==48;
}

#ifndef MANET_MAP_HOST
static void manet_a750_init(void);
#define manet_resource_probe manet_a750_init
#endif
