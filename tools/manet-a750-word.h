/* var52j, only while CM3 is held in reset. Use gaps in the var52f layout,
 * never the vector table or the firmware version words. */
static void
manet_word_store(volatile uint32_t *p, uint32_t value)
{
#ifdef MANET_TCM_HOST
	manet_mock_store(p, value);
#else
	*p = value;
	__asm__ volatile("dsb sy" ::: "memory");
#endif
}

static void
manet_word_test(volatile uint32_t *gmu, volatile const uint32_t *saved)
{
	volatile uint32_t *ram = gmu+0x5000/4;
	for (unsigned bank = 0; bank < 2; ++bank) {
		unsigned index = bank ? 4096+0x2ffc/4 : 0x1fc/4;
		unsigned peer = index ^ 4096;
		uint32_t original = saved[index];
		uint32_t pattern = original ^ (bank ? 0x5aa55aa5u : 0xa55aa55au);
		unsigned checked = 0, differences = 0, restored = 0, tries = 0;
		if (ram[index] != original || ram[peer] != saved[peer] || gmu[0x16000/4] != 1) {
			hakios_say("manet-gpu: word skipped bank=%u\n", bank);
			return;
		}
		/* No logging or waiting between test and restoration. Restore even on
		 * bad readback, provided the processor has not left reset. */
		manet_word_store(&ram[index], pattern);
		unsigned match = ram[index] == pattern;
		unsigned independent = ram[peer] == saved[peer];
		while (tries < 2 && gmu[0x16000/4] == 1) {
			++tries;
			manet_word_store(&ram[index], original);
			if (ram[index] == original) {
				restored = 1;
				break;
			}
		}
		for (; checked < 8192; ++checked) {
			if (!(checked & 63) && gmu[0x16000/4] != 1) break;
			differences += ram[checked] != saved[checked];
		}
		unsigned reset = gmu[0x16000/4] == 1;
		hakios_say("manet-gpu: word bank=%u match=%u peer=%u restored=%u tries=%u checked=%u diff=%u reset=%u\n",
		    bank, match, independent, restored, tries, checked, differences, reset);
		if (!match || !independent || !restored || checked != 8192 || differences || !reset) return;
	}
}
