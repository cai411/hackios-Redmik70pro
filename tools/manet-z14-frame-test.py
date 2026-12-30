"""Exercise the actual kick sequence with private CPU storage, no MMIO."""
from pathlib import Path
import subprocess
import argparse
import tempfile

tools=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--variant', choices=('z14a','z14b','z14c'), default='z14a')
variant=parser.parse_args().variant
board=Path.home()/f'manet-build/var53c37{variant}-clean/hk/drivers/board'
ring=(board/'manet-var53c1-ring.h').read_text()
begin=ring.index('        // Private ring tail')
end=ring.index('        hakios_say("manet-z14a: framed',begin)
pkt=(tools/'manet-var53c.h').read_text()
code=r'''
#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "fixed.h"
#include "shaders.h"
#define z12_packets z14_ib
''' + pkt[pkt.index('static uint32_t c53_pkt'):pkt.index('static bool c53_send')] + r'''
int main(void){
    static uint32_t ring[8192];
    memset(ring,0xaa,sizeof(ring));
    unsigned pos=153;
''' + ring[begin:end] + r'''
    assert(pos==107);
    assert(ring[39]==0xaaaaaaaa && ring[377]==0xaaaaaaaa);
    assert(ring[40]==c53_pkt(0x17,1));
    assert(ring[61]==c53_pkt(0x3c,6) && ring[63]==0x50f);
    assert(ring[73]==c53_pkt(0x17,1) && ring[74]==3);
    assert(ring[77]==c53_pkt(0x3f,3) && ring[78]==0x61044000 && ring[80]==995);
    assert(ring[107]==c53_pkt(0x10,269));
    uint32_t expected[995];
    memcpy(expected,z14_ib,sizeof(expected));
#ifdef GRAPHICS_ONLY
    const unsigned omit[][2]={{18,36},{38,74},{84,88},{94,107}};
    for(unsigned j=0;j<4;j++){
        unsigned first=omit[j][0],end=omit[j][1];
        expected[first]=c53_pkt(0x10,end-first-1);
        for(unsigned i=first+1;i<end;i++)expected[i]=0;
    }
    unsigned draws=0,i=0;
    while(i<995){
        unsigned h=ring[4096+i++];
        if(h>>28==4){
            unsigned reg=(h>>8)&0x7ffff,count=h&127;
            assert(count && (reg>0xb602 || reg+count<=0xb602));
            i+=count;
        }else{
            assert(h>>28==7);
            unsigned op=(h>>16)&127;
            if(op==0x38){assert(i==970 && ring[4096+i+2]==3);draws++;}
            i+=h&0x3fff;
        }
    }
    assert(i==995 && draws==1);
#endif
    assert(!memcmp(ring+4096,expected,sizeof(expected)));
    assert(!memcmp(ring+7168,z14_vs,sizeof(z14_vs)));
    assert(!memcmp(ring+7232,z14_fs,sizeof(z14_fs)));
    unsigned packets=0,draw=0;
    for(unsigned i=40;i<377;){
        unsigned header=ring[i++];
        if(header>>28==7){
            unsigned op=(header>>16)&127,count=header&0x3fff;
            assert(header==c53_pkt(op,count));
            if(op==0x3f)draw++;
            i+=count;
        }else{
            assert(header>>28==4 && ((header>>8)&0x7ffff)==0x50e);
            i+=header&127;
        }
        assert(i<=377);
        packets++;
    }
    assert(draw==1);
    printf("frame=%u packets=%u IB1=995 padding ends at 377\n",pos-40,packets);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    for cc in ('gcc','clang-21'):
        path=Path(tmp)/cc
        flags=['-DGRAPHICS_ONLY'] if variant=='z14c' else []
        subprocess.run([cc,*flags,'-O1','-fsanitize=address,undefined','-I',tools.parent/'out/z14-parts',
                        '-x','c','-','-o',path],input=code,text=True,check=True)
        subprocess.run([path],check=True)
