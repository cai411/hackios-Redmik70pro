from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c32-clean'/p).read_bytes()
s='extern "C" unsigned manet_window32(unsigned);\n'+p.read_text()
s=s.replace('unsigned frame27, sid27;', 'unsigned frame27, sid27, window32;')
s=s.replace('job.sid27=s->sid;', 'job.sid27=s->sid;\n    job.window32=job.frame27?manet_window32(job.frame27):32;')
assert s.count('y>=2600 && y<3000')==2
s=s.replace('y>=2600 && y<3000','(unsigned)y/100-job->window32<4').replace('y/100-26','(unsigned)y/100-job->window32')
p.write_text(s)
