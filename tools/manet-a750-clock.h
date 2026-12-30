/* var53a: Adreno 750 low-gear operating clock switch and restore validation.
 * Target: PLL1 520 MHz, GCC GPLL0 vote (bit 15), HUB 200 MHz (0x505), GMU 260 MHz (0x303).
 * Safety: GMU stays in reset, GX stays collapsed, no SMMU writes, no GBIF writes.
 * Rail policy: keep bootloader CX/MX/MXC votes (RPMh DRV 3.0 cannot read back live
 * ARC votes, so writing level 64 could lower a higher bootloader proxy vote, and
 * restoring to 0 would drop it). */
#ifndef MANET_CLOCK_H
#define MANET_CLOCK_H

static const uint32_t manet_clk_pll_offsets[13] = {
	0x1000, 0x1004, 0x1010, 0x1014, 0x1018, 0x101c,
	0x1020, 0x1024, 0x1028, 0x102c, 0x1030, 0x1034, 0x1038
};

/* Vendor 520 MHz Lucid OLE config (gpucc-pineapple.c / Ace 5 giulia_gmu_start.h).
 * 19.2 MHz * (27 + 0x1555 / 65536) = 519.9999 MHz. */
static const uint32_t manet_clk_pll_520[11] = {
	0x4444001bu, /* 0x1010 L_VAL: ringosc=0x44, cal_l=0x44, L=0x1b (27) */
	0x00001555u, /* 0x1014 ALPHA_VAL */
	0x00000007u, /* 0x1018 USER_CTL: PLL_OUT_MASK=0x7, ENABLE_VOTE_RUN=0 */
	0x00000005u, /* 0x101c USER_CTL_U */
	0x20485699u, /* 0x1020 CFG_CTL */
	0x00182261u, /* 0x1024 CFG_CTL_U */
	0x82aa299cu, /* 0x1028 CFG_CTL_U1 */
	0x00000000u, /* 0x102c TEST_CTL */
	0x00000003u, /* 0x1030 TEST_CTL_U */
	0x00009000u, /* 0x1034 TEST_CTL_U1 */
	0x00000034u, /* 0x1038 TEST_CTL_U2 */
};

enum {
	MANET_CLK_PLL_MODE = 0x1000,
	MANET_CLK_PLL_OPMODE = 0x1004,
	MANET_CLK_GMU_CMD = 0x9318,
	MANET_CLK_GMU_CFG = 0x931c,
	MANET_CLK_HUB_CMD = 0x93ec,
	MANET_CLK_HUB_CFG = 0x93f0,
	MANET_CLK_HUB_DIV = 0x942c,
	MANET_CLK_GMU_260 = 0x303u,  /* src=3 (PLL1_MAIN), hid=3 (/2) */
	MANET_CLK_HUB_200 = 0x505u,  /* src=5 (GPLL0_MAIN), hid=5 (/3) */
	MANET_CLK_GPLL0_BIT = (1u << 15),
	MANET_CLK_POLL_MAX = 2000u,
	MANET_CLK_POLL_US = 10u,
	MANET_CLK_AO_US = 1000u,
};

static bool
manet_clk_safe_base(volatile const uint32_t *cc, volatile const uint32_t *gmu,
    volatile const uint32_t *smmu)
{
	return gmu[0x16000/4] == 1 && !smmu[0x48/4] &&
	    !(cc[0x9108/4] & 3u) && (cc[0x9168/4] >> 31) &&
	    (cc[0x905c/4] & 1u) && cc[MANET_CLK_HUB_DIV/4] == 1u;
}

static bool
manet_clk_idle_initial(volatile const uint32_t *cc, volatile const uint32_t *gmu,
    volatile const uint32_t *smmu, volatile const uint32_t *gcc_vote)
{
	if (!gcc_vote || !manet_clk_safe_base(cc, gmu, smmu))
		return false;
	if (*gcc_vote == 0xffffffffu)
		return false;
	return cc[MANET_CLK_PLL_MODE/4] == 0x100u &&
	    cc[MANET_CLK_PLL_OPMODE/4] == 0u &&
	    cc[0x1010/4] == 0u && cc[0x1014/4] == 0u &&
	    !(cc[0x1018/4] & (1u << 25)) &&
	    cc[MANET_CLK_GMU_CMD/4] == 2u && cc[MANET_CLK_GMU_CFG/4] == 0u &&
	    cc[MANET_CLK_HUB_CMD/4] == 2u && cc[MANET_CLK_HUB_CFG/4] == 0u;
}

