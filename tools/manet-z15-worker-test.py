"""Exercise real two-pass ring setup, table restoration, pixel and completion checks."""
from pathlib import Path
import subprocess as sp,tempfile

tools=Path(__file__).resolve().parent
board=Path.home()/'manet-build/var53c37z15-clean/hk/drivers/board'
w=(board/'manet-var53c20-worker.h').read_text()
r=(board/'manet-var53c1-ring.h').read_text()
source=r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
#include <setjmp.h>
typedef uintptr_t vm_offset_t;
static _Alignas(16384) uint64_t rt[2048],t[2048];
static _Alignas(16384) uint32_t a0[32768],b0[32768],ring[8192],rows[28672];
static uintptr_t y5_base,z11_tab,z11_cpu[2];
static uint64_t z11_branch;static unsigned z11_fence,c16_warm;
static struct {unsigned latched;} irq;
static struct {unsigned done,busy,failed;struct {unsigned reset,drained,removed;typeof(irq)*w;}device;} c19;
#include "shaders.h"
#include "blue.h"
#include "fixed.h"
#include "second.h"
static uint32_t z12_packets[995];
static int fault;
static jmp_buf fail;
#define panic(...) longjmp(fail,1)
#define hakios_say(...) ((void)0)
#define FlushPoC_DcacheRegion(a,b) ((void)0)
#define b53_fence(p) ((void)0)
static void z11_sync(void){}
static bool y5_check(void){return rt[4]==z11_branch;}
static bool c19_idle(void){return true;}
static uint64_t y5_pa(unsigned i){return 0x90000000ULL+4096*i;}
static uint64_t kvtophys(uintptr_t a){
 if(a-z11_tab<16384)return 0xa0000000ULL+a-z11_tab;
 if(a-z11_cpu[0]<131072)return 0xb0000000ULL+a-z11_cpu[0];
 if(a-z11_cpu[1]<131072)return 0xc0000000ULL+a-z11_cpu[1];
 return 0;
}
static bool c19_submit(unsigned ticket,uint32_t color);
''' + w[w.index('static bool z11_content'):w.index('static void z11_worker')] + r'''
static uint32_t c53_pkt(unsigned op,unsigned n){return op<<16|n;}
static void c6a_copy(uint32_t *p,unsigned src,unsigned dst){
 p[0]=c53_pkt(0x75,5);p[1]=512;p[2]=src;p[3]=0;p[4]=dst;p[5]=0;
}
static void c13_sync(uint32_t *p){}
static bool c53_ready(void *a){return true;}
static unsigned c53_result[5];
static bool c1_submit(void *a,unsigned pos,unsigned seq){
 unsigned stamp=c16_warm+1;
 assert((stamp==5 || stamp==6) && pos==377 && seq==5);
 assert(ring[77]==c53_pkt(0x3f,3) && ring[78]==0x61044000 && ring[80]==995);
 assert(ring[91]==0x6104800c && ring[93]==stamp && ring[98]==0x6104800c && ring[100]==stamp);
 assert(ring[101]==c53_pkt(0x46,4) && ring[103]==0x61048010 && ring[105]==stamp);
 assert(ring[112]==c53_pkt(0x10,264));
 uint32_t expected[995];memcpy(expected,stamp==5?z14_ib:z15_second,sizeof(expected));
 const unsigned omit[][2]={{18,36},{38,74},{84,88},{94,107}};
 for(unsigned j=0;j<4;j++){
    unsigned lo=omit[j][0],hi=omit[j][1];
    expected[lo]=c53_pkt(0x10,hi-lo-1);
    memset(expected+lo+1,0,4*(hi-lo-1));
 }
 assert(!memcmp(ring+4096,expected,sizeof(expected)));
 assert(!memcmp(ring+7168,z14_vs,sizeof(z14_vs)));
 assert(!memcmp(ring+7232,stamp==5?z14_fs:z15_blue,sizeof(z14_fs)));
 // Fixture raster mask: row y starts at pixel 32-floor((y-7)/2).
 if(!(stamp==6 && fault==7)){
   for(unsigned y=0;y<64;y++)for(unsigned x=0;x<64;x++){
     unsigned half=y>=8 && y<56?(y-7)/2:0;
     bool inside=x>=32-half && x<32+half;
     b0[4096+y*64+x]=inside==(stamp==5)?0xffff0000u:0xff0000ffu;
   }
 }
 if(stamp==6){
   if(fault==1)b0[4095]^=1;
   if(fault==2)b0[8000]^=1;
   if(fault==3)a0[6000]^=1;
 }
 c53_result[1]=5;
 c53_result[3]=(stamp==6 && fault==8)?5:stamp;
 c53_result[4]=(stamp==6 && fault==9)?5:stamp;
 return true;
}
static bool c19_submit(unsigned ticket,uint32_t color){
 assert(ticket==c19.done+1 && color==0xff317091 && rt[4]==0xa0001003);
 for(unsigned j=0;j<64;j++){
    uint64_t want=(j>=32?0xb0000000ULL:0xc0000000ULL)+4096*(j%32);
    want|=(3ULL<<53)|(j>=32?0xec3:0xe43);
    if(j>=32 ? j!=36 : (j<4 || j>=8))want=0;
    assert(t[1024+448+j]==want);
 }
 ++c16_warm;
 memset(c53_result,0,sizeof(c53_result));
 c53_result[1]=4;
 unsigned pos=153;uint32_t *src=rows;void *a=NULL;
''' +r[r.index('    if((c16_warm==4 || c16_warm==5) && z11_branch)'):r.index('    }else if(c16_warm==3 &&')] + r'''
 }
 c19.done=ticket;
 if(ticket==6 && fault==4)c19.device.drained=0;
 if(ticket==6 && fault==5)c19.device.removed=0;
 return ticket==5 || fault!=6;
}
int main(void){
 y5_base=(uintptr_t)rt;z11_tab=(uintptr_t)t;z11_cpu[0]=(uintptr_t)a0;z11_cpu[1]=(uintptr_t)b0;
 for(fault=0;fault<=9;fault++){
   c19.done=4;c19.device.reset=c19.device.drained=c19.device.removed=1;c19.device.w=&irq;
   z11_branch=rt[4]=0;c16_warm=3;z11_fence=0;
   t[4]=0xa0001003;t[512]=0xa0002003;
   for(unsigned i=0;i<32768;i++){a0[i]=0x53100000^i;b0[i]=0x75100000^i;}
   for(unsigned j=0;j<64;j++)t[1472+j]=((j>=32?0xb0000000ULL:0xc0000000ULL)+4096*(j%32))|0xe03|(3ULL<<53);
   memcpy(a0+4096,z14_vertex,sizeof(z14_vertex));
   assert(z11_validate(0));
   for(unsigned i=0;i<2048;i++){t[i]^=1;assert(!z11_validate(0));t[i]^=1;}
   memcpy(z12_packets,z14_ib,sizeof(z12_packets));
   assert(!z11_execute(2));
   assert(z11_execute(1)==5 && !rt[4] && !z11_branch);
   assert(z11_validate(1) && !z11_execute(1));
   b0[4181]^=1;assert(!z11_execute(2));b0[4181]^=1;
   memcpy(z12_packets,z15_second,sizeof(z12_packets));
   if(setjmp(fail)){assert(((fault>=4 && fault<=6) || fault>=8) && rt[4]);continue;}
   unsigned result=z11_execute(2);
   assert((fault<4 || fault==7) && result==(fault==0?6:0) && !rt[4] && !z11_branch);
   assert(!z11_execute(2));
 }
 puts("z15 two BR/BV stamps, BO reuse, 2048 descriptor mutations, pixels, guard, detach and stale result tests OK");
}
'''
with tempfile.TemporaryDirectory() as d:
    for cc in ('gcc','clang-21'):
        exe=Path(d)/cc
        sp.run([cc,'-std=gnu11','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                '-I',tools.parent/'out/z14-parts','-I',tools.parent/'out/z15-parts','-x','c','-','-o',exe],input=source,text=True,check=True)
        sp.run([exe],check=True)
