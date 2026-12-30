"""Exercise the owner lookup using the actual z20a2 stage18 and import20."""
from pathlib import Path
import subprocess as sp

tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
work=base/'z20a6'
assert (work/'mesa/src/freedreno/vulkan/manet-z20a6-submit.h').read_bytes()==(tools/'manet-z20a6-submit.h').read_bytes()
kernel=base/'var53c37z20a2-clean/hk/drivers/iokit'
fb=(kernel/'MiniIOMobileFramebuffer.cpp').read_text()
stage=fb[fb.index('    IOReturn stage18'):fb.index('    IOReturn copy18')]
assert (tools/'manet-z20-import.inc').read_text() in fb
assert (tools/'manet-z20-surface.inc').read_text() in (kernel/'MiniIOSurface.cpp').read_text()
src=(tools/'manet-z20a2-host.cpp').read_text()
anchor='#include "manet-z20-import.inc"'
key='    assert(out && out==client.buffers[0].handle && !client.buffers[0].token);'
assert src.count(anchor)==src.count(key)==1
src=src.replace(anchor,anchor+'\n'+stage+'\n#include "manet-z20a6-client.inc"')
src=src.replace(key,key+r'''
    uint64_t req[]={out,Z18_BASE,3,2}, mapped=0;
    assert(client.stage18(client.buffers[0],req,&mapped)==kIOReturnSuccess);
    IOMemoryMap code;
    const uint64_t va=Z18_BASE+Z18_MAX;
    client.buffers[9]={&code,501,0,4096,1,1};
    req[0]=501;req[1]=va;
    assert(client.stage18(client.buffers[9],req,&mapped)==kIOReturnSuccess);
    manet26::IB ib={501,va,128};
    manet26::Access acc={out,0,NativeAdrenoAccessFlagWrite|Z18_PAYLOAD/4096,0};
    manet26::Packet wire;
    auto n=manet26::encode(wire,0x4e544e4c,3,10,&ib,1,&acc,1);
    uint64_t reply=0;
    IOExternalMethodArguments args26={(unsigned)n,8,&wire,&reply};
    unsigned index[Z18_SLOTS]={};
    manet26::Plan plan;
    auto resolve=[&](){return client.resolve26(&args26,9,plan,index);};
    assert(resolve() && plan.commands==2 && plan.writes==1 && index[0]==0 && index[1]==9);
    client.z11Task=18;assert(!resolve());client.z11Task=17;
    client.queue=2;assert(!resolve());client.queue=3;
    s.kpixels=s.kbase;assert(!resolve());s.kpixels=s.kbase+16384;
    client.buffers[9].lookups=0;assert(!resolve());client.buffers[9].lookups=1;
    --map.length;assert(!resolve());++map.length;
    assert(resolve() && !reply);
    client.buffers[9]={};
    assert(!resolve() && !reply && !plan.seq);
    puts("PASS owner, queue, imported pixels, sparse slots, stale BO and no synthetic fence");
''')
(work/'client26.cpp').write_text('#include "manet-z20a6-resolve.h"\n'+src)
for cc in ('g++','clang++-21'):
    for source in (work/'client26.cpp',tools/'manet-z20a6-test.cpp'):
        exe=work/(source.stem+'-'+cc)
        sp.run([cc,'-std=c++17','-Wall','-Wextra','-Werror','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer',
                '-Iabi','-Imesa/src/freedreno/vulkan','-I'+str(tools),
                source,'-o',exe],cwd=work,check=True)
        sp.run([exe],cwd=work,check=True)
