#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define MANET_CLOCK_HOST 1
#define NSEC_PER_USEC 1000
static void hakios_say(const char *fmt, ...) { (void)fmt; }

static uint32_t cc[0x9800 / 4];
static uint32_t gmu[0x18000 / 4];
static uint32_t smmu[0x4000 / 4];
static uint32_t gcc_vote;

static uint32_t saved_expect_pll[13];
static unsigned scenario;
static unsigned poll_count;
static unsigned writes;
static unsigned ao_step;
static bool pll_lock_pending;
static bool pll_unlock_pending;
static unsigned root_cmd_pending; /* 0, 0x93ec, 0x9318 */
static bool root_restoring;
static bool in_pll_restore;
static bool fault_injected;

static void
manet_xo_write(volatile uint32_t *reg, uint32_t mask, uint32_t value)
{
	writes++;
	uint32_t next = (*reg & ~mask) | (value & mask);
	ptrdiff_t cc_off = reg - cc;

	/* Inject readback mismatches on config / vote writes. */
	if (scenario == 10 && cc_off == 0x1020 / 4 && !fault_injected) {
		fault_injected = true;
		*reg = next ^ 1u;
		return;
	}
	if (scenario == 11 && reg == &gcc_vote && (value & (1u << 15))) {
		/* Ignore GCC vote set */
		return;
	}
	if (scenario == 12 && cc_off == 0x93f0 / 4 && value == 0x505u) {
		*reg = 0x101u;
		return;
	}
	if (scenario == 13 && cc_off == 0x931c / 4 && value == 0x303u) {
		*reg = 0x101u;
		return;
	}
	if (scenario == 14 && cc_off == 0x1000 / 4 && (mask & 1u) && (value & 1u)) {
		/* Drop lock bit when OUTCTRL is asserted */
		*reg = next & ~0x80000000u;
		return;
	}
	if (scenario == 15 && cc_off == 0x1018 / 4 && value == 0x1u) {
		/* PLL1 restore readback mismatch on USER_CTL */
		*reg = 0x3u;
		return;
	}
	if (scenario == 16 && reg == &gcc_vote && !(value & (1u << 15)) && mask == (1u << 15)) {
		/* GCC vote restore stuck high */
		*reg = next | (1u << 15);
		return;
	}
	if ((cc_off == 0x93f0 / 4 || cc_off == 0x931c / 4) && value == 0u) {
		root_restoring = true;
	}
	if (scenario == 24 && cc_off == 0x1000 / 4 && (mask & 4u) && !(value & 4u)) {
		in_pll_restore = true;
	}

	*reg = next;

	if (cc_off == 0x1004 / 4 && value == 1u) {
		pll_lock_pending = true;
	}
	if (cc_off == 0x1004 / 4 && value == 0u) {
		pll_unlock_pending = true;
	}
	if (cc_off == 0x93ec / 4 && (mask & 1u) && (value & 1u)) {
		root_cmd_pending = 0x93ec;
	}
	if (cc_off == 0x9318 / 4 && (mask & 1u) && (value & 1u)) {
		root_cmd_pending = 0x9318;
	}
}

static void
delay_for_interval(unsigned us, unsigned scale)
{
	assert(scale == NSEC_PER_USEC);
	if (us == 1000u) {
		/* Active hold window AO tick step */
		if (scenario == 23) {
			/* Simulate frozen AO counter */
			return;
		}
		if (scenario == 25) {
			gmu[0x16000 / 4] = 0; /* Reset lost during active hold */
		}
		if (scenario == 26) {
			smmu[0x48 / 4] = 0x2; /* SMMU fault during active hold */
		}
		if (scenario == 27) {
			cc[0x905c / 4] = 0; /* GX unexpectedly powered */
		}
		ao_step += 19200;
		gmu[0x16200 / 4] = ao_step;
		return;
	}
	assert(us == 10u);
	poll_count++;

	if (pll_lock_pending) {
		if (scenario == 1) {
			/* PLL1 lock timeout */
			return;
		}
		if (scenario == 2) {
			/* Reset lost while waiting for PLL1 lock */
			gmu[0x16000 / 4] = 0;
			return;
		}
		if (scenario == 3) {
			/* SMMU fault while waiting for PLL1 lock */
			smmu[0x48 / 4] = 1;
			return;
		}
		if (poll_count >= 3) {
			cc[0x1000 / 4] |= 0x80000000u;
			pll_lock_pending = false;
		}
		return;
	}
	if (pll_unlock_pending) {
		if (scenario == 24 && in_pll_restore) {
			/* Lock bit fails to clear during restore */
			return;
		}
		cc[0x1000 / 4] &= ~0x80000000u;
		pll_unlock_pending = false;
		return;
	}
	if (root_cmd_pending == 0x93ec) {
		if (scenario == 4 && !root_restoring) {
			/* HUB switch timeout */
			return;
		}
		if (scenario == 17 && root_restoring) {
			/* HUB restore timeout -> must retain PLL1 and GCC vote */
			return;
		}
		if (scenario == 19 && !root_restoring) {
			/* Reset lost during HUB switch */
			gmu[0x16000 / 4] = 0;
			return;
		}
		cc[0x93ec / 4] &= ~1u;
		root_cmd_pending = 0;
		return;
	}
	if (root_cmd_pending == 0x9318) {
		if (scenario == 5 && !root_restoring) {
			/* GMU switch timeout */
			return;
		}
		if (scenario == 18 && root_restoring) {
			/* GMU restore timeout -> must retain PLL1 and GCC vote */
			return;
		}
		if (scenario == 20 && !root_restoring) {
			/* SMMU fault during GMU switch */
			smmu[0x48 / 4] = 0x4;
			return;
		}
		cc[0x9318 / 4] &= ~1u;
		root_cmd_pending = 0;
		return;
	}
}

