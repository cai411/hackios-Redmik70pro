"""Use the existing single-worker path only on off-screen GPU strip draws."""
from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37l5-clean'/p).read_bytes()
s=p.read_text()
key='if(job.mode34)job.target=0;'
assert s.count(key)==1
p.write_text(s.replace(key,"""if(job.mode34){
                job.target=0;
                if(gSmallCores && job.workers34==2)job.workers34=1;
            }"""))
