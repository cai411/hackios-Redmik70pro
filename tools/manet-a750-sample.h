/* var52d/e. Read the same two registers at increasing intervals.
 * Store observations before printing so the console cannot stretch a sample gap. */
static void
manet_sample_pair(const char *name, const volatile uint32_t *first,
    const volatile uint32_t *second, uint64_t start
#ifdef MANET_CX_AO_TEST
    , const volatile uint32_t *ao
#endif
    )
{
	static const uint32_t gaps[] = {0, 10, 40, 50, 150, 250, 500, 1000, 3000, 5000, 10000};
	struct { uint32_t us, a, b; } samples[sizeof(gaps)/sizeof(*gaps)];
#ifdef MANET_CX_AO_TEST
	uint64_t ticks[sizeof(gaps)/sizeof(*gaps)] = {0};
#endif
	for (unsigned i = 0; i < sizeof(gaps)/sizeof(*gaps); i++) {
		if (gaps[i]) delay_for_interval(gaps[i], NSEC_PER_USEC);
		samples[i].a = *first;
		samples[i].b = *second;
#ifdef MANET_CX_AO_TEST
		if (ao) {
			uint32_t hi = ao[1];
			uint32_t lo = ao[0];
			uint32_t next = ao[1];
			if (hi != next) lo = ao[0];
			ticks[i] = ((uint64_t)next << 32) | lo;
		}
#endif
		uint64_t ns;
		absolutetime_to_nanoseconds(mach_absolute_time() - start, &ns);
		samples[i].us = (uint32_t)(ns / 1000);
	}
	for (unsigned i = 0; i < sizeof(gaps)/sizeof(*gaps); i++) {
		hakios_say("manet-gpu: %s sample=%u us=%u a=%#x b=%#x\n", name, i,
		    samples[i].us, samples[i].a, samples[i].b);
#ifdef MANET_CX_AO_TEST
		if (ao) hakios_say("manet-gpu: AO sample=%u us=%u ticks=%llu\n",
		    i, samples[i].us, (unsigned long long)ticks[i]);
#endif
	}
}