#include "manet-a750-clock.h"

static void
reset_model(void)
{
	memset(cc, 0, sizeof(cc));
	memset(gmu, 0, sizeof(gmu));
	memset(smmu, 0, sizeof(smmu));
	poll_count = 0;
	writes = 0;
	ao_step = 1000;
	pll_lock_pending = false;
	pll_unlock_pending = false;
	root_cmd_pending = 0;
	root_restoring = false;
	in_pll_restore = false;
	fault_injected = false;

	/* Exact manet baseline from dist/var52z-xo.txt */
	cc[0x1000 / 4] = 0x100u;
	cc[0x1004 / 4] = 0u;
	cc[0x1010 / 4] = 0u;
	cc[0x1014 / 4] = 0u;
	cc[0x1018 / 4] = 0x1u;
	cc[0x101c / 4] = 0x805u;
	cc[0x1020 / 4] = 0x20485699u;
	cc[0x1024 / 4] = 0x00182261u;
	cc[0x1028 / 4] = 0x82aa299cu;
	cc[0x102c / 4] = 0u;
	cc[0x1030 / 4] = 0u;
	cc[0x1034 / 4] = 0x8000u;
	cc[0x1038 / 4] = 0x32u;
	cc[0x9108 / 4] = 0x0022f800u; /* CX collapsed bit cleared = ON */
	cc[0x9168 / 4] = 0x80000202u; /* CX power ack = 1 */
	cc[0x905c / 4] = 0x00888801u; /* GX collapsed = 1 */
	cc[0x9318 / 4] = 2u;
	cc[0x931c / 4] = 0u;
	cc[0x93ec / 4] = 2u;
	cc[0x93f0 / 4] = 0u;
	cc[0x942c / 4] = 1u;
	gmu[0x16000 / 4] = 1u;
	gmu[0x16200 / 4] = ao_step;
	smmu[0x48 / 4] = 0u;
	gcc_vote = 0x00e0257fu;

	for (unsigned i = 0; i < 13; i++)
		saved_expect_pll[i] = cc[manet_clk_pll_offsets[i] / 4];
}

static bool
pll_fully_restored(void)
{
	for (unsigned i = 0; i < 13; i++) {
		if (cc[manet_clk_pll_offsets[i] / 4] != saved_expect_pll[i])
			return false;
	}
	return true;
}

