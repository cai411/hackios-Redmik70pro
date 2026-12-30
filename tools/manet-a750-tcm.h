/* var52i. Read-only TCM windows; retain the snapshot only during the comparison. */
#ifndef MANET_TCM_HOST
#include <mach/vm_param.h>
#include <vm/vm_kern.h>
#include <vm/vm_kern_xnu.h>
#endif

#ifdef MANET_TCM_BLOCKS
#include "manet_a750_blocks.h"
static void
manet_tcm_snapshot(volatile uint32_t *gmu)
#elif defined(MANET_TCM_WORD)
#include "manet_a750_word.h"
static void
manet_tcm_snapshot(volatile uint32_t *gmu)
#else
static void
manet_tcm_snapshot(volatile const uint32_t *gmu)
#endif
{
	uint32_t requested = 0;
#ifdef MANET_TCM_TOGETHER
	if (!PE_parse_boot_argn("manet_tcm_all", &requested, sizeof(requested)) || requested != 1) return;
#elif defined(MANET_TCM_BLOCKS)
	if (!PE_parse_boot_argn("manet_tcm_blocks", &requested, sizeof(requested)) || requested != 1) return;
#elif defined(MANET_TCM_WORD)
	if (!PE_parse_boot_argn("manet_tcm_word", &requested, sizeof(requested)) || requested != 1) return;
#else
	if (!PE_parse_boot_argn("manet_tcm_ro", &requested, sizeof(requested)) || requested != 1) return;
#endif
	if (gmu[0x16000/4] != 1) {
		hakios_say("manet-gpu: TCM skipped reset\n");
		return;
	}
	vm_offset_t storage = 0;
	if (kmem_alloc(kernel_map, &storage, 0x8000, KMA_KOBJECT | KMA_ZERO | KMA_DATA,
	    VM_KERN_MEMORY_IOKIT) != KERN_SUCCESS) {
		hakios_say("manet-gpu: TCM allocation failed\n");
		return;
	}
	volatile uint32_t *copy = (volatile uint32_t *)storage;
	unsigned zeros[2] = {0}, ones[2] = {0}, diff[2] = {0}, read = 0, compared = 0;
	const char *status = "reset-changed";
	for (unsigned pass=0; pass<2; pass++) {
		if (pass) delay_for_interval(1000, NSEC_PER_USEC);
		for (unsigned bank=0; bank<2; bank++) {
			hakios_say("manet-gpu: TCM pass=%u bank=%u\n", pass, bank);
			for (unsigned i=0; i<4096; ++i) {
				if (!(i & 63) && gmu[0x16000/4] != 1) goto done;
				unsigned index = bank*4096+i;
				uint32_t value = gmu[0x5000/4+index];
				if (!pass) {
					copy[index] = value;
					zeros[bank] += value == 0;
					ones[bank] += value == 0xffffffffu;
					read++;
				} else {
					diff[bank] += value != copy[index];
					compared++;
				}
			}
		}
	}
	if (gmu[0x16000/4] != 1) goto done;
	status = (diff[0] || diff[1]) ? "changed" : "stable";
#ifdef MANET_TCM_BLOCKS
	if (!diff[0] && !diff[1] && !zeros[0] && !zeros[1] && !ones[0] && !ones[1]) {
		manet_block_test(gmu, copy);
	} else {
		hakios_say("manet-gpu: block skipped baseline\n");
	}
#elif defined(MANET_TCM_WORD)
	if (!diff[0] && !diff[1] && !zeros[0] && !zeros[1] && !ones[0] && !ones[1]) {
		manet_word_test(gmu, copy);
	} else {
		hakios_say("manet-gpu: word skipped baseline\n");
	}
#endif
done:
	for (unsigned i=0; i<8192; i++) copy[i] = 0;
	kmem_free(kernel_map, storage, 0x8000);
	hakios_say("manet-gpu: TCM status=%s read=%u compared=%u freed=1\n", status, read, compared);
	for (unsigned i=0; i<2; ++i) {
		hakios_say("manet-gpu: TCM bank=%u zero=%u ones=%u diff=%u\n", i, zeros[i], ones[i], diff[i]);
	}
}
