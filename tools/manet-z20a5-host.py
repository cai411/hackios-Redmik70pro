"""Exercise the actual import and reservation implementations with simulated mappings."""
from pathlib import Path
import subprocess as sp

tools = Path(__file__).resolve().parent
src = (tools/'manet-z20a2-host.cpp').read_text()
# Use the reservation implementation after z20a2's conditional was applied.
kernel = Path.home()/'manet-build/var53c37z20a2-clean/hk/drivers/iokit'
actual = (kernel/'MiniIOMobileFramebuffer.cpp').read_text()
stage = actual[actual.index('    IOReturn stage18'):actual.index('    IOReturn copy18')]
if (tools/'manet-z20-import.inc').read_text() not in actual or (
        tools/'manet-z20-surface.inc').read_text() not in (kernel/'MiniIOSurface.cpp').read_text():
    raise ValueError('z20a2 implementation mismatch')
src = src.replace('#include "manet-z20-import.inc"', '#include "manet-z20-import.inc"\n'+stage)
src = '#include "manet-z20a5-pixels.h"\n' + src
before = '    assert(call()==kIOReturnSuccess && call()==kIOReturnBusy);'
after = r'''
    const uint64_t original = in[1], alias = original + 0x1000000;
    const auto pixels = ManetPixels{(void*)original, Z18_PAYLOAD, s.sid};
    assert(pixels.accepts((void*)original, Z18_PAYLOAD));
    assert(!pixels.accepts((void*)alias, Z18_PAYLOAD));
    assert(!pixels.accepts((void*)original, Z18_PAYLOAD-1));
    assert(!pixels.accepts((void*)map.address, Z18_PAYLOAD));
    assert(!(ManetPixels{(void*)original, Z18_PAYLOAD, 0}.accepts((void*)original,Z18_PAYLOAD)));
    assert(!(ManetPixels{(void*)(original+4096), Z18_PAYLOAD, s.sid}.accepts((void*)(original+4096),Z18_PAYLOAD)));
    in[1] = alias;
    assert(!((alias | in[2]) & 16383));
    assert(call()==kIOReturnBadArgument && !s.kernelHolds && !out && !z18_total);
    puts("PASS distinct aligned VM alias rejected at import before reservation");
    in[1] = original;
    assert(call()==kIOReturnSuccess && call()==kIOReturnBusy);
    uint64_t req[]={out,Z18_BASE,3,2}, mapped=0;
    auto reserve=[&](){return client.stage18(client.buffers[0],req,&mapped);};
    req[1]++;assert(reserve()==kIOReturnBadArgument);req[1]--;
    req[2]=1;assert(reserve()==kIOReturnBadArgument);req[2]=3;
    assert(!mapped && reserve()==kIOReturnSuccess && mapped==Z18_BASE);
    assert(reserve()==kIOReturnBadArgument);
    puts("PASS original pixels after state page, bytes=5963776 import=0 reserve=0");
'''
assert src.count(before)==1
Path('pixels-test.cpp').write_text(src.replace(before,after))
for cc in ('g++','clang++-21'):
    exe = 'pixels-test-'+cc
    sp.run([cc,'-std=c++17','-Wall','-Wextra','-Werror','-O1','-g','-fsanitize=address,undefined',
            '-fno-omit-frame-pointer','-Iabi','-Imesa/src/freedreno/vulkan','-I'+str(tools),
            'pixels-test.cpp','-o',exe],check=True)
    sp.run(['./'+exe],check=True)
