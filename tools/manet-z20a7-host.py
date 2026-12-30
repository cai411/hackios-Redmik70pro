"""Compile the generated queue handlers with mock descriptors and a controlled fence."""
from pathlib import Path
import subprocess
tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
work=base/'z20a7'
kernel=(base/'var53c37z20a7-clean/hk/drivers/iokit/MiniIOMobileFramebuffer.cpp').read_text()
def part(a,b):
    i=kernel.index(a)
    return kernel[i:kernel.index(b,i)]
mock=(tools/'manet-z20a2-host.cpp').read_text().split('#include "manet-z20-surface.inc"')[0]
mock=mock.replace('    uint64_t getAddress()', '''    void *data=nullptr;
    void *getBytesNoCopy(){return data;}
    static IOMemoryMap *inTaskWithOptions(int,int,unsigned,unsigned){
        static int table;
        static IOMemoryMap tab;
        tab.data=&table;tab.retain();return &tab;
    }
    uint64_t getAddress()''').replace('unsigned width=828','unsigned protectionOptions=0,elementWidth=1,elementHeight=1,sliceCount=1,subsampling=0,width=828')
mock=mock.split('static int gSurfaceLock')[0]+mock[mock.index('struct IOMemoryMap'):mock.index('struct minisurf_client_ref')]
mock+='''
#include "manet-z20a4-solid.h"
using IOBufferMemoryDescriptor=IOMemoryMap;
using IOReturn=int;
enum {kIOReturnSuccess,kIOReturnBadArgument,kIOReturnNotReady,kIOReturnNoMemory,kernel_task,kIODirectionInOut};
struct IOExternalMethodArguments {
    unsigned structureInputSize,structureOutputSize;
    void *structureInput,*structureOutput;
};
#define IOLog(...) ((void)0)
unsigned stamp,calls;
unsigned manet_z20_paint(uintptr_t,uintptr_t,const z20_scene *){calls++;return stamp;}
struct Client {
    unsigned queue=3;
    task_t z11Task=17;
    bool extended18=true,used18=true;
    struct Buffer {IOMemoryMap *mem;uint64_t handle,va;uint32_t bytes,token,lookups;} buffers[Z18_SLOTS]={};
    MiniIOSurface *imports20[Z18_SLOTS]={};
'''
mock+=part('    IOReturn paint27','    IOReturn import20')+part('    struct Z12Flex','    uint64_t z12Retired;')
mock+=r'''
};
int main(){
    Client c={};
    static uint8_t storage[16384+Z18_PAYLOAD];
    IOMemoryMap command,target;
    MiniIOSurface surface;
    surface.memory=&target;surface.kbase=storage;surface.kpixels=storage+16384;
    c.imports20[5]=&surface;
    c.buffers[5]={&target,16,Z18_BASE,Z18_PAYLOAD,0,0};
    c.buffers[2]={&command,17,Z18_BASE+Z18_MAX,16384,1,1};
    z20_request request={3,9,{1,{{0,0,828,1792,0xff000000}}}};
    command.data=&request;
    manet26::Packet wire;
    manet26::IB ib={17,Z18_BASE+Z18_MAX,sizeof(request)};
    manet26::Access acc[]={{17,0,0x40000001,0},{16,0,0x80000000u|Z18_PAYLOAD/4096,0}};
    auto n=manet26::encode(wire,0x4e544e4c,3,1,&ib,1,acc,2);
    assert(n==128);
    uint64_t reply=0,wait[]={0,8,0};
    IOExternalMethodArguments a={(unsigned)n,8,&wire,&reply},w={24,0,wait,nullptr};
    auto send=[&](){return c.method27(21,&a);};
    auto poll=[&](){return c.method27(6,&w);};
    assert(poll()!=0);
    c.z11Task=2;assert(send()!=0);c.z11Task=17;
    c.queue=2;assert(send()!=0);c.queue=3;
    a.structureInputSize--;assert(send()!=0);a.structureInputSize++;
    wire.h.reserved=1;assert(send()!=0);wire.h.reserved=0;
    request.sid++;assert(send()!=0);request.sid--;
    request.scene.layers[0].x1++;assert(send()!=0);request.scene.layers[0].x1--;
    c.buffers[5].handle++;assert(send()!=0);c.buffers[5].handle--;
    c.buffers[2].token=0;assert(send()!=0);c.buffers[2].token=1;
    surface.kpixels=storage;assert(send()!=0);surface.kpixels+=16384;
    assert(!calls && !reply);
    stamp=7;assert(send()!=0 && calls==1 && !reply && poll()!=0);
    stamp=8;assert(!send() && calls==2 && reply==8 && !poll());
    wait[1]=9;assert(poll()!=0);
    assert(send()!=0 && calls==2);
    puts("PASS generated queue-3 methods 21/6, rejected bad requests, stale and future fences, duplicate submission");
}
'''
(work/'methods.cpp').write_text(mock)
for cc in ('g++','clang++-21'):
    exe=work/('methods-'+cc)
    subprocess.run([cc,'-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
                    '-Iabi','-Imesa/src/freedreno/vulkan','-I'+str(tools),'methods.cpp','-o',exe],cwd=work,check=True)
    subprocess.run([exe],cwd=work,check=True)