int
main(void)
{
	/* Scenario 0: normal 520 MHz lock + GPLL0 vote + HUB 200 + GMU 260 + restore */
	scenario = 0;
	reset_model();
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == true);
	assert(pll_fully_restored());
	assert(gcc_vote == 0x00e0257fu);
	assert(cc[0x9318 / 4] == 2u && cc[0x931c / 4] == 0u);
	assert(cc[0x93ec / 4] == 2u && cc[0x93f0 / 4] == 0u);
	assert(gmu[0x16000 / 4] == 1u && smmu[0x48 / 4] == 0u);

	/* Scenarios 1..3: PLL1 lock timeout / reset lost / SMMU fault */
	for (scenario = 1; scenario <= 3; scenario++) {
		reset_model();
		assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
		assert(pll_fully_restored());
		assert(gcc_vote == 0x00e0257fu);
		assert(cc[0x93ec / 4] == 2u && cc[0x93f0 / 4] == 0u);
		assert(cc[0x9318 / 4] == 2u && cc[0x931c / 4] == 0u);
	}

	/* Scenario 4: HUB switch timeout -> HUB restored, PLL1 & vote restored */
	scenario = 4;
	reset_model();
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
	assert(pll_fully_restored());
	assert(gcc_vote == 0x00e0257fu);
	assert(cc[0x93f0 / 4] == 0u && cc[0x931c / 4] == 0u);

	/* Scenario 5: GMU switch timeout -> GMU & HUB restored, PLL1 & vote restored */
	scenario = 5;
	reset_model();
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
	assert(pll_fully_restored());
	assert(gcc_vote == 0x00e0257fu);
	assert(cc[0x93f0 / 4] == 0u && cc[0x931c / 4] == 0u);

	/* Scenarios 10..14: readback mismatches / lock lost on OUTCTRL */
	for (scenario = 10; scenario <= 14; scenario++) {
		reset_model();
		assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
		assert(pll_fully_restored());
		assert(gcc_vote == 0x00e0257fu);
		assert(cc[0x93f0 / 4] == 0u && cc[0x931c / 4] == 0u);
	}

	/* Scenario 15: PLL1 restore mismatch detected */
	scenario = 15;
	reset_model();
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
	assert(cc[0x1018 / 4] == 0x3u);

	/* Scenario 16: GCC vote restore mismatch detected */
	scenario = 16;
	reset_model();
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
	assert((gcc_vote & (1u << 15)) != 0);
	assert(pll_fully_restored());

	/* Scenario 17: HUB restore timeout -> RETAIN PLL1 and GCC vote! */
	scenario = 17;
	reset_model();
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
	assert((cc[0x1000 / 4] & 0x80000005u) == 0x80000005u);
	assert((gcc_vote & (1u << 15)) != 0);

	/* Scenario 18: GMU restore timeout -> RETAIN PLL1 and GCC vote! */
	scenario = 18;
	reset_model();
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
	assert((cc[0x1000 / 4] & 0x80000005u) == 0x80000005u);
	assert((gcc_vote & (1u << 15)) != 0);

	/* Scenarios 19..20: fault during HUB/GMU switch -> clean rollback */
	for (scenario = 19; scenario <= 20; scenario++) {
		reset_model();
		assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
		assert(pll_fully_restored());
		assert(gcc_vote == 0x00e0257fu);
		assert(cc[0x93f0 / 4] == 0u && cc[0x931c / 4] == 0u);
	}

	/* Scenarios 23..27: active window / unlock anomalies */
	for (scenario = 23; scenario <= 27; scenario++) {
		reset_model();
		assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
		if (scenario != 24)
			assert(pll_fully_restored());
		else
			assert((cc[0x1000 / 4] & 0x80000000u) != 0);
		assert(gcc_vote == 0x00e0257fu);
	}

	/* Precondition rejections: ZERO writes guaranteed */
	static const unsigned bad_cc_offs[] = {
		0x9108, 0x9168, 0x905c, 0x942c,
		0x1000, 0x1004, 0x1010, 0x1014, 0x1018,
		0x9318, 0x931c, 0x93ec, 0x93f0,
	};
	scenario = 0;
	for (unsigned i = 0; i < sizeof(bad_cc_offs) / sizeof(bad_cc_offs[0]); i++) {
		reset_model();
		unsigned off = bad_cc_offs[i];
		cc[off / 4] ^= (off == 0x9168 ? (1u << 31) : off == 0x1018 ? (1u << 25) : 1u);
		assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false);
		assert(writes == 0);
	}
	/* GMU reset lost, SMMU fault, bad GCC read, NULL GCC pointer */
	reset_model(); gmu[0x16000 / 4] = 0;
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false && writes == 0);
	reset_model(); smmu[0x48 / 4] = 1;
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false && writes == 0);
	reset_model(); gcc_vote = 0xffffffffu;
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false && writes == 0);
	reset_model();
	assert(manet_clock_switch(cc, gmu, smmu, NULL) == false && writes == 0);
	/* 0xffffffff in PLL1 register during snapshot */
	reset_model(); cc[0x102c / 4] = 0xffffffffu;
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == false && writes == 0);

	/* Pre-existing GCC bit 15 vote must be preserved on restore */
	reset_model();
	gcc_vote = 0x00e0a57fu;
	assert(manet_clock_switch(cc, gmu, smmu, &gcc_vote) == true);
	assert(gcc_vote == 0x00e0a57fu);

	puts("39 var53a clock switch/restore/fault cases passed");
	return 0;
}
