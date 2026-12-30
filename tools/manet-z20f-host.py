"""Compile the generated A2D desktop path against a fake device and memory."""
from pathlib import Path
import subprocess,tempfile
root=Path.home()/'manet-build/var53c37z20f-clean/hk/drivers/board'
def src(n):return (root/('manet-'+n+'.h')).read_text()
def part(s,a,b='\n}\n'):
    i=s.index(a)
    return s[i:s.index(b,i)+(3 if b=='\n}\n' else 0)]
b=src('var53c23-batches')
r=src('var53c1-ring')
d=part(b,'/* Kernel-only contract.', '/* The optional CA')
d=d[:d.index('static unsigned d31_wrap(')]+d[d.index('static unsigned d31_present('):]+part(b,'unsigned manet_d30(const struct d30_input *layers,')
code=r"""
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
typedef uintptr_t vm_offset_t;
static uint64_t root[512],z11_branch;
static vm_offset_t y5_base=(uintptr_t)root;
static unsigned z11_fence;
#define kernel_map 0
#define KMA_KOBJECT 0
#define KMA_ZERO 0
#define KMA_DATA 0
#define VM_KERN_MEMORY_IOKIT 0
#define KERN_SUCCESS 0
#define FlushPoC_DcacheRegion(a,b) ((void)0)
#define b53_fence(x) ((void)0)
#define y5_check() true
#define panic(x) abort()
static uintptr_t memory;
static int kmem_alloc(unsigned a,vm_offset_t *p,unsigned bytes,unsigned b,unsigned c){
    *p=memory=(uintptr_t)aligned_alloc(16384,bytes);
    assert(*p);memset((void *)*p,0,bytes);return 0;
}
static uint64_t kvtophys(vm_offset_t x){return 0x70000000ull+(x-memory);}
""" + src('a750-context-fill') + part(src('var53c'),'static uint32_t c53_pkt(') + part(r,'static unsigned c6_direct(')+part(r,'static uint32_t c28_reg(')+part(b,'static void c29_cmd(')+part(b,'static uint32_t u_opacity(')+part(b,'static uint32_t u_over(')+part(b,'static unsigned u_axis(')+r"""
enum { V_FRAMES=900,U_SRC_PITCH=832,U_BLEND=0x3809c041 };
static unsigned ticks,manet_phase37=2,v_request=1;
struct v_slot {unsigned sid,frame,done,ok,full; uint64_t begin,end;} v_slots[2]={{.done=1}};
#define manet_z4_status() 1
static unsigned manet_v_begin(unsigned f,unsigned s,const void*p,unsigned stride,uint64_t a,uint64_t b){
    unsigned seq=v_request+1;
    v_slots[(seq-1)&1]=(struct v_slot){.frame=f,.sid=s};
    return seq;
}
static void manet_z16_publish(unsigned);
#define c22_now() (++ticks*1000)
#define assert_wait_timeout(...) ((void)0)
#define thread_block(x) ((void)0)
#define thread_wakeup(x) ((void)0)
""" + d.replace('__asm__ volatile("dc cvac, %0"::"r"(row+at):"memory");','assert(at<D30_P*4);') +r"""
static uint32_t input[D30_H][840],panel[D30_Y][D30_X],overlay[36][80];
static unsigned fail;
static void manet_z16_publish(unsigned seq){
    assert(seq==++v_request);
    unsigned words[4*72+1]={0};
    assert(!d30_emit(words,72*d30.count-1));
    assert(d30_emit(words,72*d30.count)==72*d30.count && words[72*d30.count]==0);
    if(fail==1)return;
    for(unsigned i=0;i<d30.count;i++){
        uint32_t *p=words+72*i;
        assert(p[31]==(uint32_t)D30_IOVA(4) && p[32]==1 && p[34]==90);
        assert(p[45]==(uint32_t)D30_IOVA(i) && p[46]==1 && p[47]==(832*4<<3));
        assert(p[14]==(i?U_BLEND:0) && p[71]==0);
        unsigned left=p[54]&65535,top=p[54]>>16;
        unsigned right=(p[56]&65535)+1,bottom=(p[56]>>16)+1;
        unsigned sx=p[49]>>8,sy=p[51]>>8,sw=(p[50]>>8)+1-sx,sh=(p[52]>>8)+1-sy;
        assert(sx+sw<=828 && sy+sh<=1792 && right<=1440 && bottom<=3200);
        for(unsigned y=top;y<bottom;y++)for(unsigned x=left;x<right;x++){
            unsigned u=u_axis(x-left,sw,right-left)+(sx<<16);
            unsigned v=u_axis(y-top,sh,bottom-top)+(sy<<16);
            uint32_t *out=d30_dst()+y*D30_X+x;
            uint32_t px=d30_sample(d30_src(i),u,v,d30.rect[i].w,d30.rect[i].h);
            *out=i?u_over(px,*out):px;
        }
    }
    if(fail==2)d30_dst()[0]^=255;
    struct v_slot *s=&v_slots[(seq-1)&1];
    s->ok=1;s->done=seq;
}
static struct d30_input layers[4];
static struct d30_reply reply;
static unsigned run(unsigned frame,unsigned count){
    reply=(struct d30_reply){0};
    return manet_d30(layers,count,frame,0,0,(volatile uint64_t *)panel,&reply);
}
static void verify(void){
    for(unsigned y=0;y<D30_Y;y++)for(unsigned x=0;x<D30_X;x++)
        assert(panel[y][x]==d30_ref(x,y));
}
int main(void){
    assert(d30_map());d30_available=true;
    uint64_t *t=(uint64_t*)memory;
    for(unsigned j=0;j<16384;j++){
        unsigned page=j%2048;
        unsigned want=j<8192?(page>=4 && page<4+D30_LAYER_BYTES/4096):
            (j>=8196 && j<8196+D30_OUT_BYTES/4096+4);
        assert(!!t[512+j]==want);
        if(want)assert((t[512+j]&4095)==(j>=8192?0xe43:0xec3));
    }
    for(unsigned y=0;y<D30_H;y++)for(unsigned x=0;x<D30_W;x++)input[y][x]=0xff000000|(rand()&0xffffff);
    layers[0]=(struct d30_input){{828,1792,0,0,1440,3200},(const uint8_t*)input,3360,4};
    assert(run(1,1)==1 && reply.checks==143 && reply.pixels==4608000);verify();
    assert(run(2,1)==2 && v_request==2);
    unsigned pos[][2]={{0,0},{827,1791},{427,846},{46,28},{770,1763},{1,79}};
    for(unsigned i=0;i<6;i++){
        input[pos[i][1]][pos[i][0]]^=0xffffff;
        assert(run(i+3,1)==1 && reply.pixels<10000);verify();
    }
    for(unsigned i=0;i<36;i++)for(unsigned j=0;j<80;j++)overlay[i][j]=0x7f241008;
    for(unsigned i=1;i<4;i++)layers[i]=(struct d30_input){{75,35,i*18,i*20,340,366},(uint8_t*)overlay,320,5+i};
    assert(run(9,4)==1);verify();
    assert(panel[100][100]==u_over(0x7f241008,u_over(0x7f241008,u_over(0x7f241008,
        d30_sample(d30_src(0),u_axis(100,828,1440),u_axis(100,1792,3200),828,1792)))));
    assert(run(10,1)==1);verify();
    assert(!run(11,5));layers[1].rect.right=1441;assert(!run(11,2));
    uint32_t keep=panel[0][0];
    input[0][0]^=255;
    fail=2;assert(!run(11,1) && reply.failed==2 && panel[0][0]==keep);
    fail=1;assert(!run(12,1) && reply.failed==1 && panel[0][0]==keep);
    fail=0;assert(!run(13,1));
    d30_unmap();assert(!root[4]);assert(d30_map());
    d31_slots[0].done=899;d31_slots[1].done=900;d31_request=900;
    d31_state=1;manet_phase37=0;
    d30.previous=0;
    assert(manet_d31_live());
    assert(!run(14,1) && reply.failed==1 && d31_request==901);
    assert(!run(15,1) && d31_request==901);
    d31_slots[0].done=901;
    assert(d31_begin(16,9,1,2)==902);
    d31_state=3;
    assert(!run(17,1) && !manet_d31_live());
    d30_unmap();assert(!root[4]);free((void*)memory);
    puts("PASS tables, emitted commands, 9 complete frames, sparse edges, 4 layers, duplicate, corruption, timeout, reattach, isolated live sequence and close");
}
"""
with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/'test'
    subprocess.run(['gcc','-std=c11','-O2','-fsanitize=address,undefined','-fno-sanitize-recover=all','-x','c','-o',exe,'-'],input=code,text=True,check=True)
    subprocess.run([exe],check=True)

