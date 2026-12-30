from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c25c-clean'/p).read_bytes()
s=p.read_text()
for k,v in [('911 * s->info.bytesPerRow, 3312)) {','1791 * s->info.bytesPerRow, 3312)) {'),('sid, s->pixels() + (uint64_t)880 * s->info.bytesPerRow,','sid, s->pixels(),')]:
    assert s.count(k)==1
    s=s.replace(k,v)
p.write_text(s)
