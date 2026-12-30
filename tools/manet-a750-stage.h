/* var52h: ordinary kernel RAM only. Slot 16 models the two TCM banks. */
#include "manet_gmu_file.h"

static uint32_t
manet_le32(const uint8_t *p)
{
	return p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16) | ((uint32_t)p[3]<<24);
}

static bool
manet_stage_gmu(vm_offset_t *mem, const uint8_t *src, size_t len)
{
	/* Match the four data headers independently of their stored addresses.
	 * No file field is ever used as a kernel pointer or a copy length. */
	static const struct { unsigned va, size, slot, off; } blocks[] = {
		{0,476,16,0}, {0x4000,77808,0,0},
		{0x10007f98,40,16,0x7f98}, {0x10007fdc,24,16,0x7fdc}
	};
	const uint8_t *payload[4];
	size_t pos = 0;
	unsigned checked = 0, padding = 0;
	if (len != 78588) return false;
	for (unsigned i=0; i<11; i++,pos+=16) {
		if (manet_le32(src+pos+4) || manet_le32(src+pos+8) != (i<9 ? 1u : 7u)) return false;
	}
	for (unsigned i=0; i<4; i++) {
		if (len-pos < 16 || manet_le32(src+pos) != blocks[i].va ||
		    manet_le32(src+pos+4) != blocks[i].size ||
		    manet_le32(src+pos+8) != 0xefbeaddeu || manet_le32(src+pos+12) != 0xefbeaddeu) return false;
		pos += 16;
		if (len-pos < blocks[i].size ||
		    blocks[i].off+blocks[i].size > manet_units[blocks[i].slot]*4096u) return false;
		payload[i] = src+pos;
		pos += blocks[i].size;
	}
	if (pos != len) return false;
	for (unsigned i=0; i<4; i++) {
		memcpy((void *)(mem[blocks[i].slot]+blocks[i].off), payload[i], blocks[i].size);
	}
#ifdef MANET_MAP_HOST
	manet_test_inject(mem);
#endif
	/* Check all payload and padding bytes including unused 16 KiB page tails. */
	for (unsigned slot=0; slot<=16; slot++) {
		if (slot>=8 && slot!=16) continue;
		volatile const uint8_t *dst = (volatile const uint8_t *)mem[slot];
		unsigned cursor = 0;
		for (unsigned i=0; i<4; i++) {
			if (blocks[i].slot != slot) continue;
			while (cursor < blocks[i].off) {
				if (dst[cursor++] != 0) return false;
				padding++;
			}
			for (unsigned k=0; k<blocks[i].size; k++) {
				if (dst[cursor++] != payload[i][k]) return false;
				checked++;
			}
		}
		while (cursor < round_page(manet_units[slot]*4096u)) {
			if (dst[cursor++] != 0) return false;
			padding++;
		}
	}
	hakios_say("manet-gpu: stage file=%u blocks=4 verified=%u padding=%u ram-only\n",
	    (unsigned)len, checked, padding);
	return checked == 78348 && padding == 577012;
}
