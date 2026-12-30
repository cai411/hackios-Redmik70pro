/* SM8650 XO diagnostics. Order and offsets follow giulia_adreno.c stage 4.
 * Keep both root configurations, GX and all GMU/SMMU state untouched. */
#ifdef MANET_PLL_RO
#include "manet-a750-pll.h"
#endif
static void
manet_xo_write(volatile uint32_t *reg, uint32_t mask, uint32_t value)
{
	*reg = (*reg & ~mask) | (value & mask);
#if defined(__arm64__) || defined(__aarch64__)
	__asm__ volatile("dsb sy" ::: "memory");
#endif
}

#ifdef MANET_XO_UPDATE
#include "manet-a750-update.h"
#endif
#ifdef MANET_CLOCK_TEST
#include "manet-a750-clock.h"
#endif
static void
manet_xo_check(volatile uint32_t *cc)
{
	static const uint32_t offsets[] = {
		0x9318, 0x93ec, 0x93e8, 0x911c, 0x9148, 0x913c, 0x9144, 0x7000
	};
	uint32_t saved[sizeof(offsets)/sizeof(*offsets)];
	unsigned changed = 0, ready = 0, mismatch = 0;
	if (cc[0x931c/4] || cc[0x93f0/4] || !(cc[0x905c/4] & 1) ||
	    (cc[0x9108/4] & 3) || !(cc[0x9168/4] >> 31)) {
		hakios_say("manet-gpu: XO preconditions failed\n");
		return;
	}
	for (unsigned i = 0; i < sizeof(offsets)/sizeof(*offsets); i++) {
		volatile uint32_t *reg = &cc[offsets[i]/4];
		uint32_t mask = i < 2 ? 2u : 1u;
		saved[i] = *reg;
		hakios_say("manet-gpu: XO offset=%#x saved=%#x\n", offsets[i], saved[i]);
		manet_xo_write(reg, mask, mask);
		changed++;
		unsigned n = 0;
		for (; n < 2000; n++) {
			delay_for_interval(10, NSEC_PER_USEC);
			if (!(*reg & 0x80000000u)) break;
		}
		if (n == 2000) {
			hakios_say("manet-gpu: XO timeout offset=%#x value=%#x\n", offsets[i], *reg);
			goto restore;
		}
		ready++;
	}
	/* Only map the pages covering GMU +0x16000 and the SMMU ID registers. */
#if defined(MANET_TCM_WORD) || defined(MANET_TCM_BLOCKS)
	volatile uint32_t *gmu = (volatile uint32_t *)ml_io_map(0x3d68000, 0x18000);
#else
	volatile const uint32_t *gmu = (volatile const uint32_t *)ml_io_map(0x3d68000, 0x18000);
#endif
	volatile const uint32_t *smmu = (volatile const uint32_t *)ml_io_map(0x3da0000, 0x4000);
	if (!gmu || !smmu) {
		hakios_say("manet-gpu: XO mapping failed\n");
		goto restore;
	}
	hakios_say("manet-gpu: reading GMU reset and counter\n");
#ifdef MANET_SAMPLE_TEST
	uint64_t gmu_start = mach_absolute_time();
#endif
	uint32_t reset = gmu[0x16000/4], before = gmu[0x16220/4];
	delay_for_interval(1000, NSEC_PER_USEC);
	uint32_t after = gmu[0x16220/4];
#ifdef MANET_SAMPLE_TEST
#ifdef MANET_CX_AO_TEST
	/* Gen7-9-1 uses GMU_CX_AO_COUNTER_LO/HI (GPU word offsets 0x1f880/1). */
	manet_sample_pair("GMU", &gmu[0x16000/4], &gmu[0x16220/4], gmu_start, &gmu[0x16200/4]);
#else
	manet_sample_pair("GMU", &gmu[0x16000/4], &gmu[0x16220/4], gmu_start);
#endif
#endif
	hakios_say("manet-gpu: GMU reset=%#x before=%u after=%u delta=%u\n",
	    reset, before, after, after-before);
	hakios_say("manet-gpu: reading SMMU IDs\n");
	uint32_t id0 = smmu[0x20/4], id1 = smmu[0x24/4];
	hakios_say("manet-gpu: SMMU IDR0=%#x IDR1=%#x\n", id0, id1);
#ifdef MANET_SMMU_PROBE
#ifdef MANET_PLL_RO
	uint32_t pll[MANET_PLL_COUNT];
	if (reset!=1 || id0!=0x4c017e18 || id1!=0x40000016 ||
	    !manet_pll_snapshot(cc,gmu,smmu,pll,0)) goto restore;
#endif
	manet_smmu_probe(smmu,gmu,id0,id1);
#ifdef MANET_XO_UPDATE
	if (manet_guard.stable && manet_guard.passes==2 &&
	    !manet_guard.bank_fault && !manet_guard.global_fault) {
		manet_rail_tables();
		if (!manet_update_xo(cc,gmu,smmu)) {
			hakios_say("manet-gpu: update stopped\n");
			manet_guard.stable=false;
		}
	}
#endif
#ifdef MANET_CLOCK_TEST
	if (manet_guard.stable && manet_guard.passes==2 &&
	    !manet_guard.bank_fault && !manet_guard.global_fault) {
		manet_clock_run(cc,gmu,smmu);
	}
#endif
#ifdef MANET_PLL_RO
	if (manet_guard.stable && !manet_pll_snapshot(cc,gmu,smmu,pll,1))
		manet_guard.stable=false;
#endif
#endif
#ifdef MANET_TCM_RO
	if (reset == 1 && id0 == 0x4c017e18 && id1 == 0x40000016) {
		manet_tcm_snapshot(gmu);
	} else {
		hakios_say("manet-gpu: TCM skipped initial state\n");
	}
#endif
restore:
	while (changed) {
		unsigned i = --changed;
		volatile uint32_t *reg = &cc[offsets[i]/4];
		uint32_t mask = i < 2 ? 2u : 1u;
		manet_xo_write(reg, mask, saved[i]);
		if ((*reg ^ saved[i]) & mask) mismatch |= 1u << i;
	}
	hakios_say("manet-gpu: XO ready=%u restore_mismatch=%#x\n", ready, mismatch);
}
