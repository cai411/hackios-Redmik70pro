from pathlib import Path
import sys
d=Path(sys.argv[1])
for p in (d/'drivers.c',d.parent/'iokit/MiniIOMobileFramebuffer.cpp'):
    assert p.read_bytes()==(Path.home()/'manet-build/var53c19-clean'/p).read_bytes()
    s=p.read_text()
    if p.name=='drivers.c':
        key='            c19.done,c19.online,c19.busy,c19.failed);'
        value=key+'\n        c20_start();'
    else:
        s='extern "C" void manet_c20_present(unsigned,unsigned,unsigned,unsigned);\n'+s
        key='\tif (gTouchLat) {\n\t\thakios_tl("tl: v '
        value='''\tif (fManetReadback && fGraphics && (layers & 1)) {
\t\tmanet_c20_present(fSwapsShown, layers, (unsigned)fGraphics, swapWord(swap, SWAP_SURFACE(0)));
\t}
'''+key
    assert s.count(key)==1
    p.write_text(s.replace(key,value))