static bool
manet_clk_poll_clear(volatile const uint32_t *cc, volatile const uint32_t *gmu,
    volatile const uint32_t *smmu, volatile const uint32_t *reg,
    uint32_t mask, uint32_t expected, unsigned *polls_out, bool check_safe)
{
	unsigned polls = 0;
	while (((*reg & mask) != expected) && polls < MANET_CLK_POLL_MAX) {
		if (check_safe && !manet_clk_safe_base(cc, gmu, smmu)) {
			*polls_out = polls;
			return false;
		}
		delay_for_interval(MANET_CLK_POLL_US, NSEC_PER_USEC);
		polls++;
	}
	*polls_out = polls;
	if ((*reg & mask) != expected)
		return false;
	return !check_safe || manet_clk_safe_base(cc, gmu, smmu);
}

static bool
manet_clk_set_root(volatile uint32_t *cc, volatile const uint32_t *gmu,
    volatile const uint32_t *smmu, uint32_t cmd_off, uint32_t target_cfg,
    const char *tag, bool check_safe)
{
	volatile uint32_t *cmd = cc + cmd_off / 4;
	volatile uint32_t *cfg = cc + (cmd_off + 4) / 4;
	if (check_safe && !manet_clk_safe_base(cc, gmu, smmu)) {
		hakios_say("manet-gpu: clock root=%s unsafe before write\n", tag);
		return false;
	}
	manet_xo_write(cfg, 0xffffffffu, target_cfg);
	uint32_t cfg_rb = *cfg;
	if (cfg_rb != target_cfg) {
		hakios_say("manet-gpu: clock root=%s cfg mismatch wrote=%#x read=%#x\n",
		    tag, target_cfg, cfg_rb);
		return false;
	}
	manet_xo_write(cmd, 1u, 1u);
	unsigned polls = 0;
	bool cleared = manet_clk_poll_clear(cc, gmu, smmu, cmd, 1u, 0u, &polls, check_safe);
	uint32_t cmd_rb = *cmd;
	cfg_rb = *cfg;
	bool ok = cleared && cfg_rb == target_cfg && !(cmd_rb & 1u);
	hakios_say("manet-gpu: clock root=%s target=%#x cmd=%#x cfg=%#x polls=%u ok=%u\n",
	    tag, target_cfg, cmd_rb, cfg_rb, polls, (unsigned)ok);
	return ok;
}

