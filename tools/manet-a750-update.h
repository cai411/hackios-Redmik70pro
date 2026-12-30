/* var52z: re-latch only an existing XO configuration. No parent, divider,
 * supply, PLL or frequency writes. A clear first read is not an observed edge. */
#ifndef MANET_UPDATE_HOST
#include "cmd_db.h"
static void
manet_rail_tables(void)
{
	const struct hakios_board *board=hakios_board();
	const unsigned size=board->rpmh.cmd_db_size;
	if (board->rpmh.cmd_db!=0x81c60000 || size!=0x20000) return;
	const struct cmd_db_header *db=(const struct cmd_db_header *)
	    ml_io_map_wcomb(board->rpmh.cmd_db,size);
	if (!hakios_cmd_db_valid(db)) return;
	static const char *const names[]={"cx.lvl","mx.lvl","mxc.lvl"};
	for (unsigned i=0;i<3;i++) {
		const struct cmd_db_entry *e=hakios_cmd_db_find(db,size,names[i],CMD_DB_ARC,NULL);
		if (!e || !e->address || !e->length || e->length>32 || (e->length&1)) continue;
		uint16_t levels[16];
		unsigned count=0;
		if (hakios_cmd_db_levels(db,size,names[i],levels,16,&count)!=e->address || !count)
			continue;
		hakios_say("manet-gpu: rail name=%s addr=%#x count=%u\n",names[i],e->address,count);
		for (unsigned j=0;j<count;j++)
			hakios_say("manet-gpu: level name=%s index=%u value=%u\n",
			    names[i],j,(unsigned)levels[j]);
	}
}
#endif

static bool
manet_update_safe(volatile const uint32_t *cc, volatile const uint32_t *gmu,
    volatile const uint32_t *smmu)
{
	return gmu[0x16000/4]==1 && !smmu[0x48/4] &&
	    !(cc[0x9108/4]&3) && (cc[0x9168/4]>>31) && (cc[0x905c/4]&1) &&
	    cc[0x1000/4]==0x100 && !cc[0x1004/4] && !(cc[0x1018/4]&(1u<<25)) &&
	    cc[0x9318/4]==2 && !cc[0x931c/4] && cc[0x93ec/4]==2 && !cc[0x93f0/4] &&
	    cc[0x942c/4]==1;
}

static bool
manet_update_xo(volatile uint32_t *cc, volatile const uint32_t *gmu,
    volatile const uint32_t *smmu)
{
	static const unsigned cmd[]={0x93ec,0x9318};
	for (unsigned i=0;i<2;i++) {
		hakios_say("manet-gpu: update begin off=%#x\n",cmd[i]);
		if (!manet_update_safe(cc,gmu,smmu)) return false;
		volatile uint32_t *reg=cc+cmd[i]/4;
		manet_xo_write(reg,1,1);
		uint32_t v=*reg;
		unsigned polls=0;
		while ((v&1) && polls<500) {
			delay_for_interval(1,NSEC_PER_USEC);
			polls++;
			v=*reg;
		}
		bool restored=v==2 && manet_update_safe(cc,gmu,smmu);
		hakios_say("manet-gpu: update off=%#x polls=%u final=%#x unchanged=%u\n",
		    cmd[i],polls,v,(unsigned)restored);
		if (!restored) return false;
	}
	return true;
}
