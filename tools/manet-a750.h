/* manet SM8650, chip 0x43051401. Ranges: dump/manet.dts. Clock offsets:
 * giulia_adreno.c stages 1-2 in the local HackiOS-Ace5-lab reference.
 * Never use the A660 clock or firmware sequence on this board. */
#include "kernel.h"

struct manet_clock_reg {
	uint32_t offset;
	const char *name;
};

static bool
manet_clock_snapshot(uint32_t phys, uint32_t length, const struct manet_clock_reg *regs, unsigned count)
{
	vm_offset_t base = ml_io_map(phys, length);
	if (!base) {
		hakios_say("manet-gpu: cannot map %#x\n", phys);
		return false;
	}
	for (unsigned i = 0; i < count; i++) {
		uint32_t off = regs[i].offset;
		if ((off & 3) || length < 4 || off > length - 4) {
			return false;
		}
		hakios_say("manet-gpu: reading %s at %#x\n", regs[i].name, phys + off);
		uint32_t value = *(volatile const uint32_t *)(base + off);
		hakios_say("manet-gpu: %s=%#x\n", regs[i].name, value);
	}
	return true;
}

static void
manet_a750_init(void)
{
	static const struct manet_clock_reg gcc[] = {
		{0x71004, "GPU_CFG_AHB_CBCR"}, {0x71010, "GPU_MEMNOC_GFX_CBCR"},
		{0x71018, "GPU_SNOC_DVM_GFX_CBCR"}, {0x52000, "PLL_ENA_VOTE"},
	};
	static const struct manet_clock_reg cc[] = {
		{0x9108, "CX_GDSCR"}, {0x9168, "CX_GDSC_HW_CTRL"}, {0x905c, "GX_GDSCR"},
		{0x911c, "AHB_CBCR"}, {0x913c, "CX_GMU_CBCR"}, {0x9144, "CXO_CBCR"},
		{0x93e8, "HUB_AON_CBCR"}, {0x9148, "HUB_CX_INT_CBCR"},
		{0x9318, "GMU_CMD_RCGR"}, {0x931c, "GMU_CFG_RCGR"},
		{0x93ec, "HUB_CMD_RCGR"}, {0x93f0, "HUB_CFG_RCGR"}, {0x942c, "HUB_DIV"},
	};
	uint32_t stage = 0, seconds = 0;
	if (!PE_parse_boot_argn("manet_gpu", &stage, sizeof(stage)) || stage < 1 || stage > 2 ||
	    strcmp(hakios_board()->name, "manet") ||
	    !PE_parse_boot_argn("loader_return_after", &seconds, sizeof(seconds)) ||
	    !seconds || seconds > 120) {
		return;
	}
	if (!manet_clock_snapshot(0x100000, 0x80000, gcc, sizeof(gcc)/sizeof(*gcc))) {
		return;
	}
	hakios_say("manet-gpu: GCC complete\n");
	if (stage == 2 && manet_clock_snapshot(0x3d90000, 0x9800, cc, sizeof(cc)/sizeof(*cc))) {
		hakios_say("manet-gpu: GPUCC complete\n");
	}
}
