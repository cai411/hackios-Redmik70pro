from pathlib import Path
import sys
d=Path(sys.argv[1])
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=d/'manet-var53b5y.h'
s=p.read_text()
# Expand the private backing only, outside the original IOSurface arena.
# CB0 entries 160..207 and 212..355, leaving a 16 KiB unmapped gap.
for a,b in [
('0x84000u','(324u*4096u)'),
('if(page>=130)','if(page>=324 || page==130 || page==131)'),
('addr=page<46?', 'addr=(page<46 || page>=132)?'),
('if(p[i]!=want',"""if(i>=1536+160 && i<1536+208)want=y5_pa(i-1536-28)|0xe43;
        if(i>=1536+212 && i<1536+356)want=y5_pa(i-1536-32)|0xe43;
        if(p[i]!=want"""),
('i<130;i++){','i<324;i++){\n        if(i==130 || i==131)continue;'),
('    p[1]=y5_pa(1)|3;',"""    for(unsigned i=0;i<48;i++)p[1536+160+i]=y5_pa(132+i)|0xe43;
    for(unsigned i=0;i<144;i++)p[1536+212+i]=y5_pa(180+i)|0xe43;
    p[1]=y5_pa(1)|3;"""),
('leaves=116','leaves=308')]:
    s=replace(s,a,b)
p.write_text(s)
p=d/'manet-var53c24-inbox.h'
s=replace(p.read_text(),'ref[14][828]','ref[56][828]')
s=replace(s,'q->band=120;','q->band=0;')
s=replace(s,'for(unsigned y=0;y<14;y++)memcpy(q->ref[y],p+(uint64_t)(14*q->band+y)*stride,3312);',"""/* Capture the whole four-band group containing the best sample.
         * 1..32 encodes the 0-based output group plus one. */
        q->band=1+(best?q->band/4:30);
        for(unsigned y=0;y<56;y++)memcpy(q->ref[y],p+(uint64_t)(56*(q->band-1)+y)*stride,3312);""")
p.write_text(s)
p=d/'manet-var53c23-batches.h'
s=p.read_text()
a=s.index('/* Private A750')
b=s.index('static uint32_t c29_mix')
s=s[:a]+r"""/* Two CPU-visible staging slots. Writer is exclusive, readers share a
 * snapshot through memcpy. No mapped GPU pointer escapes to drawRows. */
enum { C29_N=8, C30_BUSY=0x40000000 };
static struct c30_view {
    unsigned lock,frame,sid,group,mask[4];
    uint32_t data[98][1440];
} c30_view[2];
unsigned manet_row30(unsigned,unsigned,unsigned,uint32_t *);
unsigned manet_row30(unsigned frame,unsigned sid,unsigned y,uint32_t *to)
{
    if(!frame || !sid || !to || y>=3200 || !(y%100) || y%100==99)return 0;
    unsigned row=y%100-1;
    for(unsigned i=0;i<2;i++){
        struct c30_view *v=&c30_view[i];
        unsigned n=__atomic_load_n(&v->lock,__ATOMIC_RELAXED);
        if(n>=C30_BUSY-1 || !__atomic_compare_exchange_n(&v->lock,&n,n+1,false,
                __ATOMIC_ACQUIRE,__ATOMIC_RELAXED))continue;
        bool use=v->frame==frame && v->sid==sid && v->group==y/100 &&
                 (v->mask[row/32]&(1u<<(row%32)));
        if(use)memcpy(to,v->data[row],5760);
        __atomic_fetch_sub(&v->lock,1,__ATOMIC_RELEASE);
        if(use)return 1;
    }
    return 0;
}
static void c30_sync(volatile uint32_t *p,unsigned words)
{
#ifndef B53_HOST
    for(unsigned i=0;i<words;i+=16)__asm__ volatile("dc civac, %0"::"r"(p+i):"memory");
#else
    (void)p;(void)words;
#endif
    b53_fence(NULL);
}
"""+s[b:]
for a,b in [
('y*16<<8','y*4<<8'),('c29_cmd(uint32_t *p,unsigned j)','c29_cmd(uint32_t *p)'),
('0x6104a000u+114688*j','0x610d4000u'),
('46; /* 736 pixels */','90; /* 1440 pixels */'),
('(24u<<16)|719','(99u<<16)|1439'),
('828|(14<<15);p[45]=0x61082000','828|(56<<15);p[45]=0x610a0000'),
('(414*j)<<8;p[50]=(414*j+413)<<8;p[51]=0;p[52]=13<<8','0;p[50]=827<<8;p[51]=0;p[52]=55<<8'),
('    FlushPoC_DcacheRegion((vm_offset_t)ring,32768);',"""    if(pos>from)FlushPoC_DcacheRegion((vm_offset_t)(ring+from),(pos-from)*4);
    else FlushPoC_DcacheRegion((vm_offset_t)ring,32768);""")]:
    s=replace(s,a,b)
