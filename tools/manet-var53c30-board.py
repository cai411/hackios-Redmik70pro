from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c29a-clean'/p).read_bytes()
s=p.read_text().replace('const unsigned *manet_line29(unsigned,unsigned,unsigned);','unsigned manet_row30(unsigned,unsigned,unsigned,unsigned *);')
a=s.index('y>=126 && y<=3173')
b=s.index('\t\tif (job->unscaled)',a)
s=s[:a]+"""y%100>=1 && y%100<=98 &&
           manet_row30(job->frame27,job->sid27,(unsigned)y,to)){
            __atomic_fetch_add(&job->used29,1u,__ATOMIC_RELAXED);
            continue;
        }
"""+s[b:]
assert s.count('manet-c29: draw=')==2
p.write_text(s.replace('manet-c29: draw=%u sid=%u mask=%#x','manet-c30: draw=%u sid=%u rows=%u'))
