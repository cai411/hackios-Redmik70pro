from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c31a-clean'/p).read_bytes()
s=p.read_text().replace('mutable unsigned used27,used29;', 'mutable unsigned used27,used29;\n    mutable uint64_t reach32[4];')
s=s.replace('job.used27=job.used29=0;', 'job.used27=job.used29=0;\n    for(unsigned j=0;j<4;j++)job.reach32[j]=0;')
k='if(job->frame27 && filter && !job->over'
assert s.count(k)==1
s=s.replace(k,"""if(job->frame27 && y>=2600 && y<3000 && y%100==1)
            absolutetime_to_nanoseconds(mach_absolute_time(),&job->reach32[y/100-26]);
        if(y>=2600 && y<3000 && job->frame27 && filter && !job->over""")
s=s.replace('&job->used29,1u,','&job->used29,1u<<(8*(y/100-26)),')
k=r'if (job.used29) IOLog("manet-c30: draw=%u sid=%u rows=%u\n",job.frame27,job.sid27,job.used29);'
assert s.count(k)==2
s=s.replace(k,r'''if (job.frame27 && (job.frame27<=64 || job.used29)) IOLog("manet-c30: draw=%u sid=%u packed=%u reach=%llu,%llu,%llu,%llu\n",
        job.frame27,job.sid27,job.used29,(unsigned long long)job.reach32[0],(unsigned long long)job.reach32[1],
        (unsigned long long)job.reach32[2],(unsigned long long)job.reach32[3]);''')
p.write_text(s)
