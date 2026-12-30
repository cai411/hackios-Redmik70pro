/* var52b, only CX_GDSCR.SW_COLLAPSE is changed. */
static bool
manet_cx_ack(volatile uint32_t *cc, unsigned on)
{
	for (unsigned i = 0; i < 2000; ++i) {
		if ((cc[0x9168/4] >> 31) == on) {
			return true;
		}
		delay_for_interval(10, NSEC_PER_USEC);
	}
	return false;
}

static void
manet_cx_set(volatile uint32_t *cc, unsigned collapse)
{
	cc[0x9108/4] = (cc[0x9108/4] & ~1u) | collapse;
#if defined(__arm64__) || defined(__aarch64__)
	__asm__ volatile("dsb sy" ::: "memory");
#endif
}

static void
manet_cx_cycle(volatile uint32_t *cc)
{
	uint32_t mode = 0;
	if (!PE_parse_boot_argn("manet_cx", &mode, sizeof(mode)) || mode != 1) {
		return;
	}
	uint32_t initial = cc[0x9108/4];
	if (initial != 0x0022f801 || (cc[0x9168/4] >> 31) || !(cc[0x905c/4] & 1) ||
	    cc[0x931c/4] || cc[0x93f0/4]) {
		hakios_say("manet-gpu: CX skipped initial=%#x\n", initial);
		return;
	}
	hakios_say("manet-gpu: CX requesting power\n");
	manet_cx_set(cc, 0);
	delay_for_interval(2, NSEC_PER_USEC);
	bool on = manet_cx_ack(cc, 1);
	uint32_t active = cc[0x9108/4], hw = cc[0x9168/4];
#ifdef MANET_XO_TEST
	uint32_t xo = 0;
	if (on && PE_parse_boot_argn("manet_xo", &xo, sizeof(xo)) && xo == 1) {
		manet_xo_check(cc);
	}
#endif
	/* Always restore the request, including when the acknowledgement timed out. */
	manet_cx_set(cc, initial & 1);
#ifdef MANET_SAMPLE_TEST
	uint64_t off_start = mach_absolute_time();
#endif
	delay_for_interval(10, NSEC_PER_USEC);
	bool off = manet_cx_ack(cc, 0);
	uint32_t final = cc[0x9108/4];
	uint32_t final_hw = cc[0x9168/4];
#ifdef MANET_SAMPLE_TEST
#ifdef MANET_CX_AO_TEST
	manet_sample_pair("CX", &cc[0x9108/4], &cc[0x9168/4], off_start, NULL);
#else
	manet_sample_pair("CX", &cc[0x9108/4], &cc[0x9168/4], off_start);
#endif
#endif
	hakios_say("manet-gpu: CX on=%u active=%#x hw=%#x\n", (unsigned)on, active, hw);
	hakios_say("manet-gpu: CX off=%u final=%#x hw=%#x restored=%u\n",
	    (unsigned)off, final, final_hw, (unsigned)(off && final == initial));
}
