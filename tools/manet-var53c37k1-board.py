from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37k-clean'/p).read_bytes()
s=p.read_text()
old=Path(__file__).with_name('manet-var53c37k-damage.h').read_text()
assert s.count(old)==1
new=Path(__file__).with_name('manet-var53c37k1-damage.h').read_text()
p.write_text(s.replace(old,new))
