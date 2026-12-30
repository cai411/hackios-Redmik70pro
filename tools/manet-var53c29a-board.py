from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c29-clean'/p).read_bytes()
s=p.read_text().replace('y>=3001 && y<=3023','y>=126 && y<=3173 && y%25>=1 && y%25<=23').replace('1u<<(y-3001)','1u<<(y%25-1)')
assert 'y%25-1' in s and 'y>=126' in s
p.write_text(s)
