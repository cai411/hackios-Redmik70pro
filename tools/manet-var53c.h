/* manet cold boot, SID0 and CB0 only, pinned through loader return. */
#include "manet-c-regs.h"
static volatile uint32_t *c53_result;
static bool c53_bank(struct b5f_state *a,unsigned control)
{
    volatile uint32_t *c=a->cb-0x2000/4;
    return !(c[0x58/4]&~0x400u) && c[0]==control &&
        a->s[0x1800/4]==1 && a->s[0x1000/4]==0x1f300 &&
        (c[4]&~0x60u)==0x38011 && c[12]==0x803519 &&
        b3_root((volatile const uint64_t *)(c+8))==y5_pa(0) &&
        !b3_root((volatile const uint64_t *)(c+10)) &&
        c[14]==0xf404ff44 && !c[15] && c[1]==0x32b;
}
static bool c53_publish(struct b5f_state *a)
{
    volatile uint32_t *c=a->cb-0x2000/4,*s=a->s;
    if(!v5_layout(a) || !y5_check() || c53_bound || (c[0]&1) ||
        (c[0x58/4]&~0x400u) || s[0x800/4] || s[0xc00/4]!=0x20000)return false;
    hakios_say("manet-gpu: c53 cb0 begin sid=0 pages=42 irq=709\n");
    f5_wr(c,0);
    if(c[0] || !u5_live(a))return false;
    volatile uint32_t *regs[]={s+0x1800/4,s+0x1000/4,c+4,c+12,c+14,c+15,c+1};
    const unsigned values[]={1,0x1f300,0x38011,0x803519,0xf404ff44,0,0x32b};
    for(unsigned i=0;i<7;i++){
        if(!u5_live(a) || c[0] || (c[0x58/4]&~0x400u))return false;
        f5_wr(regs[i],values[i]);
        unsigned read=*regs[i];
        if((read&~(i==2?0x60u:0u))!=values[i]){
            hakios_say("manet-gpu: c53 field=%u read=%#x expected=%#x\n",i,read,values[i]);
            return false;
        }
    }
    if(!u5_live(a) || c[0])return false;
    f5_root(c+8,y5_pa(0));f5_root(c+10,0);
    if(!c53_bank(a,0) || !u5_live(a))return false;
    f5_wr(c+0x610/4,0);f5_wr(c+0x7f0/4,0xffffffffu);
    if(!f5_poll(c+0x7f4/4,1,0,500) || !c53_bank(a,0) || !u5_live(a))return false;
    f5_wr(c,0x27);
    if(!c53_bank(a,0x27) || !u5_live(a))return false;
    /* Keep the exact match faulting until the final routing write. */
    f5_wr(s+0x800/4,0x80000000u);
    if(s[0x800/4]!=0x80000000u || s[0xc00/4]!=0x20000 || !f5_live(a) ||
       !c53_bank(a,0x27) || !j5_off(a))return false;
    f5_wr(s+0xc00/4,0);
    c53_bound=true;
    return u5_live(a) && c53_bank(a,0x27);
}
static bool c53_ready(struct b5f_state *a)
{
    return c53_bound && x5_access(a) && c53_bank(a,0x27) &&
           !(a->g[0x16648/4]&0xe00);
}
static void c53_put(volatile uint32_t *p,uint32_t word)
{
    *p=word;b53_fence(NULL);
}
static bool c53_setup(struct b5f_state *a)
{
    volatile uint32_t *gx=x5_gx;
    if(!c53_ready(a) || gx[0x830] || gx[0x831] || gx[0xb70] || gx[0xb71] ||
       gx[GEN7_CP_HW_FAULT] || gx[GEN7_CP_INTERRUPT_STATUS])return false;
    hakios_say("manet-gpu: c53 registers begin\n");
    for(unsigned i=0;i<sizeof(c53_pairs)/sizeof(c53_pairs[0]);i++){
        unsigned reg=c53_pairs[i][0];
        if(!c53_ready(a))return false;
        if(reg<0x10000)c53_put(gx+reg,c53_pairs[i][1]);
        else if(reg>=0x1a000 && reg<0x1a000+0x37000/4)
            c53_put(a->g+(reg-0x1a000),c53_pairs[i][1]);
        else return false;
    }
    if(!c53_ready(a))return false;
    c53_put(gx+GEN7_RB_CMP_DBG_ECO_CNTL,gx[GEN7_RB_CMP_DBG_ECO_CNTL]|(1u<<19));
    c53_put(gx+GEN7_GBIF_CX_CONFIG,(gx[GEN7_GBIF_CX_CONFIG]&~(7u<<29))|(1u<<29));
    for(unsigned i=0;i<48;i++){
        const uint32_t *q=a750_protected[i];
        c53_put(gx+GEN7_CP_PROTECT_REG+i,q[0]|((q[1]-q[0])<<18)|(q[2]<<31));
    }
    if(!c53_ready(a))return false;
    c53_put(gx+GEN7_RBBM_CLOCK_CNTL_GLOBAL,1);
    c53_put(gx+GEN7_RBBM_CGC_GLOBAL_LOAD_CMD,1);
    c53_put(gx+GEN7_RBBM_CGC_P2S_TRIG_CMD,1);
    bool loaded=f5_poll(gx+GEN7_RBBM_CGC_P2S_STATUS,1,1,1000);
    if(!c53_ready(a))return false;
    c53_put(gx+GEN7_RBBM_CLOCK_CNTL_GLOBAL,0);
    hakios_say("manet-gpu: c53 cgc=%u\n",(unsigned)loaded);
    if(!loaded)return false;
    unsigned n=sizeof(a750_ifpc_regs)/4,m=sizeof(a750_preempt_regs)/4;
    if(n>255 || m>255)return false;
    uint32_t *list=(uint32_t *)(y5_base+34*4096);
    list[3]=n|(m<<8);
    for(unsigned i=0;i<n+m;i++){
        unsigned reg=i<n?a750_ifpc_regs[i]:a750_preempt_regs[i-n];
        if(reg>=0x10000 || !c53_ready(a))return false;
        list[4+2*i]=reg;list[5+2*i]=gx[reg];
    }
#ifndef B53_HOST
    FlushPoC_DcacheRegion((vm_offset_t)list,4096);
#endif
    b53_fence(NULL);
    if(!c53_ready(a))return false;
    c53_put(gx+0x830,0x61000000);c53_put(gx+0x831,0);
    c53_put(gx+0xb70,0x61020000);c53_put(gx+0xb71,0);
    return c53_ready(a) && gx[0x830]==0x61000000 && !gx[0x831] &&
        gx[0xb70]==0x61020000 && !gx[0xb71];
}
static uint32_t c53_pkt(unsigned op,unsigned n)
{
    return 0x70000000u|(op<<16)|n|((1u^__builtin_parity(op))<<23)|
        ((1u^__builtin_parity(n))<<15);
}
static bool c53_send(struct b5f_state *a,uint32_t *data,unsigned n,unsigned seq)
{
    unsigned tx=seq==13?284:296,rx=seq==13?80:84,pad=(n+3)&~3u;
    volatile uint32_t *h=a->h,*cmd=h+212+tx,*msg=h+1236+rx;
    if(!c53_ready(a) || h[16]!=tx || h[17]!=tx || h[28]!=rx || h[29]!=rx)return false;
    data[0]=(seq<<20)|(n<<8)|131;
    for(unsigned i=0;i<pad;i++)if(cmd[i])return false;
    for(unsigned i=0;i<4;i++)if(msg[i])return false;
    for(unsigned i=0;i<pad;i++)cmd[i]=i<n?data[i]:0xfafafafa;
    b53_fence(NULL);
    for(unsigned i=0;i<n;i++)if(cmd[i]!=data[i])return false;
    if(!c53_ready(a) || h[16]!=tx || h[17]!=tx || h[28]!=rx || h[29]!=rx)return false;
    hakios_say("manet-gpu: c53 send=%#x\n",data[0]);
    h[17]=tx+pad;b53_fence(NULL);
    f5_wr(a->g+0x16650/4,1);
    for(unsigned i=0;i<5000 && h[29]==rx && c53_ready(a);i++)f5_wait();
    b53_fence(NULL);
    hakios_say("manet-gpu: c53 reply=%#x echo=%#x status=%#x cmd=%u/%u msg=%u/%u\n",
        msg[0],msg[1],msg[2],h[16],h[17],h[28],h[29]);
    unsigned hdr=msg[0]&0xfffff;
    if(!c53_ready(a) || h[16]!=tx+pad || h[17]!=tx+pad || h[28]!=rx || h[29]!=rx+4 ||
        (hdr!=0x10383 && hdr!=0x10483) || msg[1]!=data[0] || msg[2])return false;
    h[28]=rx+4;b53_fence(NULL);
    if(!f5_poll(a->g+0x26c30/4,1u<<23,0,2000) || !c53_ready(a))return false;
    return !x5_gx[GEN7_CP_HW_FAULT] && !x5_gx[GEN7_CP_INTERRUPT_STATUS];
}
static void c53_run(struct b5f_state *a)
{
    bool base=c53_setup(a);
    hakios_say("manet-gpu: c53 bases=%u\n",(unsigned)base);
    if(!base)return;
    uint32_t init[]={0,c53_pkt(0x17,1),1u<<27,c53_pkt(0x48,7),0x94b,3,0x20000000,2,0x61030000,0,1u<<31};
    bool ok=c53_send(a,init,11,13);
    hakios_say("manet-gpu: c53 init=%u fsr=%#x\n",(unsigned)ok,(a->cb-0x2000/4)[0x58/4]);
    if(!ok || !c53_ready(a))return;
    /* CP_MEM_WRITE is limited to four words in the new, zeroed result page. */
    uint32_t probe[]={0,c53_pkt(0x3d,6),0x61031040,0,0x534d3836,0x35304758,0xa7500001,0x13579bdf};
    for(unsigned i=0;i<1024;i++)if(c53_result[i])return;
    bool reply=c53_send(a,probe,8,14);
    for(unsigned i=0;i<1000 && reply && c53_result[19]!=probe[7];i++)f5_wait();
    b53_fence(NULL);
    unsigned bad=0;
    for(unsigned i=0;i<1024;i++)bad+=c53_result[i]!=(i>=16 && i<20?probe[i-12]:0);
    hakios_say("manet-gpu: c53 proof reply=%u bad=%u first=%#x last=%#x executed=%u\n",
        (unsigned)reply,bad,c53_result[16],c53_result[19],(unsigned)(reply && !bad && c53_ready(a)));
}
