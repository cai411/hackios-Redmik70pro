/* var52s: private, zeroed slot 7 only. No transport or device access. */
static bool
manet_hfi_valid(const volatile uint32_t *p)
{
	if (p[0] || p[1]!=210 || p[2]!=6 || p[3]!=12 || p[4]!=17 || p[5]!=17)
		return false;
	for (unsigned i=0;i<17;i++) {
		const volatile uint32_t *q=p+6+12*i;
		unsigned priority=(i>=7)+(i>=11)+(i>=14)+(i>=16);
		if (q[0]!=1 || q[1]!=0x60020350u+i*4096 ||
		    q[2]!=(priority<<8 | i) || q[3]!=1024) return false;
		for (unsigned j=4;j<12;j++) if (q[j]) return false;
	}
	/* Include alignment gap, rings and unused tail, through the mapped end. */
	for (unsigned j=210;j<0x12000/4;j++) if (p[j]) return false;
	return true;
}

static bool
manet_hfi_prepare(uint32_t *p, uint32_t va, unsigned units)
{
	if (!p || va!=0x60020000u || units!=18) return false;
	for (unsigned j=0;j<units*1024;j++) if (p[j]) return false;
	p[1]=6+12*17; p[2]=6; p[3]=12; p[4]=17; p[5]=17;
	for (unsigned i=0;i<17;i++) {
		uint32_t *q=p+6+12*i;
		unsigned priority=i<7?0:i<11?1:i<14?2:i<16?3:4;
		q[0]=1; q[1]=va+848+i*4096; q[2]=i|(priority<<8); q[3]=1024;
	}
	return manet_hfi_valid(p);
}
