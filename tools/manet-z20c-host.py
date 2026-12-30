"""Run against the generated driver, using an immutable mock GPU submission."""
from pathlib import Path
import tempfile, subprocess
root=Path.home()/'manet-build/var53c37z20c-clean/hk/drivers'
src=(root/'iokit/MiniIOMobileFramebuffer.cpp').read_text()
assert 'manet-z29: duplicate=' in src
def part(a,b):
    i=src.index(a)
    return src[i:src.index(b,i)]
code=r"""
#include <stdint.h>
#include <cstring>
#include <cassert>
#define IOLog(...) ((void)0)
""" + part('enum { Z16_SPAN','/* A transparent hole') + 'static int64_t '+part('sample_at(int64_t','/*')+r"""
static z16_input slot, submitted;
static unsigned posts, idle=1, timeout;
static unsigned manet_idle29(){return idle;}
static z16_input *manet_z16_input(unsigned){return &slot;}
static void manet_z16_publish(unsigned r){assert(r==++posts);submitted=slot;}
static const uint32_t *manet_v_take(unsigned r,unsigned,unsigned,const void*){
 assert(posts==r && !memcmp(&slot,&submitted,sizeof(slot)));
 return timeout?nullptr:submitted.now;
}
static void manet_z16_stats(unsigned,unsigned*){}
static unsigned mach_absolute_time(){return 0;}
static unsigned micros(unsigned t){return t;}
""" + part('struct SpanK {','struct RowJob {') + r"""
static uint8_t input[1792][3328],saved[1792][3312];
static SpanK bounds[1792+3200];
int main(){
 for(unsigned f=0;f<60;f++){
    idle=f!=2;
    timeout=f==4;
    if(f==3||f==4){input[1][0]++;input[1791][3311]++;}
    if(f>=5)for(unsigned j=0;j<(f*83)%2200;j++)
        input[(j*31+f)%1792][(j*103)%3312]++;
    unsigned request=posts+1, applied=0,wait=0;
    unsigned pixels=snapshotK(*saved,*input,3328,bounds,f!=0,f+1,5,request,&applied,&wait);
    if(f==1)assert(!pixels && !request && posts==1);
    else assert(request && request==posts && pixels && applied==(timeout?0:request));
    if(f==3)assert(submitted.n==1 && bounds[1794].hi && bounds[4991].hi==1440);
    for(unsigned y=0;y<1792;y++)assert(!memcmp(input[y],saved[y],3312));
 }
}
"""
with tempfile.TemporaryDirectory() as d:
    binary=Path(d)/'check'
    subprocess.run(['g++','-x','c++','-O2','-fsanitize=address,undefined','-o',binary,'-'],input=code,text=True,check=True)
    subprocess.run([binary],check=True)
print('60 snapshot cases passed')

