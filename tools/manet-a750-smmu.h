#ifdef MANET_GUARD_TEST
#include "manet-a750-guard.h"
#define MANET_GLOBAL(s) manet_poll_fault(&(s)[0x48/4],false)
#define MANET_BANK(cb) manet_poll_fault(&(cb)[0x58/4],true)
#else
#define MANET_GLOBAL(s) ((s)[0x48/4])
#define MANET_BANK(cb) ((cb)[0x58/4])
#endif
#ifdef MANET_CB2_RO
#ifdef MANET_CB2_FIELDS
/* Presence only. Bit groups describe the proposed 4 KiB / 36-bit model,
 * not the meaning of a disabled bank's possibly uninitialized fields. */
static unsigned
manet_ttbr_groups(uint32_t lo, uint32_t hi)
{
	return ((lo&0xfff)!=0) | (((lo>>12)!=0 || (hi&15)!=0)<<1) |
	    (((hi&0xfff0)!=0)<<2) | (((hi>>16)!=0)<<3);
}
#endif
#ifdef MANET_CB2_SIMPLE
/* Keep MMIO loads separate from pointer updates on this RAM boot path. */
static __attribute__((noinline)) uint32_t
manet_stream_read(volatile const uint32_t *p)
{
	return *p;
}
#endif
/* IDR1=0x40000016: 4 KiB stride, CB base +0x20000. Map one aligned
 * XNU page and only read CB2. Never publish translation addresses. */
static void
manet_cb2_check(volatile const uint32_t *s, volatile const uint32_t *gmu)
{
	uint32_t requested=0;
	if (!PE_parse_boot_argn("manet_cb2_ro",&requested,sizeof(requested)) || requested!=1) return;
	hakios_say("manet-gpu: CB2 begin read-only\n");
	volatile const uint32_t *base=(volatile const uint32_t *)ml_io_map(0x3dc0000,0x4000);
	if (!base) { hakios_say("manet-gpu: CB2 stopped mapping\n"); return; }
	volatile const uint32_t *cb=base+0x2000/4;
	uint32_t first[8]={0}, changed=0;
	for (unsigned pass=0; pass<2; ++pass) {
		if (gmu[0x16000/4]!=1 || MANET_GLOBAL(s) || s[0]!=0x290406) goto unstable;
		for (unsigned i=0;i<24;i++)
#ifdef MANET_CB2_SIMPLE
			if ((manet_stream_read(s+0x800/4+i)>>31) ||
			    manet_stream_read(s+0xc00/4+i)!=0x20000) goto unstable;
		hakios_say("manet-gpu: checkpoint pass=%u streams=24\n",pass);
#else
			if ((s[0x800/4+i]>>31) || s[0xc00/4+i]!=0x20000) goto unstable;
#endif
		uint32_t control=cb[0];
		if (control&1) { hakios_say("manet-gpu: CB2 stopped enabled\n"); return; }
		uint32_t fsr=MANET_BANK(cb);
		if (fsr || MANET_GLOBAL(s)) { hakios_say("manet-gpu: CB2 stopped fault\n"); return; }
		uint32_t sample[]={control,fsr,s[0x1008/4],s[0x1808/4],
		    cb[0x20/4],cb[0x24/4],cb[0x28/4],cb[0x2c/4]};
		for (unsigned j=0;j<8;j++) {
			if (!pass) first[j]=sample[j];
			else changed+=first[j]!=sample[j];
		}
		if (cb[0]!=control || MANET_BANK(cb) || MANET_GLOBAL(s) || gmu[0x16000/4]!=1) goto unstable;
#ifdef MANET_GUARD_TEST
		manet_guard.passes++;
#endif
#ifdef MANET_CB2_SIMPLE
		hakios_say("manet-gpu: checkpoint pass=%u context=1\n",pass);
#ifdef MANET_GBIF_RO
		if (!pass) {
			/* GPU +0xf114/0xf118, within one 16 KiB device page.
			 * Observe only. A static ACK cannot prove transaction drain. */
			volatile const uint32_t *page=(volatile const uint32_t *)ml_io_map(0x3d0c000,0x4000);
			if (!page || gmu[0x16000/4]!=1) {
				hakios_say("manet-gpu: GBIF stopped mapping or reset\n");
				return;
			}
			hakios_say("manet-gpu: GBIF begin read-only\n");
			uint32_t h0=manet_stream_read(page+0x3114/4);
			uint32_t a0=manet_stream_read(page+0x3118/4);
			if (gmu[0x16000/4]!=1 || cb[0]!=control) return;
			uint32_t h1=manet_stream_read(page+0x3114/4);
			uint32_t a1=manet_stream_read(page+0x3118/4);
			hakios_say("manet-gpu: GBIF halt=%#x ack=%#x halt2=%#x ack2=%#x writes=0\n",
			    h0,a0,h1,a1);
			if (h0!=h1 || a0!=a1 || h0==0xffffffffu || a0==0xffffffffu) return;
#ifdef MANET_GBIF_TIMED
			static const unsigned gaps[]={0,10,40,50,150,250,500,1000,3000,5000,10000};
			struct { uint32_t halt,ack,ticks; } trace[11];
			uint32_t start=gmu[0x16200/4];
			bool same=true;
			for (unsigned k=0;k<11;k++) {
				if (gaps[k]) delay_for_interval(gaps[k],NSEC_PER_USEC);
				if (gmu[0x16000/4]!=1 || cb[0]!=control || cb[0x58/4] || s[0x48/4]) {
					hakios_say("manet-gpu: bus aborted sample=%u\n",k);
					return;
				}
				trace[k].halt=manet_stream_read(page+0x3114/4);
				trace[k].ack=manet_stream_read(page+0x3118/4);
				trace[k].ticks=gmu[0x16200/4]-start;
				if (trace[k].halt==0xffffffffu || trace[k].ack==0xffffffffu) return;
				if (trace[k].halt!=h0 || trace[k].ack!=a0) same=false;
			}
			for (unsigned k=0;k<11;k++)
				hakios_say("manet-gpu: bus sample=%u ticks=%u halt=%#x ack=%#x\n",
				    k,trace[k].ticks,trace[k].halt,trace[k].ack);
			if (!same) return;
#endif
		}
#endif
#endif
	}
#ifdef MANET_CB2_FIELDS
	if (!changed) {
#ifdef MANET_GUARD_TEST
		manet_guard.stable=true;
#endif
		hakios_say("manet-gpu: fields type=%u va64=%u ttbr0_groups=%u ttbr1_groups=%u\n",
		    (first[2]>>16)&3,first[3]&1,manet_ttbr_groups(first[4],first[5]),
		    manet_ttbr_groups(first[6],first[7]));
	}
#endif
	hakios_say("manet-gpu: CB2 control=%#x cbar=%#x cba2r=%#x roots_zero=%u changed=%u fsr=0 global=0 reset=1\n",
	    first[0],first[2],first[3],(unsigned)!(first[4]|first[5]|first[6]|first[7]),changed);
	return;
unstable:
	hakios_say("manet-gpu: CB2 stopped state\n");
}
#endif

