/* var52k: only the three payloads extracted from the pinned local image.
 * Keep the CM3 in reset. Test each range separately, instruction RAM last. */
#include "manet_gmu_tcm.h"
_Static_assert(sizeof(manet_gmu_file) == 540, "wrong TCM payload length");

static uint32_t
manet_block_value(unsigned pos)
{
	const uint8_t *p = manet_gmu_file + pos;
	return p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16) | ((uint32_t)p[3]<<24);
}

static void
manet_block_store(volatile uint32_t *p, uint32_t value)
{
#ifdef MANET_TCM_HOST
	manet_mock_store(p, value);
#else
	*p = value;
	__asm__ volatile("dsb sy" ::: "memory");
#endif
}

static void
manet_block_test(volatile uint32_t *gmu, volatile const uint32_t *saved)
{
	static const struct { unsigned off, src, words; } plan[] = {
		{0x7f98, 476, 10}, {0x7fdc, 516, 6}, {0, 0, 119}
	};
	volatile uint32_t *ram = gmu + 0x5000/4;
#ifdef MANET_TCM_TOGETHER
	/* var52l: keep all ranges populated for one complete comparison. */
	unsigned used[3]={0}, written=0, matched=0, unchanged=0, reset=1;
	unsigned restored=0, retries=0, checked=0, diff=0;
	for (unsigned i=0; i<3; ++i) {
		for (unsigned j=plan[i].words; j; --j) {
			unsigned k=plan[i].off/4+j-1;
			uint32_t value=manet_block_value(plan[i].src+4*(j-1));
			if (ram[k]!=saved[k]) goto restore;
			if (gmu[0x16000/4]!=1) { reset=0; goto report; }
			manet_block_store(&ram[k],value);
			used[i]++;
			written++;
			if (ram[k]!=value) goto restore;
		}
	}
	for (unsigned k=0; k<8192; ++k) {
		if (!(k&63) && gmu[0x16000/4]!=1) { reset=0; goto report; }
		unsigned i=0;
		while (i<3 && k-plan[i].off/4>=plan[i].words) ++i;
		if (i<3) {
			matched+=ram[k]==manet_block_value(plan[i].src+4*k-plan[i].off);
		} else {
			unchanged+=ram[k]==saved[k];
		}
	}
restore:
	/* Reverse every attempted store, including a failed readback. */
	for (unsigned n=3; n; --n) {
		unsigned i=n-1;
		for (unsigned j=plan[i].words-used[i]; j<plan[i].words; ++j) {
			unsigned k=plan[i].off/4+j;
			for (unsigned attempt=0; attempt<2; ++attempt) {
				if (gmu[0x16000/4]!=1) { reset=0; goto report; }
				retries+=attempt;
				manet_block_store(&ram[k],saved[k]);
				if (ram[k]==saved[k]) { restored++; break; }
			}
		}
	}
	for (; checked<8192; ++checked) {
		if (!(checked&63) && gmu[0x16000/4]!=1) { reset=0; goto report; }
		diff+=ram[checked]!=saved[checked];
	}
	reset=gmu[0x16000/4]==1;
report:
	hakios_say("manet-gpu: together written=%u matched=%u unchanged=%u restored=%u retries=%u checked=%u diff=%u reset=%u\n",
	    written,matched,unchanged,restored,retries,checked,diff,reset);
#else
	for (unsigned i=0; i<3; ++i) {
		unsigned base=plan[i].off/4, count=plan[i].words, src=plan[i].src;
		unsigned written=0, matched=0, restored=0, retries=0, checked=0, diff=0;
		unsigned reset=1;
		hakios_say("manet-gpu: block begin=%u words=%u\n", i, count);
		/* Descending order keeps the vector words modified for the shortest time. */
		for (unsigned j=count; j; --j) {
			unsigned k=base+j-1;
			if (ram[k]!=saved[k] || gmu[0x16000/4]!=1) break;
			uint32_t value=manet_block_value(src+4*(j-1));
			manet_block_store(&ram[k],value);
			written++;
			if (ram[k]!=value) break;
		}
		/* Read the whole populated range a second time to detect aliasing. */
		for (unsigned j=count-written; j<count; ++j) {
			if (gmu[0x16000/4]!=1) { reset=0; break; }
			matched += ram[base+j]==manet_block_value(src+4*j);
		}
		/* Include the last attempted word even if its readback failed. */
		for (unsigned j=count-written; j<count; ++j) {
			unsigned k=base+j;
			for (unsigned attempt=0; attempt<2; ++attempt) {
				if (gmu[0x16000/4]!=1) { reset=0; break; }
				retries+=attempt;
				manet_block_store(&ram[k],saved[k]);
				if (ram[k]==saved[k]) { restored++; break; }
			}
		}
		for (; checked<8192; ++checked) {
			if (!(checked&63) && gmu[0x16000/4]!=1) { reset=0; break; }
			diff+=ram[checked]!=saved[checked];
		}
		reset &= gmu[0x16000/4]==1;
		hakios_say("manet-gpu: block n=%u written=%u matched=%u restored=%u retries=%u checked=%u diff=%u reset=%u\n",
		    i,written,matched,restored,retries,checked,diff,reset);
		if (!reset || written!=count || matched!=count || restored!=count || checked!=8192 || diff) return;
	}
#endif
}
