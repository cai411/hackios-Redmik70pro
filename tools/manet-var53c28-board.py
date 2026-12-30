from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c27-clean'/p).read_bytes()
s=p.read_text()
def sub(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
sub('uint64_t began = mach_absolute_time(), nanos, ready, shown, composed, drawn;',"""uint64_t began = mach_absolute_time(), nanos, ready, shown, composed, drawn;
    uint64_t base28=0, over28=0, copy28=0;
    unsigned blend28=0,scaled28=0;""")
sub('\t\t\tdrawLayer(s, src, dst);',"""            uint64_t t28=mach_absolute_time();
            if(!fOver)scaled28=(s->info.width!=fPanelWidth || s->info.height!=fPanelHeight);
            drawLayer(s, src, dst);
            if(fOver){over28+=mach_absolute_time()-t28;blend28++;}
            else base28+=mach_absolute_time()-t28;""")
sub('composed = mach_absolute_time();\n\tif (scanned == NULL) {\n\t\tcopyBackBuffer();',"""composed = mach_absolute_time();
    if (scanned == NULL) {
        copyBackBuffer();
        if(fBackBuffer)copy28=mach_absolute_time()-composed;""")
sub('if (fManetReadback && fSwapsShown <= 64) {',r"""if (fManetReadback && fSwapsShown <= 64) {
        IOLog("manet-c28: frame=%u scaled=%u filter=%u upper=%u base_us=%llu over_us=%llu copy_us=%llu total_us=%llu\n",
            fSwapsShown,scaled28,(unsigned)gFilter,blend28,
            (unsigned long long)micros(base28),(unsigned long long)micros(over28),
            (unsigned long long)micros(copy28),(unsigned long long)micros(drawn-shown));""")
p.write_text(s)
