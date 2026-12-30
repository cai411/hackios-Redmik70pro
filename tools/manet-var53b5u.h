/* Cold HWSCHED START only. GX stays off. Keep all memory until reboot. */
#define U5_FIRST 0x60040000u
#define U5_END   0x60200000u
struct u5_block { uint32_t req[9], desc[9]; };
static struct u5_block u5_blocks[48];
static unsigned u5_count,u5_next;
static bool u5_live(struct b5f_state *a)
{
    return q5_live_off(a) && f5_route(a,2) && f5_image(a,0x27) && !a->bus[0];
}
#ifndef B53_HOST
static vm_offset_t u5_mem[7];
static bool u5_reserve(void)
{
    unsigned i=0;
    for(;i<7;i++){
        if(kmem_alloc(kernel_map,&u5_mem[i],0x40000,KMA_KOBJECT|KMA_ZERO|KMA_DATA,
                VM_KERN_MEMORY_IOKIT)!=KERN_SUCCESS)break;
        FlushPoC_DcacheRegion(u5_mem[i],0x40000);
    }
    if(i==7)return true;
    while(i)kmem_free(kernel_map,u5_mem[--i],0x40000);
    return false;
}
#endif
static bool u5_map(struct b5f_state *a,unsigned va,unsigned size)
{
    if(!u5_live(a) || va<U5_FIRST || va>=U5_END || !size || size>U5_END-va ||
        ((va|size)&4095))return false;
#ifndef B53_HOST
    /* 0x60000000..0x601fffff already has an owned L3. No new table links. */
    uint64_t *leaf=(uint64_t *)manet_pool.mem[13];
    uint64_t *mid=(uint64_t *)manet_pool.mem[10];
    if(mid[256]!=(kvtophys((vm_offset_t)leaf)|3))return false;
    unsigned index=(va>>12)&511;
    for(unsigned i=0;i<size/4096;i++){
        unsigned off=va-U5_FIRST+4096*i;
        vm_offset_t addr=u5_mem[off>>18]+(off&0x3ffff);
        uint64_t pa=kvtophys(addr);
        if(!pa || (pa>>36) || (pa&4095) || leaf[index+i] ||
            pa!=kvtophys(addr&~(vm_offset_t)16383)+(off&16383))return false;
        leaf[index+i]=pa|0xe03ULL|(3ULL<<53);
    }
    FlushPoC_DcacheRegion((vm_offset_t)leaf,4096);
    b53_fence(NULL);
    if(!u5_live(a))return false;
    f5_wr(a->cb+0x610/4,2);
    f5_wr(a->cb+0x7f0/4,0xffffffffu);
    if(!f5_poll(a->cb+0x7f4/4,1,0,500))return false;
#endif
    return u5_live(a);
}
static bool u5_alloc(struct b5f_state *a,const uint32_t *p,unsigned n,uint32_t *d)
{
    if(p[1]>1 || n!=10+p[1])return false;
    for(unsigned i=0;i<9;i++)d[i]=i+2<n?p[i+2]:0;
    unsigned flags=d[2],kind=d[3],bytes=d[7],al=d[8];
    hakios_say("manet-gpu: b5u request kind=%u flags=%#x bytes=%#x align=%#x handle=%u\n",
        kind,flags,bytes,al,d[5]);
    if(!bytes || bytes>0x100000 || (flags&~0x37fu) || !(flags&9) ||
       kind>=26 || (kind>=11 && kind<=13) || kind==19 || kind==20 || kind==23 ||
       (al&255)>20 || (al>>8)>20)return false;
    for(unsigned i=0;i<u5_count;i++){
        struct u5_block *b=u5_blocks+i;
        if(kind!=b->req[3] || d[5]!=b->req[5])continue;
        for(unsigned j=0;j<9;j++)if(d[j]!=b->req[j])return false;
        for(unsigned j=0;j<9;j++)d[j]=b->desc[j];
        return true;
    }
    if(u5_count>=48)return false;
    unsigned am=(1u<<((al&255)>12?(al&255):12))-1;
    unsigned sm=(1u<<((al>>8)>12?(al>>8):12))-1;
    unsigned va=(u5_next+am)&~am,size=(bytes+sm)&~sm;
    if(!u5_map(a,va,size))return false;
    struct u5_block *b=u5_blocks+u5_count++;
    for(unsigned j=0;j<9;j++)b->req[j]=d[j];
    /* GPU VA reserved only. No GPU context bank or dispatch in this variant. */
    d[0]=(flags&1)?va:0; d[1]=0; d[4]=d[5]; d[6]=(flags&8)?va:0; d[7]=size;
    for(unsigned j=0;j<9;j++)b->desc[j]=d[j];
    u5_next=va+size;
    return true;
}
/* At most 60 responses. Stay within the first ring traversal and CPU alias. */
static bool u5_start(struct b5f_state *a)
{
    volatile uint32_t *h=a->h;
    uint32_t out[12]={0x70010a},p[12];
    unsigned tx=228,rx=24,words=1;
    u5_next=U5_FIRST;u5_count=0;
    for(unsigned seq=7;seq<=67;seq++){
        unsigned pad=(words+3)&~3u;
        if(!u5_live(a) || tx+pad>=1024 || rx+12>=1024 ||
           h[16]!=tx || h[17]!=tx || h[28]!=rx || h[29]!=rx)return false;
        volatile uint32_t *cmd=h+212+tx,*msg=h+1236+rx;
        for(unsigned i=0;i<pad;i++)if(cmd[i])return false;
        for(unsigned i=0;i<pad;i++)cmd[i]=i<words?out[i]:0xfafafafa;
        b53_fence(NULL);
        for(unsigned i=0;i<words;i++)if(cmd[i]!=out[i])return false;
        if(!u5_live(a) || h[16]!=tx || h[17]!=tx || h[28]!=rx || h[29]!=rx)return false;
        tx+=pad;h[17]=tx;b53_fence(NULL);
        if(!u5_live(a))return false;
        f5_wr(a->g+0x16650/4,1);
        unsigned k=0;
        while(k++<5000 && h[29]==rx && f5_live(a))f5_wait();
        b53_fence(NULL);
        if(!u5_live(a) || h[16]!=tx || h[17]!=tx || h[28]!=rx || h[29]==rx)return false;
        unsigned head=msg[0],n=(head>>8)&255,id=head&255,type=(head>>16)&15;
        unsigned used=(n+3)&~3u;
        hakios_say("manet-gpu: b5u rx=%#x data=%#x,%#x tx=%u rx_end=%u\n",head,msg[1],msg[2],tx,h[29]);
        if(n<3 || n>11 || h[29]!=rx+used)return false;
        for(unsigned i=0;i<n;i++)p[i]=msg[i];
        b53_fence(NULL);
        if(p[0]!=head || h[29]!=rx+used || h[28]!=rx || !u5_live(a))return false;
        for(unsigned i=0;i<n;i++)if(msg[i]!=p[i])return false;
        if(type==1){
            if(id!=10 || n>4 || p[1]!=0x70010a || p[2])return false;
            h[28]=rx+used;b53_fence(NULL);
            return u5_live(a) && h[29]==rx+used && h[28]==rx+used;
        }
        if(type)return false;
        out[1]=head;
        if(id==20){
            if(!u5_alloc(a,p,n,out+2))return false;
            words=11;
        }else if(id==110 && n==3){
            out[2]=p[1];out[3]=p[2];out[4]=out[5]=0;words=6;
        }else return false;
        out[0]=((seq+1)<<20)|0x10000|(words<<8)|id;
        if(!u5_live(a) || h[29]!=rx+used || h[28]!=rx)return false;
        rx+=used;h[28]=rx;b53_fence(NULL);
    }
    return false;
}
