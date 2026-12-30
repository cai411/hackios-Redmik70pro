/* Single-command DRV v3 access to idle active slots described by the board.
 * The caller serializes this with the other APPS RPMh clients.
 */
#ifndef HAKIOS_RPMH_ACTIVE_V3_H
#define HAKIOS_RPMH_ACTIVE_V3_H

enum rpmh_active_result {
	RPMH_ACTIVE_OK,
	RPMH_ACTIVE_BUSY,
	RPMH_ACTIVE_TIMEOUT,
	RPMH_ACTIVE_INCOMPLETE,
};

/* IRQ registers describe the whole bank. Only the command registers stride. */
#define RPMH_V3_TCS_STRIDE 672u

static inline enum rpmh_active_result
rpmh_active_v3_command(vm_offset_t bank, unsigned slot, uint32_t address, uint32_t *value, bool write)
{
	const struct hakios_rpmh_layout layout = RPMH_LAYOUT_V3;
	vm_offset_t tcs = bank + RPMH_V3_TCS_STRIDE * slot;
	uint32_t mask = 1u << slot;
	uint32_t control = rd(tcs + layout.control);
	uint32_t irq_enable = rd(bank + TCS_IRQ_ENABLE);
	uint32_t msgid, addr, data, wait, status;

	/*
	 * Never take over a programmed slot or consume a pending completion.
	 * The boot firmware leaves an unused ACTIVE TCS with ENABLE set and
	 * TRIGGER clear (manet DRV2 slots 1 and 2: status=1, control=0x10000,
	 * cmd_enable=0, IRQ status=0).  Linux's __tcs_set_trigger() accepts
	 * that idle hardware state: clear TRIGGER and ENABLE before reuse.
	 * Slot 0 instead still has commands=1 and TRIGGER set; leave it alone.
	 */
	if (!rd(tcs + layout.status) || rd(tcs + layout.cmd_enable) ||
	    (control & TCS_CONTROL_TRIGGER) ||
	    (rd(bank + TCS_IRQ_STATUS) & mask)) {
		return RPMH_ACTIVE_BUSY;
	}
	msgid = rd(tcs + layout.msgid);
	addr = rd(tcs + layout.msgid + 4);
	data = rd(tcs + layout.msgid + 8);
	wait = rd(tcs + layout.wait);

	/* Linux __tcs_set_trigger(): clear TRIGGER first, then ENABLE. */
	wr(tcs + layout.control, control & ~TCS_CONTROL_TRIGGER);
	wr(tcs + layout.control, control & ~(TCS_CONTROL_TRIGGER | TCS_CONTROL_ENABLE));
	wr(tcs + layout.msgid, 8 | MSGID_RESPONSE | (write ? 1u << 16 : 0));
	wr(tcs + layout.msgid + 4, address);
	if (write) {
		wr(tcs + layout.msgid + 8, *value);
	}
	wr(tcs + layout.wait, 1);
	wr(tcs + layout.cmd_enable, 1);
	wr(bank + TCS_IRQ_ENABLE, irq_enable | mask);
	wr(tcs + layout.control, TCS_CONTROL_ENABLE);
	wr(tcs + layout.control, TCS_CONTROL_ENABLE | TCS_CONTROL_TRIGGER);

	for (unsigned tries = 0; ; tries++) {
		if ((rd(bank + TCS_IRQ_STATUS) & mask) && rd(tcs + layout.status)) {
			break;
		}
		if (tries == RPMH_TRIES) {
			/* A late command may still be in flight. Leave it to reset. */
			return RPMH_ACTIVE_TIMEOUT;
		}
		sleep_us(100);
	}
	status = rd(tcs + layout.msgid + 12);
	if (!write) {
		*value = rd(tcs + layout.msgid + 16);
	}
	/* Completion cleanup uses the same ordered TRIGGER then ENABLE clear. */
	wr(tcs + layout.control, control & ~TCS_CONTROL_TRIGGER);
	wr(tcs + layout.control, control & ~(TCS_CONTROL_TRIGGER | TCS_CONTROL_ENABLE));
	wr(tcs + layout.cmd_enable, 0);
	wr(tcs + layout.wait, wait);
	wr(tcs + layout.msgid, msgid);
	wr(tcs + layout.msgid + 4, addr);
	if (write) {
		wr(tcs + layout.msgid + 8, data);
	}
	wr(bank + TCS_IRQ_CLEAR, mask);
	wr(bank + TCS_IRQ_ENABLE, irq_enable);
	return (status & (1u << 16)) ? RPMH_ACTIVE_OK : RPMH_ACTIVE_INCOMPLETE;
}

#endif
