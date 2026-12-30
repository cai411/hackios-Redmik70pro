/* One cold-boot perf message followed by one bandwidth message.
 * No DCVS vote, CORE_FW_START or GX request in this build. */
#include "manet-var53b5i-data.h"
#ifndef B53_HOST
#include "cmd_db.h"
#endif
struct i5_bcm { uint32_t address,unit,width,vcd; };
struct i5_db {
    uint16_t level[3][32];
    unsigned count[3];
    struct i5_bcm bus[4];
};
static bool i5_load(struct i5_db *d)
{
#ifdef B53_HOST
    for(unsigned i=0;i<13;i++)d->level[0][i]=i5_gfx[i];
    d->count[0]=13;
    const uint16_t levels[]={0,16,64,128,192,256,320,384,416,480};
    for(unsigned i=1;i<3;i++){memcpy(d->level[i],levels,sizeof(levels));d->count[i]=10;}
    d->bus[0]=(struct i5_bcm){0x50004,4800000,64,1};
    d->bus[1]=(struct i5_bcm){0x50000,4700000,16,0};
    d->bus[2]=(struct i5_bcm){0x50068,1,1,12};
    d->bus[3]=(struct i5_bcm){0x50030,140000,4,5};
    if(f_inj==26)d->level[0][1]=51;
    if(f_inj==27)d->bus[0].unit=0;
    if(f_inj==28)d->bus[1].address=d->bus[2].address;
#else
    const struct hakios_board *board=hakios_board();
    unsigned size=board->rpmh.cmd_db_size;
    if(board->rpmh.cmd_db!=0x81c60000 || size!=0x20000)return false;
    const struct cmd_db_header *db=(const struct cmd_db_header *)ml_io_map_wcomb(board->rpmh.cmd_db,size);
    if(!db || !hakios_cmd_db_valid(db))return false;
    const char *rail[]={"gfx.lvl","mx.lvl","cx.lvl"};
    for(unsigned i=0;i<3;i++){
        const struct cmd_db_entry *e=hakios_cmd_db_find(db,size,rail[i],CMD_DB_ARC,NULL);
        if(!e || !e->address || !e->length || e->length>64 || e->length%2 ||
           hakios_cmd_db_levels(db,size,rail[i],d->level[i],32,&d->count[i])!=e->address)return false;
        hakios_say("manet-gpu: b5i rail=%u count=%u\n",i,d->count[i]);
    }
    const char *name[]={"SH0","MC0","ACV","CN0"};
    for(unsigned i=0;i<4;i++){
        unsigned slave=0,len=0;
        const struct cmd_db_entry *e=hakios_cmd_db_find(db,size,name[i],CMD_DB_BCM,&slave);
        if(!e)return false;
        const uint8_t *p=hakios_cmd_db_data(db,size,slave,e,&len);
        if(!p || len<8)return false;
        d->bus[i]=(struct i5_bcm){e->address,manet_le32(p),(unsigned)p[4]+256u*p[5],p[6]};
        hakios_say("manet-gpu: b5i bus=%u addr=%#x unit=%u width=%u vcd=%u\n",i,
            e->address,d->bus[i].unit,d->bus[i].width,d->bus[i].vcd);
    }
#endif
    return true;
}
static bool i5_arc(const struct i5_db *d,unsigned rail,unsigned level,uint32_t *out)
{
    unsigned i=0,j=0;
    while(i<d->count[rail] && d->level[rail][i]!=level)i++;
    while(j<d->count[1] && d->level[1][j]<level)j++;
    if(i==d->count[rail] || j==d->count[1])return false;
    *out=(level<<16)|(j<<8)|i;
    return true;
}
static uint32_t i5_vote(struct i5_bcm b,unsigned bw,unsigned bus)
{
    uint64_t x=((uint64_t)bw*b.width/bus)*1000/b.unit;
    if(x>16383)x=16383;
    if(bw && !x)x=1;
    return 0x40000000u|(bw?0x20000000u:0)|(unsigned)(x*16385);
}
static bool i5_build(uint32_t *perf,uint32_t *bw)
{
    struct i5_db d={0};
    if(!i5_load(&d))return false;
    for(unsigned r=0;r<3;r++){
        if(!d.count[r] || d.level[r][0])return false;
        for(unsigned i=1;i<d.count[r];i++)if(d.level[r][i]<=d.level[r][i-1])return false;
    }
    for(unsigned i=0;i<4;i++){
        struct i5_bcm b=d.bus[i];
        if((b.address&0xffff0003u)!=0x50000 || (i!=2 && (!b.unit || !b.width)))return false;
        for(unsigned j=0;j<i;j++)if(d.bus[j].address==b.address)return false;
    }
    perf[2]=1;perf[3]=13;perf[4]=3;
    for(unsigned k=0;k<13;k++){
        if(!i5_arc(&d,0,i5_gfx[k],&perf[5+k*3]))return false;
        perf[6+k*3]=0xffffffff;perf[7+k*3]=i5_khz[k];
    }
    perf[44]=3;perf[45]=2;perf[49]=260000;perf[51]=625000;
    if(!i5_arc(&d,2,64,perf+48) || !i5_arc(&d,2,128,perf+50))return false;
    bw[1]=10;bw[2]=1;bw[3]=3;bw[4]=1;bw[6]=d.bus[3].address;
    bw[12]=i5_vote(d.bus[3],0,4);bw[18]=i5_vote(d.bus[3],100,4);
    for(unsigned i=0;i<3;i++){
        bw[24+i]=d.bus[i].address;
        if(i==2 || d.bus[i].vcd!=d.bus[i+1].vcd)bw[5]|=1u<<i;
    }
    for(unsigned k=0;k<10;k++){
        unsigned v=i5_ddr[k];
        uint32_t *row=bw+32+8*k;
        row[0]=i5_vote(d.bus[0],v,16);
        row[1]=i5_vote(d.bus[1],v,4);
        row[2]=0x40000000u|(v?0x20000000u:0)|(v>=10944000?4u:0u);
        for(unsigned j=0;j<3;j++)if(!(bw[5]&(1u<<j)))row[j]&=~0x40000000u;
    }
    return true;
}
static bool i5_send(struct b5f_state *a,unsigned seq,unsigned id,unsigned words,uint32_t *packet)
{
    volatile uint32_t *h=a->h;
    unsigned tx=seq==2?4:56,rx=seq==2?4:8;
    uint32_t hdr=(seq<<20)|(words<<8)|id;
    if(!f5_live(a) || !f5_route(a,2) || !f5_image(a,0x27) ||
       h[16]!=tx || h[17]!=tx || h[28]!=rx || h[29]!=rx || tx+words>1024)return false;
    volatile uint32_t *cmd=h+212+tx,*msg=h+1236+rx;
    packet[0]=hdr;
    for(unsigned i=0;i<words;i++)if(cmd[i])return false;
    for(unsigned i=0;i<4;i++)if(msg[i])return false;
    for(unsigned i=0;i<words;i++)cmd[i]=packet[i];
    b53_fence(NULL);
    for(unsigned i=0;i<words;i++)if(cmd[i]!=packet[i])return false;
    if(!f5_live(a) || h[16]!=tx || h[17]!=tx || h[28]!=rx || h[29]!=rx)return false;
    h[17]=tx+words;
    b53_fence(NULL);
    if(!f5_live(a))return false;
    f5_wr(a->g+0x16650/4,1);
    for(unsigned i=0;i<5000 && f5_live(a);i++){
        if(h[29]==rx){f5_wait();continue;}
        b53_fence(NULL);
        uint32_t head=msg[0];
        unsigned n=(head>>8)&255;
        hakios_say("manet-gpu: b5i reply id=%u head=%#x echo=%#x status=%#x\n",id,head,msg[1],msg[2]);
        if(n<3 || n>4 || ((head>>16)&15)!=1 || msg[1]!=hdr || msg[2] ||
           h[16]!=tx+words || h[17]!=tx+words || h[28]!=rx || h[29]!=rx+4)return false;
        b53_fence(NULL);
        if(!f5_live(a) || msg[0]!=head || msg[1]!=hdr || msg[2] || h[29]!=rx+4)return false;
        h[28]=rx+4;
        b53_fence(NULL);
        return f5_live(a) && h[28]==rx+4;
    }
    return false;
}
static unsigned i5_tables(struct b5f_state *a)
{
    uint32_t perf[52]={0},bw[160]={0};
    unsigned ver=manet_stream_read(a->g+0xcff0/4);
    bool valid=ver==0x20060001 && i5_build(perf,bw);
    hakios_say("manet-gpu: b5i version=%#x valid=%u\n",ver,(unsigned)valid);
    if(!valid || !i5_send(a,2,15,52,perf))return 0;
    return i5_send(a,3,3,160,bw)?2:1;
}
