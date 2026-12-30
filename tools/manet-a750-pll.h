/* var52y. GPUCC relative offsets. Access only under the existing CX/XO vote. */
static const uint32_t manet_pll_offsets[]={
	0x1000,0x1004,0x1010,0x1014,0x1018,0x101c,0x1020,0x1024,
	0x1028,0x102c,0x1030,0x1034,0x1038,0x9318,0x931c,0x93ec,0x93f0,0x942c
};
enum { MANET_PLL_COUNT=sizeof(manet_pll_offsets)/sizeof(manet_pll_offsets[0]) };
static bool
manet_pll_snapshot(volatile const uint32_t *cc, volatile const uint32_t *gmu,
    volatile const uint32_t *smmu, uint32_t *first, unsigned pass)
{
	if (gmu[0x16000/4]!=1 || smmu[0x48/4] || (cc[0x9108/4]&3) ||
	    !(cc[0x9168/4]>>31) || !(cc[0x905c/4]&1) ||
	    cc[0x931c/4] || cc[0x93f0/4]) return false;
	uint32_t values[MANET_PLL_COUNT];
	unsigned changed=0;
	hakios_say("manet-gpu: pll begin pass=%u\n",pass);
	for (unsigned i=0;i<MANET_PLL_COUNT;i++) {
		uint32_t off=manet_pll_offsets[i];
		if ((off&3) || off>=0x9800 || gmu[0x16000/4]!=1) return false;
		uint32_t v=cc[off/4];
		if (v==0xffffffffu) return false;
		values[i]=v;
		if (!pass) first[i]=v;
		else changed+=first[i]!=v;
	}
	for (unsigned i=0;i<MANET_PLL_COUNT;i++)
		hakios_say("manet-gpu: pll pass=%u off=%#x value=%#x\n",
		    pass,manet_pll_offsets[i],values[i]);
	if (gmu[0x16000/4]!=1 || smmu[0x48/4]) return false;
	hakios_say("manet-gpu: pll end pass=%u changed=%u writes=0\n",pass,changed);
	return !changed;
}