/* var52m. Global registers only, within the existing 16 KiB mapping.
 * manet.dts: GMU stream ID 5, mask 0. A stream slot is not a SID. */
static void
manet_smmu_probe(volatile const uint32_t *s, volatile const uint32_t *gmu,
    uint32_t id0, uint32_t id1)
{
	if (id0!=0x4c017e18 || id1!=0x40000016 || gmu[0x16000/4]!=1) {
		hakios_say("manet-gpu: SMMU skipped initial state\n");
		return;
	}
	hakios_say("manet-gpu: reading SMMU global registers\n");
	uint32_t id2=s[0x28/4], ctrl=s[0], fault=MANET_GLOBAL(s);
	hakios_say("manet-gpu: SMMU IDR2=%#x SCR0=%#x GFSR=%#x\n",id2,ctrl,fault);
	if (id2!=0x5511 || fault || gmu[0x16000/4]!=1) {
		hakios_say("manet-gpu: SMMU skipped streams\n");
		return;
	}
	uint32_t smr[24], route[24];
	unsigned valid=0, hits=0, changed=0;
	for (unsigned i=0; i<24; i++) {
		smr[i]=s[0x800/4+i];
		route[i]=s[0xc00/4+i];
		if (smr[i]>>31) {
			valid++;
			if (!((smr[i]^5u) & ~(smr[i]>>16) & 0x7fff)) hits++;
		}
	}
	for (unsigned i=0; i<24; i++) {
		uint32_t a=s[0x800/4+i], b=s[0xc00/4+i];
		changed+=a!=smr[i] || b!=route[i];
	}
	uint32_t end=MANET_GLOBAL(s), reset=gmu[0x16000/4];
	for (unsigned i=0; i<24; i++)
		hakios_say("manet-gpu: SMMU slot=%u smr=%#x s2cr=%#x\n",i,smr[i],route[i]);
	hakios_say("manet-gpu: SMMU valid=%u sid5=%u changed=%u endfault=%#x reset=%u\n",
	    valid,hits,changed,end,reset);
#ifdef MANET_CB2_RO
	if (!valid && !changed && !end && reset==1 && ctrl==0x290406)
		manet_cb2_check(s,gmu);
	else hakios_say("manet-gpu: CB2 stopped preconditions\n");
#endif
}
