"""Check the actual board fill template offline, without submitting any work."""
from pathlib import Path
import subprocess

tools=Path(__file__).resolve().parent
board=Path.home()/'manet-build/var53c37z20a2-clean/hk/drivers/board'
ring=board/'manet-var53c1-ring.h'
def function(path,key):
    s=path.read_text()
    start=s.index(key)
    return s[start:s.index('\n}',start)+2]+'\n'

code=r'''
#include <cassert>
#include <cstdio>
#include <cstring>
#include <random>
#include "manet-z18-layout.h"
#include "manet-z20a4-solid.h"
#include "manet-a750-context-fill.h"
static_assert(sizeof(z20_scene)==40 && Z18_HEIGHT==1792 && Z18_WIDTH==832);
'''
code+=function(board/'manet-var53c.h','static uint32_t c53_pkt(')
code+=function(ring,'static unsigned c6_direct(')
code+=function(ring,'static uint32_t c28_reg(')
code+='enum {\n'+function(board/'manet-var53c23-batches.h','    U_BLEND =')+';\n'
code+=r'''
#include "manet-z20a4-rects.inc"
static uint32_t words[179], pixels[Z18_HEIGHT][Z18_WIDTH];
static uint32_t over(uint32_t src,uint32_t dst){
    unsigned out=0;
    for(unsigned k=0;k<32;k+=8)
        out|=(((src>>k)&255)+(((dst>>k)&255)*(255-(src>>24))+127)/255)<<k;
    return out;
}
static void check(z20_scene &scene,bool simulate=false) {
    memset(words,0xa5,sizeof(words));
    const unsigned size=scene.count*59;
    assert(!z20_emit(words+1,size-1,&scene));
    for(auto w:words)assert(w==0xa5a5a5a5);
    assert(z20_emit(words+1,size,&scene)==size);
    assert(words[0]==0xa5a5a5a5 && words[size+1]==words[0]);
    for(unsigned i=0;i<scene.count;i++){
        const auto &l=scene.layers[i];
        const uint32_t *p=words+1+i*59;
        unsigned x0=p[43]&65535,y0=p[43]>>16,x1=p[45]&65535,y1=p[45]>>16;
        assert(x0==l.x0 && x1+1==l.x1 && y0==l.y0 && y1+1==l.y1);
        assert(p[31]+(uint64_t(p[32])<<32)==Z18_COPY_DST && p[34]*64==3328);
        assert(y1*p[34]*64+(x1+1)*4<=Z18_PAYLOAD);
        uint32_t color=p[24]|(p[25]<<8)|(p[26]<<16)|(p[27]<<24);
        assert(color==l.bgra && p[14]==(p[27]==255?0u:unsigned(U_BLEND)));
        if(simulate)for(unsigned y=y0;y<=y1;y++)for(unsigned x=x0;x<=x1;x++)
            pixels[y][x]=p[14]?over(color,pixels[y][x]):color;
    }
}
int main(){
    z20_scene scene={3,{{0,0,828,1792,0xff0000ff},{0,0,414,1792,0xffff0000},
                       {0,448,828,1344,0x80008000}}};
    memset(pixels,0xa7,sizeof(pixels));
    check(scene,true);
    for(unsigned y=0;y<1792;y++)for(unsigned x=0;x<832;x++){
        bool left=x<414,band=y>=448 && y<1344;
        unsigned expected=x>=828?0xa7a7a7a7u:band?(left?0xff7f8000u:0xff00807fu):
                          (left?0xffff0000u:0xff0000ffu);
        assert(pixels[y][x]==expected);
    }
    assert(!z20_emit(words,177,nullptr) && !z20_emit(nullptr,177,&scene));
    for(unsigned n:{0u,1u,2u,4u,~0u}){
        auto bad=scene;
        bad.count=n;
        assert(!z20_emit(words,177,&bad));
    }
    for(auto layer:{z20_solid{0,0,829,1,~0u},z20_solid{0,0,1,1793,~0u},
                    z20_solid{1,0,1,1,~0u},z20_solid{0,2,1,1,~0u},
                    z20_solid{0,0,1,1,0},z20_solid{0,0,1,1,0x7f008000}}){
        auto bad=scene;bad.layers[2]=layer;
        assert(!z20_emit(words,177,&bad));
    }
    auto bad=scene;bad.layers[0].x0=1;assert(!z20_valid(&bad));
    bad=scene;bad.layers[0].bgra=0x80000000;assert(!z20_valid(&bad));
    std::mt19937 random(20261227);
    for(unsigned j=0;j<50000;j++){
        scene.count=1+random()%3;
        for(unsigned i=1;i<3;i++){
            auto &l=scene.layers[i];
            l={};
            if(i>=scene.count)continue;
            l.x0=random()%828;l.y0=random()%1792;
            l.x1=l.x0+1+random()%(828-l.x0);
            l.y1=l.y0+1+random()%(1792-l.y0);
            unsigned a=1+random()%255;
            l.bgra=a<<24;
            for(unsigned k=0;k<24;k+=8)l.bgra|=(random()%(a+1))<<k;
        }
        check(scene);
    }
    puts("PASS offline solid geometry=50000 pixels=1483776 padding=7168 (model only)");
}
'''
src=Path('solid.cpp')
src.write_text('#include <cstdint>\n'+code)
for cc in ['g++','clang++-21']:
    binary=Path.cwd()/('solid-'+cc)
    subprocess.run([cc,'-std=c++17','-Wall','-Wextra','-Werror','-O1','-g',
                    '-fsanitize=address,undefined','-fno-omit-frame-pointer','-I',tools,
                    '-iquote',board,src,'-o',binary],check=True)
    subprocess.run([binary],check=True)