a=s.index('    unsigned pos=382,count=0;')
b=s.index('    __atomic_store_n(&adaptive29,0',a)
s=s[:a]+r"""    (void)dst;
    unsigned pos=382,count=0;
    src=(volatile uint32_t *)(y5_base+132*4096);
    volatile uint32_t *output=(volatile uint32_t *)(y5_base+180*4096);
    static unsigned map[1440],mix[828];
    for(int x=0;x<1440;x++){
        int at=((2*x+1)*828-1440)*128/1440;
        map[x]=at<0?0:at>827*256?827*256:at;
    }
    for(unsigned i=56*832;i<49152;i++)src[i]=0xc3000000u+i;
    for(unsigned i=0;i<147456;i++)output[i]=0xd3000000u+i;
    c30_sync(src,49152);c30_sync(output,147456);
    __atomic_store_n(&adaptive29,1,__ATOMIC_RELEASE);
    for(unsigned b=0;b<=C29_N;b++){
#ifdef B53_HOST
        if(b==1){
            static unsigned image30[56][828];
            for(unsigned y=0;y<56;y++)for(unsigned x=0;x<828;x++)image30[y][x]=c29_pattern(x,y);
            c24_capture(13,4,(const unsigned char *)image30,3312);
            c26_fifo[c26_wr&3u].band=6;
            memcpy(c26_fifo[c26_wr&3u].ref,image30,sizeof(image30));
            c24_present(13,4);
        }
#endif
        if(b && !c24_take(a,9))break;
        if(b && !c24.band){c24_release(9);b--;continue;}
        unsigned frame=b?c24.frame:0,sid=b?c24.sid:0,group=b?c24.band-1:0;
        if(b && (!frame || !sid || frame!=last27 || group>31))return false;
        uint64_t start=c22_now();
        for(unsigned y=0;y<56;y++){
            if(b)memcpy((void *)(src+832*y),c24.ref[y],3312);
            else for(unsigned x=0;x<828;x++)src[832*y+x]=c29_pattern(x,y);
            for(unsigned x=828;x<832;x++)src[832*y+x]=0xa5000000u+832*y+x;
        }
        c30_sync(src,56*832);
        c29_cmd(ring+pos);
        uint64_t kick=c22_now();
        if(!c29_post(a,ring,pos,pos+70,0x2900+b))return false;
        pos+=75;
        uint64_t retired=c22_now();
        c30_sync(output,147456);
        unsigned guard=0,bad=0,seam=0,valid=0,maxerr=0,varied=0;
        for(unsigned i=144000;i<147456;i++)guard+=output[i]!=0xd3000000u+i;
        for(unsigned i=56*832;i<49152;i++)guard+=src[i]!=0xc3000000u+i;
        for(unsigned y=0;y<56;y++)for(unsigned x=0;x<832;x++)
            guard+=src[832*y+x]!=(x>=828?0xa5000000u+832*y+x:b?c24.ref[y][x]:c29_pattern(x,y));
        if(guard){hakios_say("manet-gpu: c30 guard_fail=%u\n",guard);return false;}
        struct c30_view *view=&c30_view[b&1];
        unsigned empty=0;
        if(!__atomic_compare_exchange_n(&view->lock,&empty,C30_BUSY,false,
            __ATOMIC_ACQUIRE,__ATOMIC_RELAXED)){if(b)c24_release(9);break;}
        memset(view->mask,0,sizeof(view->mask));
        for(unsigned y=1;y<=98;y++){
            unsigned at=((2*y+1)*56-100)*128/100,k=at>>8,row=y-1;
            for(unsigned x=0;x<828;x++)
                mix[x]=c29_mix(src[832*k+x],src[832*(k+1)+x],at&255);
            unsigned rowmax=0;
            for(unsigned x=0;x<1440;x++){
                unsigned u=map[x]>>8;
                uint32_t cpu=c29_mix(mix[u],mix[u+(u<827)],map[x]&255);
                uint32_t gpu=output[1440*y+x];
                varied+=cpu!=src[0];
                view->data[row][x]=gpu;
                if(cpu==gpu)continue;
                bad++;seam+=(y%25==0 || y%25==24);
                for(unsigned c=0;c<32;c+=8){
                    unsigned l=(cpu>>c)&255,r=(gpu>>c)&255,e=l>r?l-r:r-l;
                    if(e>maxerr)maxerr=e;
                    if(e>rowmax)rowmax=e;
                }
                view->data[row][x]=cpu;
            }
            if(rowmax<=2){
                view->mask[row/32]|=1u<<(row%32);
                valid++;
            }
        }
        view->sid=sid;view->group=group;view->frame=frame;
        __atomic_store_n(&view->lock,0,__ATOMIC_RELEASE);
        uint64_t end=c22_now();
        hakios_say("manet-gpu: c30 b=%u frame=%u sid=%u group=%u fence=%#x pos=%u guard=%u bad=%u seam=%u max=%u varied=%u valid=%u\n",
            b,frame,sid,group,0x2900+b,pos,guard,bad,seam,maxerr,varied,valid);
        hakios_say("manet-gpu: c30 ns=%u stage=%llu gpu=%llu check=%llu age=%llu\n",b,
            (unsigned long long)(kick-start),(unsigned long long)(retired-kick),
            (unsigned long long)(end-retired),(unsigned long long)(b?end-c24.start:0));
        if(b){count++;c24_release(9);}
    }
"""+s[b:]
s=s.replace('c29 done=','c30 done=')
p.write_text(s)
