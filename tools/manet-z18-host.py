"""Offline tests of the generated z18 memory bounds, blit shape and completion gate."""
import subprocess as sp
from pathlib import Path
tools=Path(__file__).resolve().parent
board=Path.home()/'manet-build/var53c37z18-clean/hk/drivers/board'
tu=Path('mesa/src/freedreno/vulkan')
basic=(tools/'manet-z17-host.cpp').read_text().replace('0,262144','0,Z18_MAX').replace('0x100000000ull,0x200000,','0x100000000ull,Z18_APERTURE,')
basic=basic.replace('0x1ffffffff000ull','0x1fffffffff000ull')
def function(p,key):
    s=p.read_text()
    start=s.index(key)
    return s[start:s.index('\n}',start)+2]+'\n'
ring=board/'manet-var53c1-ring.h'
pieces=[function(board/'manet-var53c.h','static uint32_t c53_pkt('),
        function(ring,'static unsigned c6_direct('),function(ring,'static uint32_t c28_reg(')]
snippet=(tools/'manet-z18-transfer.inc').read_text()
if snippet not in ring.read_text():raise ValueError('expected kernel blit')
test=r'''
#include <cstdint>
#include <cstddef>
#include <cassert>
#include <cstdio>
#include <cstring>
#include "manet-z17-kmd.h"
#include "manet-a750-context-fill.h"
''' + ''.join(pieces)+r'''
static uint32_t ring[8192],src[28672],c53_result[8];
static unsigned z11_fence, fail;
static bool c53_ready(int){return true;}
static void c13_sync(uint32_t *){}
static uint64_t c22_now(){return 1;}
static void hakios_say(const char *, ...){}
static bool c1_submit(int,unsigned pos,unsigned fence) {
    assert(pos==377 && fence==5 && ring[377]==0xabcddcba);
    uint32_t *p=ring+153;
    auto address=[](uint32_t *v){return v[0]+(uint64_t(v[1])<<32);};
    assert(address(p+31)==Z18_COPY_DST && address(p+45)==Z18_COPY_SRC);
    assert(p[34]*64==3328 && (p[47]>>3)==3328);
    assert((p[44]&32767)==832 && (p[44]>>15)==1792);
    assert(p[54]==0 && p[56]==(1791u<<16|831u));
    assert(p[50]==(831u<<8) && p[52]==(1791u<<8));
    assert(ring[223]==c53_pkt(0x46,4) && ring[227]==7 && ring[228]==c53_pkt(0x10,148));
    for(unsigned i=229;i<377;i++)assert(!ring[i]);
    if(fail==1)return false;
    c53_result[4]=fail==2?6:7;
    return true;
}
static bool transfer(unsigned c16_warm,unsigned z11_branch) {
    unsigned pos=153;
    int a=0;
''' + snippet.replace('!src || ','') + r'''
    return false;
    return pos==377;
}
int main(){
    using namespace manet17;
    unsigned valid=0;
    for(unsigned i=0;i<65;i++)for(unsigned o=0;o<65;o++){
        assert(permitted(Z18_OPEN,i,o)==(!i && o==8));
        assert(permitted(Z18_COPY,i,o)==(i==32 && o==8));
    }
    for(unsigned i=0;i<=8192;i++)for(uint64_t size:{uint64_t(4096),uint64_t(Z18_STORAGE),uint64_t(Z18_MAX),uint64_t(Z18_MAX+4096)}){
        uint64_t va=Z18_BASE+4096ull*i;
        bool ok=z18_range(va,size);
        assert(ok==fits(va,size));
        assert(ok==(va+size<=Z18_BASE+Z18_APERTURE && size<=Z18_MAX));
        valid+=ok;
    }
    assert(!z18_range(UINT64_MAX-4095,4096) && !z18_range(Z18_BASE,0));
    assert(!z18_conflict(Z18_BASE,Z18_STORAGE,Z18_BASE+Z18_STORAGE,Z18_STORAGE));
    assert(z18_conflict(Z18_BASE,Z18_STORAGE,Z18_BASE+Z18_STORAGE-4096,Z18_STORAGE));
    unsigned occupied[4096]={};
    for(unsigned b=0;b<2;b++){
        for(unsigned j=0;j<Z18_PAYLOAD/4096;j++){
            unsigned page=b*(Z18_MAX/4096)+Z18_GUARD/4096+j;
            assert(page<4096 && !occupied[page] && (512+page)*8<Z18_TABLE_BYTES);
            occupied[page]=1;
        }
        assert(!occupied[b*2048+3] && !occupied[b*2048+4+Z18_PAYLOAD/4096]);
    }
    uint32_t hash=2166136261u;
    for(unsigned i=0;i<Z18_PAYLOAD/4;i++)hash=(hash^z18_pixel(i))*16777619u;
    ring[377]=0xabcddcba;
    assert(!transfer(5,1) && !transfer(6,0));
    for(fail=1;fail<=2;fail++){
        c53_result[4]=0;
        assert(!transfer(6,1) && z11_fence==0);
    }
    c53_result[4]=0;fail=0;
    assert(transfer(6,1) && z11_fence==7 && !transfer(6,1));
    printf("PASS z18 valid_ranges=%u pixels=%u hash=%08x unchanged guards, no early fence\n",valid,Z18_PAYLOAD/4,hash);
}
'''
for name,text in [('stage',basic),('transfer',test)]:
    source=Path('test18-'+name+'.cpp')
    source.write_text('#include <initializer_list>\n'+text)
    for cc in ['g++','clang++-21']:
        path=Path.cwd()/('test18-'+name+'-'+cc)
        sp.run([cc,'-O1','-g','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
                '-fno-omit-frame-pointer','-Iabi','-I',tu,'-I',board,source,'-o',path],check=True)
        sp.run([path],check=True)
