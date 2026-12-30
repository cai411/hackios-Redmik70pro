"""Only the 300 s late-pair experiment. The short-boot versions stay unchanged."""
import sys
from pathlib import Path
d=Path(sys.argv[1])
base=Path.home()/'manet-build/var53c25b-clean'
for p in (d/'manet_a750_map.h',d/'manet_a750.h',d.parent/'iokit/MiniIOMobileFramebuffer.cpp'):
    assert p.read_bytes()==(base/p).read_bytes()
    s=p.read_text()
    if p.suffix=='.h':
        assert s.count('!seconds || seconds > 120')==1
        s=s.replace('!seconds || seconds > 120','seconds != 300')
    else:
        assert s.count('fManetReadback && fSwapsShown <= 8')==1
        s=s.replace('fManetReadback && fSwapsShown <= 8','fManetReadback && fSwapsShown <= 64')
    p.write_text(s)
