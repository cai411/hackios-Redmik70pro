/* FD750: monitor RB busy, 2D alive, valid pixels, input and output transactions.
 * Low DWORD deltas suffice for a single 64x8 operation. */
static void c6_counts(volatile uint32_t *gx,unsigned *out)
{
    for(unsigned i=0;i<5;i++)out[i]=gx[0x3d6+2*i];
}
static unsigned c6_direct(uint32_t *p,unsigned red,unsigned green)
{
    p[0]=c53_pkt(0x65,1);p[1]=1;
    p[2]=c53_pkt(0x64,1);p[3]=1;
    p[4]=c53_pkt(0x63,1);p[5]=0;
    /* Drop only RM6_BLIT2DSCALE. Wait immediately before CP_BLIT. */
    memcpy(p+6,c53_fill_words+117,40*4);
    p[24]=red;p[25]=green;p[26]=red;
    p[46]=c53_pkt(0x26,0);
    memcpy(p+47,c53_fill_words+157,7*4);
    p[54]=c53_pkt(0x46,1);p[55]=0x21;
    p[56]=c53_pkt(0x46,1);p[57]=0x32;
    p[58]=c53_pkt(0x26,0);
    return 59;
}
static bool c6_run(struct b5f_state *a,uint32_t *ring,volatile uint32_t *s)
{
    volatile uint32_t *gx=x5_gx,*sel=gx+0x8e10;
    const unsigned events[]={0,23,28,39,40};
    unsigned saved[5],prev[5],now[5],written=0;
    bool pass=false,restored=true;
    if(!c53_ready(a) || c53_result[128] || c53_result[129])return false;
    for(unsigned i=0;i<5;i++)saved[i]=sel[i];
    hakios_say("manet-gpu: c6 enable=%#x saved=%#x,%#x,%#x,%#x,%#x\n",
        gx[0x500],saved[0],saved[1],saved[2],saved[3],saved[4]);
    for(unsigned i=0;i<5;i++){
        if(!c53_ready(a))goto restore;
        c53_put(sel+i,events[i]);written++;
        if(sel[i]!=events[i])goto restore;
    }
    c6_counts(gx,prev);
    for(unsigned k=0;k<3;k++){
        unsigned pos;
        if(!k){
            memcpy(ring+1157,c53_fill_words+115,49*4);
            memcpy(ring+1206,ring+716,5*4);
            pos=1211;
        }else if(k==1){
            pos=1216+c6_direct(ring+1216,0x48,0x9d);
        }else{
            /* The unused upper half of the owned ring is mapped and flushed
             * by c1_submit. The producer never advances beyond word 1289. */
            uint32_t *ib=ring+4096;
            ib[0]=c53_pkt(0x3d,3);ib[1]=0x61048200;ib[2]=0;ib[3]=0x6b01;
            unsigned n=4+c6_direct(ib+4,0x72,0xe3);
            ib[n++]=c53_pkt(0x3d,3);ib[n++]=0x61048204;ib[n++]=0;ib[n++]=0x6b02;
            ring[1280]=c53_pkt(0x3f,3);ring[1281]=0x61044000;ring[1282]=0;ring[1283]=n;
            pos=1284;
        }
        bool ok=c1_submit(a,pos,12+k);
        if(!c53_ready(a))goto restore;
        c6_counts(gx,now);
        hakios_say("manet-gpu: c6 path=%u done=%u busy=%u alive=%u valid=%u in=%u out=%u ib=%#x,%#x\n",
            k,(unsigned)ok,now[0]-prev[0],now[1]-prev[1],now[2]-prev[2],
            now[3]-prev[3],now[4]-prev[4],c53_result[128],c53_result[129]);
        if(!ok || (k==2 && (c53_result[128]!=0x6b01 || c53_result[129]!=0x6b02)))goto restore;
        unsigned scan=c4_scan(s,5+k,k==0?0xff398039:k==1?0xff489d48:0xff72e372);
        if(!scan)goto restore;
        if(k==2)pass=scan==2;
        memcpy(prev,now,sizeof(prev));
    }
restore:
    while(written){
        if(!c53_ready(a)){restored=false;break;}
        unsigned i=--written;
        c53_put(sel+i,saved[i]);
        if(sel[i]!=saved[i])restored=false;
    }
    hakios_say("manet-gpu: c6 restored=%u ibfill=%u\n",(unsigned)restored,(unsigned)pass);
    return restored && pass;
}
