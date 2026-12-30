from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c28-clean'/p).read_bytes()
s='extern "C" const unsigned *manet_line29(unsigned,unsigned,unsigned);\n'+p.read_text()
s=s.replace('mutable unsigned used27;', 'mutable unsigned used27,used29;').replace('job.used27=0;','job.used27=job.used29=0;')
k='		if (job->unscaled) {'
assert s.count(k)==1
s=s.replace(k,"""        if(job->frame27 && filter && !job->over && !fDiff && px0==0 && py0==0 &&
           job->px1==1440 && py1==3200 && cx0==0 && cx1==1440 && y>=3001 && y<=3023){
            const uint32_t *gpu=manet_line29(job->frame27,job->sid27,(unsigned)y);
            if(gpu){
                memcpy(to,gpu,1440*4);
                __atomic_fetch_or(&job->used29,1u<<(y-3001),__ATOMIC_RELAXED);
                continue;
            }
        }
"""+k)
k='if (job.used27) IOLog'
assert s.count(k)==2
s=s.replace(k,r"""if (job.used29) IOLog("manet-c29: draw=%u sid=%u mask=%#x\n",job.frame27,job.sid27,job.used29);
    """+k)
p.write_text(s)