static bool
manet_clock_switch(volatile uint32_t *cc, volatile const uint32_t *gmu,
    volatile const uint32_t *smmu, volatile uint32_t *gcc_vote)
{
	uint32_t saved_pll[13];
	uint32_t saved_vote = 0, saved_gmu_cfg = 0, saved_hub_cfg = 0;
	unsigned pll_written = 0;
	bool pll_mode_touched = false, gcc_touched = false;
	bool hub_touched = false, gmu_touched = false;
	bool active_ok = false, hub_rest = true, gmu_rest = true;
	bool vote_ok = true, final_safe = false;
	unsigned pll_mismatch = 0;

	hakios_say("manet-gpu: clock rail policy=keep-bootloader rpmh_writes=0 reason=drv3-unreadable\n");
	if (!manet_clk_idle_initial(cc, gmu, smmu, gcc_vote)) {
		hakios_say("manet-gpu: clock skipped preconditions\n");
		return false;
	}
	for (unsigned i = 0; i < 13; i++) {
		saved_pll[i] = cc[manet_clk_pll_offsets[i] / 4];
		if (saved_pll[i] == 0xffffffffu) {
			hakios_say("manet-gpu: clock skipped bad pll read off=%#x\n",
			    manet_clk_pll_offsets[i]);
			return false;
		}
	}
	saved_vote = *gcc_vote;
	saved_gmu_cfg = cc[MANET_CLK_GMU_CFG / 4];
	saved_hub_cfg = cc[MANET_CLK_HUB_CFG / 4];
	hakios_say("manet-gpu: clock begin vote=%#x pll_mode=%#x gmu_cfg=%#x hub_cfg=%#x\n",
	    saved_vote, saved_pll[0], saved_gmu_cfg, saved_hub_cfg);

	/* 1. Program PLL1 520 MHz configuration registers and verify readback. */
	for (unsigned i = 0; i < 11; i++) {
		uint32_t off = manet_clk_pll_offsets[i + 2];
		uint32_t val = manet_clk_pll_520[i];
		if (!manet_clk_safe_base(cc, gmu, smmu)) {
			hakios_say("manet-gpu: clock aborted unsafe at pll off=%#x\n", off);
			goto restore;
		}
		pll_written = i + 1;
		manet_xo_write(cc + off / 4, 0xffffffffu, val);
		uint32_t rb = cc[off / 4];
		if (rb != val) {
			hakios_say("manet-gpu: clock pll mismatch off=%#x wrote=%#x read=%#x\n",
			    off, val, rb);
			goto restore;
		}
	}

	/* 2. Bring PLL1 out of reset into RUN and wait for LOCK_DET (bit 31). */
	if (!manet_clk_safe_base(cc, gmu, smmu)) {
		hakios_say("manet-gpu: clock aborted unsafe before pll lock\n");
		goto restore;
	}
	pll_mode_touched = true;
	manet_xo_write(cc + MANET_CLK_PLL_MODE / 4, 4u, 4u);
	manet_xo_write(cc + MANET_CLK_PLL_OPMODE / 4, 0xffffffffu, 1u);
	unsigned lock_polls = 0;
	bool locked = manet_clk_poll_clear(cc, gmu, smmu,
	    cc + MANET_CLK_PLL_MODE / 4, 0x80000000u, 0x80000000u, &lock_polls, true);
	uint32_t mode_rb = cc[MANET_CLK_PLL_MODE / 4];
	uint32_t op_rb = cc[MANET_CLK_PLL_OPMODE / 4];
	hakios_say("manet-gpu: clock pll1 locked=%u polls=%u mode=%#x opmode=%#x\n",
	    (unsigned)locked, lock_polls, mode_rb, op_rb);
	if (!locked || op_rb != 1u)
		goto restore;

	/* 3. Enable PLL1 output control and verify lock retained. */
	manet_xo_write(cc + MANET_CLK_PLL_MODE / 4, 1u, 1u);
	mode_rb = cc[MANET_CLK_PLL_MODE / 4];
	if ((mode_rb & 0x80000005u) != 0x80000005u || !manet_clk_safe_base(cc, gmu, smmu)) {
		hakios_say("manet-gpu: clock pll1 output invalid mode=%#x\n", mode_rb);
		goto restore;
	}

	/* 4. Assert GCC GPLL0 clock request vote (bit 15) for HUB 200 MHz. */
	gcc_touched = true;
	manet_xo_write(gcc_vote, MANET_CLK_GPLL0_BIT, MANET_CLK_GPLL0_BIT);
	uint32_t vote_rb = *gcc_vote;
	bool vote_set = (vote_rb & MANET_CLK_GPLL0_BIT) != 0 &&
	    ((vote_rb ^ saved_vote) & ~MANET_CLK_GPLL0_BIT) == 0;
	hakios_say("manet-gpu: clock gcc saved=%#x active=%#x ok=%u\n",
	    saved_vote, vote_rb, (unsigned)vote_set);
	if (!vote_set || !manet_clk_safe_base(cc, gmu, smmu))
		goto restore;

	/* 5. Switch HUB to 200 MHz (GPLL0/3), then GMU to 260 MHz (PLL1/2). */
	hub_touched = true;
	if (!manet_clk_set_root(cc, gmu, smmu, MANET_CLK_HUB_CMD, MANET_CLK_HUB_200, "hub-on", true))
		goto restore;
	gmu_touched = true;
	if (!manet_clk_set_root(cc, gmu, smmu, MANET_CLK_GMU_CMD, MANET_CLK_GMU_260, "gmu-on", true))
		goto restore;

	/* 6. Active hold window: sample AO counter and re-verify safety invariants. */
	uint32_t ao0 = gmu[0x16200 / 4];
	delay_for_interval(MANET_CLK_AO_US, NSEC_PER_USEC);
	uint32_t ao_delta = gmu[0x16200 / 4] - ao0;
	uint32_t act_pll = cc[MANET_CLK_PLL_MODE / 4];
	uint32_t act_gmu_cmd = cc[MANET_CLK_GMU_CMD / 4];
	uint32_t act_gmu_cfg = cc[MANET_CLK_GMU_CFG / 4];
	uint32_t act_hub_cmd = cc[MANET_CLK_HUB_CMD / 4];
	uint32_t act_hub_cfg = cc[MANET_CLK_HUB_CFG / 4];
	uint32_t act_vote = *gcc_vote;
	active_ok = manet_clk_safe_base(cc, gmu, smmu) &&
	    (act_pll & 0x80000005u) == 0x80000005u &&
	    act_gmu_cfg == MANET_CLK_GMU_260 && !(act_gmu_cmd & 1u) &&
	    act_hub_cfg == MANET_CLK_HUB_200 && !(act_hub_cmd & 1u) &&
	    (act_vote & MANET_CLK_GPLL0_BIT) != 0 &&
	    ao_delta > 0u;
	hakios_say("manet-gpu: clock active pll=%#x gmu_cfg=%#x gmu_cmd=%#x hub_cfg=%#x hub_cmd=%#x vote=%#x ao_delta=%u ok=%u\n",
	    act_pll, act_gmu_cfg, act_gmu_cmd, act_hub_cfg, act_hub_cmd,
	    act_vote, ao_delta, (unsigned)active_ok);

restore:
	/* Reverse dependency order: return GMU then HUB to XO before touching parents. */
	if (gmu_touched) {
		gmu_rest = manet_clk_set_root(cc, gmu, smmu,
		    MANET_CLK_GMU_CMD, saved_gmu_cfg, "gmu-off", false);
	}
	if (hub_touched) {
		hub_rest = manet_clk_set_root(cc, gmu, smmu,
		    MANET_CLK_HUB_CMD, saved_hub_cfg, "hub-off", false);
	}
	if (!gmu_rest || !hub_rest) {
		/* Never pull PLL1 or GPLL0 out from under a root that may still select it. */
		hakios_say("manet-gpu: clock end active_ok=%u gmu_rest=%u hub_rest=%u pll_mismatch=0 vote_ok=0 retained=1 safe=0\n",
		    (unsigned)active_ok, (unsigned)gmu_rest, (unsigned)hub_rest);
		return false;
	}

	/* Stop PLL1 and restore all modified PLL1 registers verbatim. */
	if (pll_mode_touched) {
		manet_xo_write(cc + MANET_CLK_PLL_MODE / 4, 1u, 0u);
		manet_xo_write(cc + MANET_CLK_PLL_OPMODE / 4, 0xffffffffu, 0u);
		manet_xo_write(cc + MANET_CLK_PLL_MODE / 4, 4u, 0u);
	}
	for (unsigned i = pll_written; i > 0; i--) {
		unsigned idx = i - 1;
		uint32_t off = manet_clk_pll_offsets[idx + 2];
		manet_xo_write(cc + off / 4, 0xffffffffu, saved_pll[idx + 2]);
	}
	if (pll_mode_touched) {
		manet_xo_write(cc + MANET_CLK_PLL_OPMODE / 4, 0xffffffffu, saved_pll[1]);
		manet_xo_write(cc + MANET_CLK_PLL_MODE / 4, 5u, saved_pll[0] & 5u);
		unsigned unlock_polls = 0;
		(void)manet_clk_poll_clear(cc, gmu, smmu,
		    cc + MANET_CLK_PLL_MODE / 4, 0x80000000u, 0u, &unlock_polls, false);
	}
	for (unsigned i = 0; i < 13; i++) {
		uint32_t rb = cc[manet_clk_pll_offsets[i] / 4];
		if (rb != saved_pll[i])
			pll_mismatch |= 1u << i;
	}

	if (gcc_touched) {
		manet_xo_write(gcc_vote, MANET_CLK_GPLL0_BIT, saved_vote & MANET_CLK_GPLL0_BIT);
		vote_ok = ((*gcc_vote ^ saved_vote) & MANET_CLK_GPLL0_BIT) == 0;
	}
	final_safe = manet_clk_safe_base(cc, gmu, smmu);
	hakios_say("manet-gpu: clock end active_ok=%u gmu_rest=%u hub_rest=%u pll_mismatch=%#x vote_ok=%u retained=0 safe=%u\n",
	    (unsigned)active_ok, (unsigned)gmu_rest, (unsigned)hub_rest,
	    pll_mismatch, (unsigned)vote_ok, (unsigned)final_safe);
	return active_ok && gmu_rest && hub_rest && !pll_mismatch && vote_ok && final_safe;
}

#ifndef MANET_CLOCK_HOST
static void
manet_clock_run(volatile uint32_t *cc, volatile const uint32_t *gmu,
    volatile const uint32_t *smmu)
{
	uint32_t req = 0;
	if (!PE_parse_boot_argn("manet_clk_test", &req, sizeof(req)) || req != 1)
		return;
	/* Map the single 16 KiB page covering GCC +0x52000 (phys 0x152000). */
	volatile uint32_t *gcc_page = (volatile uint32_t *)ml_io_map(0x150000, 0x4000);
	if (!gcc_page) {
		hakios_say("manet-gpu: clock skipped gcc map failed\n");
		manet_guard.stable = false;
		return;
	}
	if (!manet_clock_switch(cc, gmu, smmu, gcc_page + 0x2000 / 4))
		manet_guard.stable = false;
}
#endif

#endif /* MANET_CLOCK_H */
