"""Compile generated z16e producer, consumer and transport checks on Linux."""
from pathlib import Path
import tempfile
import subprocess

tools = Path(__file__).resolve().parent
path = Path.home()/'manet-build/var53c37z16e-clean/hk/drivers'
fb = (path/'iokit/MiniIOMobileFramebuffer.cpp').read_text()
gpu = (path/'board/manet-var53c23-batches.h').read_text()
base = Path.home()/'manet-build/var53c37z15b-clean/hk/drivers'
for name in ('manet-var53c1-ring.h','manet-var53c20-worker.h','manet-var53c19-service.h'):
    assert (base/'board'/name).read_bytes() == (path/'board'/name).read_bytes()

def region(source, left, right):
    i = source.index(left)
    return source[i:source.index(right, i)]

atlas = (tools/'manet-z16-atlas.h').read_text()
assert atlas in fb and atlas in gpu
snapshot = region(fb,'static unsigned z16_sample_x,','    return pixels;')+'    return pixels;\n}\n'
control = region(gpu,'static unsigned z16_state,','struct z16_input *manet_z16_input(')
source = r'''
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#define IOLog(...) ((void)0)
#define hakios_say(...) ((void)0)
struct SpanK { uint16_t lo,hi; };
static uint64_t mach_absolute_time(){return 1;}
static uint64_t micros(uint64_t t){return t;}
static int64_t sample_at(int64_t i,int64_t in,int64_t out){
    auto p=((2*i+1)*in-out)*128/out;
    return p<0?0:(p>(in-1)*256?(in-1)*256:p);
}
static bool equalK(const uint8_t *a,const uint8_t *b,unsigned n){return !memcmp(a,b,n);}
''' + atlas + control + r'''
unsigned manet_z16_window=0;
static int permit;
int manet_z16_reader(void){return permit;}
static z16_input tile;
static uint32_t front[Z16_WORDS],back[Z16_WORDS],resolved[Z16_WORDS],totals[3];
static unsigned submits,mode;
static z16_input *manet_z16_input(unsigned){return &tile;}
static void manet_z16_stats(unsigned,unsigned *out){memcpy(out,totals,sizeof(totals));}
static void manet_z16_publish(unsigned){
    assert(++submits==1 && tile.n>0 && tile.n<=Z16_N);
    totals[0]=z16_layers(&tile,front,back,totals+1,totals+2);
    for(unsigned i=0;i<Z16_WORDS;i++){
        auto a=front[i],b=back[i];unsigned pixel=0;
        for(unsigned k=0;k<32;k+=8){
            unsigned channel=((a>>k)&255)+(((b>>k)&255)*(255-(a>>24))+127)/255;
            assert(channel<=255);pixel|=channel<<k;
        }
        assert(pixel==tile.now[i]);
        resolved[i]=pixel;
    }
    if(mode==2)resolved[0]^=1;
}
static const uint32_t *manet_v_take(unsigned,unsigned,unsigned,const uint8_t *){
    return mode==1?nullptr:resolved;
}
''' + snapshot + r'''
static uint32_t now[1792][832], prior[1792][828];
static SpanK bounds[1792+3200];
static void trial(bool reuse,unsigned req,unsigned failure) {
    unsigned used=0,wait=0;
    mode=failure;submits=0;
    snapshotK((uint8_t*)prior,(uint8_t*)now,3328,bounds,reuse,100,17,req,&used,&wait);
    assert(used==(failure?0:req) && submits==!!req);
    for(unsigned y=0;y<1792;y++){
        assert(!memcmp(prior[y],now[y],3312));
        for(unsigned x=828;x<832;x++) assert(now[y][x]==0xa5a5a5a5u);
    }
    for(unsigned y=1792;y<4992;y++)assert(bounds[y].lo<=bounds[y].hi && bounds[y].hi<=1440);
    if(used){
        assert(z16_sample_y<3200 && z16_sample_x>=24 && z16_sample_x+24<1440);
        auto span=bounds[1792+z16_sample_y];
        assert(span.lo<=z16_sample_x-24 && span.hi>z16_sample_x+21);
    }
}
int main(){
    unsigned cmd[]={2,1,828,1792,384,56,900,1},r[4]={};
    assert(!manet_z16_control(cmd,r));permit=1;
    assert(!manet_z16_control(cmd,r));manet_z16_window=1;
    for(unsigned i=0;i<8;i++){
        cmd[i]^=16;assert(!manet_z16_control(cmd,r));cmd[i]^=16;
    }
    assert(manet_z16_control(cmd,r) && r[0]==1);
    assert(!manet_z16_control(cmd,r));cmd[1]=0;
    z16_state=2;z16_final[0]=8;z16_final[1]=0x3808;z16_final[2]=55;
    assert(manet_z16_control(cmd,r) && r[1]==8 && r[2]==0x3808 && r[3]==55);
    memset(now,0xa5,sizeof(now));
    trial(false,1,0);assert(tile.n==448);
    trial(true,2,0);assert(tile.n==1 && !totals[0]);
    now[1791][827]=0xffbbccdd;trial(true,3,0);
    for(unsigned i=0;i<60;i++){
        for(unsigned j=0;j<(1u<<(i%15));j++)
            now[rand()%1792][rand()%828]=(unsigned)rand()|((unsigned)(j*57)<<24);
        trial(true,1,i%3);
    }
    now[1][1]=0;trial(true,0,0);
    puts("z16e: CPU fallback, GPU source-over model, damage spans, edges, stale result, ownership and ABI OK");
}
'''
with tempfile.TemporaryDirectory() as td:
    for cc in ('g++','clang++-21'):
        exe = Path(td)/cc
        subprocess.run([cc,'-std=c++17','-O2','-Werror','-fsanitize=address,undefined',
                        '-fno-sanitize-recover=all','-no-pie','-x','c++','-','-o',exe],
                       input=source,text=True,check=True)
        subprocess.run([exe],check=True)
