"""Check actual descriptor filtering, packet bounds, guards and failure retention."""
from pathlib import Path
import subprocess as sp,tempfile

tools=Path(__file__).resolve().parent
board=Path.home()/'manet-build/var53c37z11-clean/hk/drivers/board'
w=(board/'manet-var53c20-worker.h').read_text()
r=(board/'manet-var53c1-ring.h').read_text()
assert (tools/'manet-var53c37z11-worker.h').read_text().strip() in w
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
static unsigned c53_result[2]={0,4};
static bool c1_submit(void *a,unsigned pos,unsigned seq){
 assert(pos==377 && seq==5 && ring[297]==c53_pkt(0x10,79));
 for(unsigned j=0;j<24;j++){
   uint32_t *p=ring+153+6*j;
   assert(p[0]==c53_pkt(0x75,5) && p[1]==1024 && p[3]==1 && p[5]==1);
   assert(p[2]==0x1e4000+4096*j && p[4]==0x1c4000+4096*j);
   memcpy(b0+4096+j*1024,a0+4096+j*1024,4096);
 }
 if(fault==1)b0[4095]^=1;
 if(fault==2)b0[8000]^=1;
 if(fault==3)a0[6000]^=1;
 c53_result[1]=5;return true;
}
static bool c19_submit(unsigned ticket,uint32_t color){
 assert(ticket==5 && color==0xff317091 && rt[4]==0xa0001003);
 for(unsigned j=0;j<64;j++){
    uint64_t want=(j>=32?0xb0000000ULL:0xc0000000ULL)+4096*(j%32);
    want|=(3ULL<<53)|(j>=32?0xec3:0xe43);
    if(j%32<4 || j%32>=28)want=0;
    assert(t[1024+448+j]==want);
 }
 ++c16_warm; // c16_restart advances this after the detached context is rebound
 unsigned pos=153;uint32_t *src=rows;void *a=NULL;
''' +r[r.index('    if(c16_warm==4 && z11_branch)'):r.index('    }else if(c16_warm==3 &&')] + r'''
 }
 c19.done=5;
 if(fault==4)c19.device.drained=0;
 if(fault==5)c19.device.removed=0;
 return fault!=6;
}
int main(void){
 y5_base=(uintptr_t)rt;z11_tab=(uintptr_t)t;z11_cpu[0]=(uintptr_t)a0;z11_cpu[1]=(uintptr_t)b0;
 for(fault=0;fault<=6;fault++){
   c19.done=4;c19.device.reset=c19.device.drained=c19.device.removed=1;c19.device.w=&irq;
   z11_branch=rt[4]=0;c16_warm=3;z11_fence=0;
   t[4]=0xa0001003;t[512]=0xa0002003;
   for(unsigned i=0;i<32768;i++){a0[i]=0x53100000^i;b0[i]=0x75100000^i;}
   for(unsigned j=0;j<64;j++)t[1472+j]=((j>=32?0xb0000000ULL:0xc0000000ULL)+4096*(j%32))|0xe03|(3ULL<<53);
   assert(z11_validate());
   for(unsigned i=0;i<2048;i++){t[i]^=1;assert(!z11_validate());t[i]^=1;}
   if(setjmp(fail)){assert(fault>=4 && rt[4]);continue;}
   unsigned result=z11_execute();
   fprintf(stderr,"fault=%d result=%u root=%llx done=%u fence=%u\n",fault,result,(unsigned long long)rt[4],c19.done,z11_fence);
   assert(fault<4 && result==(fault==0) && !rt[4] && !z11_branch);
 }
 puts("z11 fixed 24 packets, 2048 descriptor mutations, data, guard, drain and detach tests OK");
}
'''
with tempfile.TemporaryDirectory() as d:
    for cc in ('gcc','clang-21'):
        exe=Path(d)/cc
        sp.run([cc,'-std=gnu11','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                '-x','c','-','-o',exe],input=source,text=True,check=True)
        sp.run([exe],check=True)
